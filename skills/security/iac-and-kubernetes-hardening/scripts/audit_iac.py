#!/usr/bin/env python3
"""audit_iac.py: Zero-dependency static security auditor for Terraform/OpenTofu (.tf),
Kubernetes manifests (.yaml/.yml), and Docker Compose files.

Detects high-confidence infrastructure hazards:
- P0: `privileged: true`, `hostNetwork: true`, `hostPID: true`, `hostIPC: true`,
      `hostPath:`, or `/var/run/docker.sock` mounts in K8s/Compose
- P0: Wildcard RBAC (`verbs: ["*"]` or `resources: ["*"]`) in K8s Roles/ClusterRoles
- P0: Public `0.0.0.0/0` CIDR on admin/DB ports or open DB ports (`5432`, `3306`, `6379`, `27017`)
- P1: Container images using mutable `:latest` tags in K8s/Compose
- P1: K8s workloads missing `runAsNonRoot` or `allowPrivilegeEscalation: false` or `resources.limits`
- P1: Compose exposing DB/cache ports without `127.0.0.1:` loopback bind
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SKIP_DIRS = {".git", ".github", "node_modules", ".next", "dist", "build", ".venv", "venv", "__pycache__", "tests"}
IAC_EXTS = {".tf", ".tofu", ".yaml", ".yml"}
MAX_BYTES = 1_500_000

COMPOSE_EXPOSED_DB_PORT_RE = re.compile(
    r"^\s*-\s*['\"]?(?!127\.0\.0\.1:|localhost:)(?:\d+\.\d+\.\d+\.\d+:)?(?:5432|3306|6379|27017|9200|2379):\d+"
)
LATEST_IMAGE_RE = re.compile(r"^\s*(?:-\s*)?image\s*:\s*['\"]?[^\s'\"]+:latest(?:['\"\s]|$)")
OPEN_CIDR_RE = re.compile(r"0\.0\.0\.0/0")
WILDCARD_RBAC_RE = re.compile(r"^\s*(?:verbs|resources|apiGroups)\s*:\s*\[\s*['\"]?\*['\"]?\s*\]")


@dataclass
class IacFinding:
    severity: str
    rule: str
    location: str
    message: str


def _is_k8s_workload(text: str) -> bool:
    return bool(re.search(r"^\s*kind\s*:\s*(?:Deployment|StatefulSet|DaemonSet|Pod|Job|CronJob)\b", text, re.M))


def _is_compose_file(path: Path, text: str) -> bool:
    return "compose" in path.name.lower() or bool(re.search(r"^\s*services\s*:", text, re.M) and "kind:" not in text)


def scan_yaml(path: Path, rel: str) -> list[IacFinding]:
    """Scan Kubernetes manifests and Docker Compose files for security/isolation defects."""
    findings: list[IacFinding] = []
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    is_k8s = _is_k8s_workload(text)
    is_rbac = bool(re.search(r"^\s*kind\s*:\s*(?:Role|ClusterRole)\b", text, re.M))
    is_compose = _is_compose_file(path, text)

    if not (is_k8s or is_rbac or is_compose):
        return findings

    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if re.search(r"^\s*privileged\s*:\s*true\b", line):
            findings.append(IacFinding("P0", "privileged-container", f"{rel}:{lineno}", "privileged: true grants full host capabilities; remove it."))
        if re.search(r"^\s*(?:hostNetwork|hostPID|hostIPC)\s*:\s*true\b", line):
            findings.append(IacFinding("P0", "host-namespace-sharing", f"{rel}:{lineno}", "Sharing host network/PID/IPC breaks container isolation."))
        if re.search(r"^\s*hostPath\s*:", line) or "/var/run/docker.sock" in line:
            findings.append(IacFinding("P0", "host-path-or-docker-sock", f"{rel}:{lineno}", "hostPath or docker.sock mount allows host filesystem/daemon takeover."))
        if is_rbac and WILDCARD_RBAC_RE.search(line):
            findings.append(IacFinding("P0", "k8s-wildcard-rbac", f"{rel}:{lineno}", "Wildcard RBAC verbs/resources violates least privilege."))
        if LATEST_IMAGE_RE.search(line):
            findings.append(IacFinding("P1", "mutable-latest-image", f"{rel}:{lineno}", "Avoid mutable `:latest` image tags; pin version tags or sha256 digests."))
        if is_compose and COMPOSE_EXPOSED_DB_PORT_RE.search(line):
            findings.append(IacFinding("P1", "compose-open-datastore-port", f"{rel}:{lineno}", "Datastore port binds all interfaces; bind 127.0.0.1:<port>:<port> or keep on internal network."))

    if is_k8s:
        if "runAsNonRoot: true" not in text:
            findings.append(IacFinding("P1", "k8s-missing-run-as-non-root", rel, "Workload lacks `runAsNonRoot: true` in securityContext."))
        if "allowPrivilegeEscalation: false" not in text:
            findings.append(IacFinding("P1", "k8s-missing-no-priv-escalation", rel, "Workload lacks `allowPrivilegeEscalation: false` in container securityContext."))
        if "limits:" not in text:
            findings.append(IacFinding("P1", "k8s-missing-resource-limits", rel, "Workload lacks CPU/memory `resources.limits`; prevents noisy-neighbor OOM storms."))

    return findings


def scan_terraform(path: Path, rel: str) -> list[IacFinding]:
    """Scan .tf / .tofu files for open 0.0.0.0/0 CIDRs and count-on-resource smells."""
    findings: list[IacFinding] = []
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()

    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith(("#", "//", "*")):
            continue
        if OPEN_CIDR_RE.search(line):
            window = "\n".join(lines[max(0, lineno - 6) : min(len(lines), lineno + 6)])
            if "ingress" in window.lower() or re.search(r"\b(?:22|3389|5432|3306|6379|27017|0)\b", window):
                findings.append(
                    IacFinding(
                        "P0",
                        "tf-open-cidr-ingress",
                        f"{rel}:{lineno}",
                        "0.0.0.0/0 exposure near ingress or sensitive admin/DB port; restrict to explicit VPN/bastion CIDRs.",
                    )
                )
        if re.match(r"^\s*count\s*=\s*length\s*\(", line):
            findings.append(
                IacFinding(
                    "P1",
                    "tf-count-length-index-shift",
                    f"{rel}:{lineno}",
                    "Using count = length(...) risks index-shift destruction; prefer for_each keyed by stable IDs.",
                )
            )
    return findings



def _walk_files(root: Path, skip_dirs: set[str]) -> list[Path]:
    out: list[Path] = []
    for cur, dirs, names in os.walk(root, followlinks=False):
        cur_path = Path(cur)
        dirs[:] = sorted(d for d in dirs if d not in skip_dirs and not (cur_path / d).is_symlink())
        for name in sorted(names):
            fp = cur_path / name
            if not fp.is_symlink() and fp.is_file():
                out.append(fp)
    return out

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit Terraform/OpenTofu, Kubernetes YAML, and Docker Compose configs.")
    parser.add_argument("target", type=Path, help="File or directory to scan.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.target.exists():
        print(f"ERROR: Target not found: {args.target}", file=sys.stderr)
        return 2

    files = [args.target] if args.target.is_file() else _walk_files(args.target, SKIP_DIRS)
    base = args.target.parent if args.target.is_file() else args.target
    findings: list[IacFinding] = []

    for p in files:
        if any(part in SKIP_DIRS for part in p.parts) or not p.is_file() or p.is_symlink():
            continue
        if p.suffix.lower() not in IAC_EXTS or p.stat().st_size > MAX_BYTES:
            continue
        rel = p.relative_to(base).as_posix() if p != base else p.name
        if p.suffix.lower() in {".tf", ".tofu"}:
            findings.extend(scan_terraform(p, rel))
        else:
            findings.extend(scan_yaml(p, rel))

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"IaC & Kubernetes Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
