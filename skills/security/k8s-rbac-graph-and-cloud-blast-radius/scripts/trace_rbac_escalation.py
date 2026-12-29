#!/usr/bin/env python3
"""trace_rbac_escalation.py: Pure-stdlib Kubernetes RBAC & AWS IAM escalation graph tracer.

Subcommands:
  k8s <rbac.json> [--json]    Traces Role/ClusterRole/Binding escalation verbs & wildcards.
  iam <policy.json> [--json]  Traces AWS IAM PassRole pairs, policy mutations & trust wildcards.

Zero third-party imports, zero network, zero dynamic code execution.
Exit codes: 0 clean, 1 P0/P1 findings, 2 usage/IO error.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

HIGH_VERBS = {"impersonate", "bind", "escalate"}
EXEC_RESOURCES = {"pods/exec", "pods/attach", "serviceaccounts/token"}
COMPUTE_PASSROLE_ACTIONS = {
    "lambda:createfunction",
    "ec2:runinstances",
    "ec2:requestspotinstances",
    "ecs:registertaskdefinition",
    "glue:createjob",
    "cloudformation:createstack",
    "sagemaker:createnotebookinstance",
    "codebuild:createproject",
}
IAM_MUTATE_ACTIONS = {
    "iam:putrolepolicy",
    "iam:putuserpolicy",
    "iam:attachrolepolicy",
    "iam:attachuserpolicy",
    "iam:createpolicyversion",
    "iam:setdefaultpolicyversion",
    "iam:updateassumerolepolicy",
}


@dataclass
class Finding:
    severity: str
    rule: str
    location: str
    message: str


def _as_list(val: Any) -> list[str]:
    if val is None:
        return []
    if isinstance(val, str):
        return [val]
    if isinstance(val, list):
        return [str(x) for x in val]
    return []


def analyze_k8s(raw: Any) -> list[Finding]:
    docs: list[dict[str, Any]]
    if isinstance(raw, list):
        docs = [d for d in raw if isinstance(d, dict)]
    elif isinstance(raw, dict) and isinstance(raw.get("items"), list):
        docs = [d for d in raw["items"] if isinstance(d, dict)]
    elif isinstance(raw, dict):
        docs = [raw]
    else:
        raise ValueError("Expected K8s RBAC JSON object, List, or array")

    findings: list[Finding] = []
    dangerous_roles: set[str] = {"cluster-admin"}
    bindings: list[dict[str, Any]] = []

    # Pass 1: inspect all Role/ClusterRole definitions regardless of document order.
    for doc in docs:
        kind = str(doc.get("kind", ""))
        meta = doc.get("metadata") if isinstance(doc.get("metadata"), dict) else {}
        name = str(meta.get("name", "unnamed"))

        if kind in {"Role", "ClusterRole"}:
            rules = doc.get("rules") if isinstance(doc.get("rules"), list) else []
            for r_idx, rule in enumerate(rules):
                if not isinstance(rule, dict):
                    continue
                verbs = {v.lower() for v in _as_list(rule.get("verbs"))}
                resources = {r.lower() for r in _as_list(rule.get("resources"))}
                api_groups = {g.lower() for g in _as_list(rule.get("apiGroups"))}
                loc = f"{kind}/{name}:rule[{r_idx}]"
                if "*" in verbs and "*" in resources:
                    dangerous_roles.add(name)
                    findings.append(Finding("P0", "k8s-wildcard-admin", loc, f"{kind} '{name}' grants wildcard '*' verbs on '*' resources."))
                hit_high = sorted(verbs & HIGH_VERBS)
                if hit_high:
                    dangerous_roles.add(name)
                    findings.append(Finding("P0", "k8s-escalation-verb", loc, f"{kind} '{name}' grants escalation verb(s): {', '.join(hit_high)}."))
                if ("create" in verbs or "*" in verbs) and (
                    ("*" in api_groups and (resources & {"daemonsets", "deployments", "statefulsets", "replicasets", "pods"}))
                    or ("apps" in api_groups and (resources & {"daemonsets", "deployments", "statefulsets", "replicasets"}))
                    or ("" in api_groups and "pods" in resources)
                ):
                    findings.append(Finding("P1", "k8s-workload-create-risk", loc, f"{kind} '{name}' can create workloads (host-mount/token escalation path)."))
                hit_exec = sorted(resources & EXEC_RESOURCES)
                if hit_exec and (verbs & {"create", "get", "*"}):
                    findings.append(Finding("P1", "k8s-exec-or-token-mint", loc, f"{kind} '{name}' grants access to {', '.join(hit_exec)}."))
                if "secrets" in resources and (verbs & {"get", "list", "watch", "*"}) and not rule.get("resourceNames"):
                    findings.append(Finding("P1", "k8s-broad-secrets-read", loc, f"{kind} '{name}' reads secrets without resourceNames restriction."))
        elif kind in {"ClusterRoleBinding", "RoleBinding"}:
            bindings.append(doc)

    # Pass 2: resolve bindings after all roles are collected.
    for doc in bindings:
        kind = str(doc.get("kind", ""))
        meta = doc.get("metadata") if isinstance(doc.get("metadata"), dict) else {}
        name = str(meta.get("name", "unnamed"))
        role_ref = doc.get("roleRef") if isinstance(doc.get("roleRef"), dict) else {}
        target_role = str(role_ref.get("name", ""))
        subjects = doc.get("subjects") if isinstance(doc.get("subjects"), list) else []
        if target_role in dangerous_roles:
            sub_names = ", ".join(str(s.get("name", "?")) for s in subjects if isinstance(s, dict)) or "unknown"
            rule_id = "k8s-admin-cluster-binding" if kind == "ClusterRoleBinding" else "k8s-admin-role-binding"
            scope = "cluster-wide" if kind == "ClusterRoleBinding" else f"in namespace '{meta.get('namespace', 'default')}'"
            findings.append(Finding("P0", rule_id, f"{kind}/{name}", f"Binds privileged role '{target_role}' {scope} to: {sub_names}."))
    return findings


def analyze_iam(raw: dict[str, Any]) -> list[Finding]:
    stmts = raw.get("Statement")
    if isinstance(stmts, dict):
        stmts = [stmts]
    if not isinstance(stmts, list) or not stmts:
        raise ValueError("IAM JSON must contain a non-empty 'Statement' array")

    findings: list[Finding] = []
    explicit_denies: set[str] = set()
    for stmt in stmts:
        if not isinstance(stmt, dict):
            continue
        if str(stmt.get("Effect", "")).lower() == "deny" and not stmt.get("Condition"):
            res = _as_list(stmt.get("Resource"))
            if not res or "*" in res:
                for a in _as_list(stmt.get("Action")):
                    explicit_denies.add(a.lower())

    def _is_denied(action: str) -> bool:
        if action in explicit_denies or "*" in explicit_denies:
            return True
        prefix = action.split(":", 1)[0] + ":*"
        return prefix in explicit_denies

    has_passrole_wildcard = False
    has_passrole_scoped = False
    passrole_locs: list[str] = []
    compute_hits: list[str] = []

    for idx, stmt in enumerate(stmts):
        if not isinstance(stmt, dict):
            continue
        if str(stmt.get("Effect", "")).lower() != "allow":
            continue
        sid = str(stmt.get("Sid") or f"stmt[{idx}]")
        actions = {a.lower() for a in _as_list(stmt.get("Action"))}
        resources = _as_list(stmt.get("Resource"))
        cond = stmt.get("Condition")
        principal = stmt.get("Principal")

        if principal == "*" or (isinstance(principal, dict) and principal.get("AWS") == "*"):
            if not cond:
                findings.append(Finding("P0", "iam-trust-wildcard-principal", sid, "Trust policy allows Principal '*' without constraining Condition."))

        if "*" in actions and "*" in resources and not _is_denied("*"):
            findings.append(Finding("P0", "iam-full-admin-wildcard", sid, "Grants Action '*' on Resource '*' (full AdministratorAccess)."))

        is_wildcard_res = not resources or any("*" in r or "?" in r for r in resources)
        for a in sorted(actions):
            if _is_denied(a):
                continue
            if a == "iam:passrole" or a == "iam:*":
                passrole_locs.append(sid)
                if is_wildcard_res and not cond:
                    has_passrole_wildcard = True
                else:
                    has_passrole_scoped = True
            if a in COMPUTE_PASSROLE_ACTIONS or a in {"lambda:*", "ec2:*", "sagemaker:*", "codebuild:*"}:
                compute_hits.append(f"{a}@{sid}")
            if a in IAM_MUTATE_ACTIONS or a == "iam:*":
                findings.append(Finding("P0", "iam-policy-mutation-escalation", sid, f"Allows direct IAM policy mutation '{a}' (privilege escalation)."))
            if a == "sts:assumerole" and "*" in resources and not cond:
                findings.append(Finding("P1", "iam-wildcard-assumerole", sid, "Allows sts:AssumeRole on Resource '*' without Condition."))

    if (has_passrole_wildcard or has_passrole_scoped) and compute_hits:
        sev = "P0" if has_passrole_wildcard else "P2"
        scope_note = "wildcard role resource" if has_passrole_wildcard else "scoped role resource/condition (verify least-privilege target role)"
        findings.append(
            Finding(
                sev,
                "iam-passrole-2hop-escalation",
                ",".join(passrole_locs[:2]),
                f"2-hop path ({scope_note}): iam:PassRole ({', '.join(passrole_locs[:2])}) + {', '.join(sorted(set(compute_hits))[:3])}.",
            )
        )
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Trace K8s RBAC & AWS IAM privilege escalation graphs.")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("k8s", "iam"):
        p = sub.add_parser(name)
        p.add_argument("input", type=Path)
        p.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    if not args.input.is_file() or args.input.is_symlink():
        print(f"Error: input file not found or symlink: {args.input}", file=sys.stderr)
        return 2
    try:
        raw = json.loads(args.input.read_text(encoding="utf-8"))
        if args.command == "k8s":
            findings = analyze_k8s(raw)
        else:
            if not isinstance(raw, dict):
                raise ValueError("IAM JSON root must be an object")
            findings = analyze_iam(raw)
    except (ValueError, json.JSONDecodeError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"RBAC/IAM Trace ({args.command}): {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")
    return 1 if any(f.severity in ("P0", "P1") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
