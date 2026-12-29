#!/usr/bin/env python3
"""audit_project.py: Auto-detect project surfaces and run matching open-skillbook auditors.

Scans a target repository/directory once to discover active file types and runs only the
applicable Python 3.10+ stdlib scripts under `skills/*/*/scripts/`, aggregating findings
into a unified console summary or `--json` report.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"
SKIP_DIRS = {
    ".git",
    "node_modules",
    ".next",
    "dist",
    "build",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".tox",
    "target",
    "coverage",
}
DEFAULT_TIMEOUT_S = 60
K8S_KIND_RE = re.compile(
    r"^\s*kind\s*:\s*(?:Deployment|StatefulSet|DaemonSet|Pod|Job|CronJob|Role|ClusterRole|"
    r"RoleBinding|ClusterRoleBinding|Service|Ingress|NetworkPolicy|ConfigMap|Secret|"
    r"HorizontalPodAutoscaler)\b",
    re.M,
)
COMPOSE_SERVICES_RE = re.compile(r"^\s*services\s*:", re.M)


def _script_path(category: str, skill: str, script_name: str) -> Path:
    return SKILLS_DIR / category / skill / "scripts" / script_name


def _is_iac_yaml(path: Path, name: str) -> bool:
    if "compose" in name.lower():
        return True
    try:
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            head = fh.read(16_384)
    except OSError:
        return False
    return bool(K8S_KIND_RE.search(head) or (COMPOSE_SERVICES_RE.search(head) and "kind:" not in head))


def _discover_surfaces(target: Path) -> set[str]:
    """Detect relevant technology/artifact surfaces under target directory with pruned walk."""
    surfaces: set[str] = {"always"}
    for dirpath, dirnames, filenames in os.walk(target, topdown=True, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        cur = Path(dirpath)
        parts_lower = {part.lower() for part in cur.parts}
        for name in sorted(filenames):
            p = cur / name
            if p.is_symlink():
                continue
            ext = p.suffix.lower()

            if ext in {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}:
                surfaces.add("code")
            if ext in {".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte"}:
                surfaces.add("web_ui")
            if ext in {".css", ".scss"}:
                surfaces.add("css")
            if ext == ".sql":
                surfaces.add("sql")
            if name.startswith("Dockerfile") or ".github" in cur.parts or name == ".gitlab-ci.yml":
                surfaces.add("cicd")
            if ext in {".tf", ".tofu"} or "compose" in name.lower():
                surfaces.add("iac")
            elif ext in {".yaml", ".yml"} and ".github" not in cur.parts and _is_iac_yaml(p, name):
                surfaces.add("iac")
            if name == "package.json" or name == "pyproject.toml" or (name.startswith("requirements") and ext == ".txt"):
                surfaces.add("deps")
            if ".spec." in name or ".e2e." in name or "e2e" in parts_lower:
                surfaces.add("e2e")
            if "adr" in parts_lower and ext == ".md":
                surfaces.add("adr")
    return surfaces


def _select_auditors(target: Path, surfaces: set[str]) -> list[tuple[str, Path, Path]]:
    """Return list of (auditor_id, script_path, target_arg) for active surfaces."""
    plan: list[tuple[str, Path, Path]] = []

    def add(auditor_id: str, cat: str, skill: str, script: str, arg: Path = target) -> None:
        plan.append((auditor_id, _script_path(cat, skill, script), arg))

    add("git-conflicts", "engineering", "git-archaeology-and-conflict-resolution", "scan_conflict_markers.py")

    if "code" in surfaces:
        add("perf-concurrency", "engineering", "performance-and-concurrency-laws", "audit_perf_hazards.py")
        add("data-invariants", "engineering", "data-correctness-and-invariants", "check_data_hazards.py")
        add("env-and-cycles", "engineering", "env-config-and-monorepo-dx", "check_env_and_cycles.py")
        add("auth-rbac", "security", "auth-session-and-rbac-architect", "audit_auth.py")
        add("file-uploads", "security", "file-uploads-and-storage-safety", "audit_upload_paths.py")
        add("ai-agent-security", "security", "ai-agent-and-llm-security", "audit_agent_surface.py")
        add("realtime-ws", "backend", "realtime-streaming-and-ws", "audit_realtime.py")
        add("payments-money", "backend", "payments-ledger-and-billing-safety", "check_money_safety.py")
        add("observability", "backend", "observability-and-slo-engineering", "check_telemetry.py")
        add("feature-flags", "backend", "feature-flags-and-experimentation", "check_srm_and_flags.py")
        add("rate-limits", "backend", "rate-limiting-and-quota-metering", "audit_rate_limits.py")
        add("streaming-io", "backend", "streaming-etl-and-memory-bounds", "audit_streaming_io.py")
        add("resilient-workflows", "backend", "resilient-backend-workflows", "audit_resilient.py")
        add("state-machines", "engineering", "state-machines-and-transition-invariants", "audit_state_machines.py")
        add("regex-parsing", "engineering", "regex-safety-and-bounded-parsing", "audit_regex_and_parsing.py")
        add("fixtures-pii", "security", "synthetic-fixtures-and-pii-scrubbing", "audit_fixtures_and_pii.py")
        add("applied-crypto", "security", "applied-cryptography-and-key-hygiene", "audit_crypto_usage.py")
        add("numerical-stability", "engineering", "numerical-stability-and-scientific-computing", "audit_numerical_hazards.py")

    if "web_ui" in surfaces:
        add("frontend-state", "web", "frontend-state-and-data-fetching", "audit_frontend_state.py")
        add("web-perf-cwv", "web", "web-performance-and-cwv", "audit_web_perf.py")
        add("aria-widgets", "ui-ux", "aria-widgets-and-keyboard-a11y", "audit_aria_widgets.py")
        add("browser-storage", "web", "browser-storage-and-offline-sync", "audit_browser_storage.py")
        add("interface-craft", "ui-ux", "interface-craft-and-hig", "audit_interface_craft.py")

    if "css" in surfaces:
        add("css-layout", "web", "responsive-and-i18n-layout", "audit_css_layout.py")
    if "sql" in surfaces:
        add("sql-migrations", "backend", "database-and-migration-safety", "lint_migrations.py")
    if "cicd" in surfaces:
        add("cicd-docker", "security", "cicd-and-container-hardening", "audit_pipeline_and_docker.py")
    if "iac" in surfaces:
        add("iac-k8s", "security", "iac-and-kubernetes-hardening", "audit_iac.py")
        add("finops-iac", "security", "iac-and-kubernetes-hardening", "audit_finops_iac.py")
    if "deps" in surfaces:
        add("dependencies", "engineering", "dependency-and-build-hygiene", "audit_manifest_deps.py")
    if "e2e" in surfaces:
        add("e2e-tests", "engineering", "e2e-and-browser-testing", "audit_e2e.py")
    if "adr" in surfaces:
        adr_dir = next((p for p in (target / "docs" / "adr", target / "adr") if p.is_dir()), None)
        if adr_dir is not None:
            add("adr-craft", "engineering", "technical-review-and-adr-craft", "audit_adrs.py", adr_dir)

    return plan


def _load_ignore_prefixes(target: Path) -> tuple[str, ...]:
    ignore_file = target / ".skillbook-audit-ignore"
    if not ignore_file.is_file() or ignore_file.is_symlink():
        return ()
    prefixes: list[str] = []
    for raw in ignore_file.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip().replace("\\", "/")
        if line and not line.startswith("#"):
            prefixes.append(line.lstrip("./"))
    return tuple(prefixes)


def _is_ignored_finding(row: dict[str, Any], prefixes: tuple[str, ...]) -> bool:
    if not prefixes:
        return False
    loc = str(row.get("location") or "").replace("\\", "/").lstrip("./")
    return any(loc.startswith(prefix) for prefix in prefixes)


def _execute_one_auditor(
    item: tuple[str, Path, Path],
    ignore_prefixes: tuple[str, ...],
    timeout: int,
) -> tuple[dict[str, Any], list[dict[str, Any]], str | None]:
    auditor_id, script, arg = item
    findings: list[dict[str, Any]] = []
    exit_code = None
    error_text = ""
    try:
        if not script.is_file():
            raise FileNotFoundError(f"Missing auditor script: {script.name}")
        res = subprocess.run(
            [sys.executable, str(script), str(arg), "--json"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
            timeout=timeout,
            check=False,
        )
        exit_code = res.returncode
        if exit_code not in (0, 1):
            raise ValueError(f"Unexpected exit {exit_code}: {res.stderr.strip()[:200] or 'no diagnostics'}")
        parsed = json.loads(res.stdout)
        rows = parsed.get("findings") if isinstance(parsed, dict) else None
        if not isinstance(rows, list) or any(
            not isinstance(row, dict) or row.get("severity") not in ("P0", "P1", "P2", "P3")
            for row in rows
        ):
            raise ValueError("Expected a findings list with P0–P3 severities")
        expected_exit = int(any(row["severity"] in {"P0", "P1"} for row in rows))
        if exit_code != expected_exit:
            raise ValueError(f"Exit {exit_code} contradicts reported findings (expected {expected_exit})")
        findings = [row for row in rows if not _is_ignored_finding(row, ignore_prefixes)]
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        error_text = str(exc)

    run_entry = {
        "auditor": auditor_id,
        "exit_code": exit_code,
        "finding_count": len(findings),
        **({"error": error_text} if error_text else {}),
    }
    tagged = [{**f, "auditor": auditor_id} for f in findings]
    return run_entry, tagged, (f"{auditor_id}: {error_text}" if error_text else None)


def run_project_audit(
    target: Path,
    only: set[str] | None = None,
    skip: set[str] | None = None,
    timeout: int = DEFAULT_TIMEOUT_S,
    jobs: int | None = None,
) -> dict[str, Any]:
    """Execute applicable auditors (bounded thread pool, deterministic order) and aggregate results."""
    ignore_prefixes = _load_ignore_prefixes(target)
    surfaces = _discover_surfaces(target)
    plan = _select_auditors(target, surfaces)
    errors: list[str] = []
    if only is not None:
        unavailable = only - {item[0] for item in plan}
        if unavailable:
            errors.append(f"Requested auditors not applicable or unknown: {', '.join(sorted(unavailable))}")
        plan = [item for item in plan if item[0] in only]
    if skip:
        excluded = {item[0] for item in plan if item[0] in skip}
        if only is not None and excluded:
            errors.append(f"Requested auditors also skipped: {', '.join(sorted(excluded))}")
        plan = [item for item in plan if item[0] not in skip]
    if not plan:
        errors.append("No applicable auditors selected.")

    runs: list[dict[str, Any]] = []
    all_findings: list[dict[str, Any]] = []
    workers = max(1, jobs if jobs is not None else min(8, os.cpu_count() or 4))

    if len(plan) <= 1 or workers == 1:
        ordered_results = [_execute_one_auditor(item, ignore_prefixes, timeout) for item in plan]
    else:
        with ThreadPoolExecutor(max_workers=min(workers, len(plan))) as pool:
            ordered_results = list(pool.map(lambda it: _execute_one_auditor(it, ignore_prefixes, timeout), plan))

    for run_entry, tagged_findings, err in ordered_results:
        if err:
            errors.append(err)
        runs.append(run_entry)
        all_findings.extend(tagged_findings)

    has_blocking = any(f.get("severity") in {"P0", "P1"} for f in all_findings)
    return {
        "target": str(target),
        "surfaces": sorted(surfaces),
        "auditors_run": runs,
        "total_findings": len(all_findings),
        "has_blocking": has_blocking,
        "complete": not errors,
        "errors": errors,
        "findings": all_findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Auto-detect repo surfaces and run matching open-skillbook auditors.")
    parser.add_argument("target", type=Path, help="Target project directory to audit.")
    parser.add_argument("--only", help="Comma-separated auditor IDs to include.")
    parser.add_argument("--skip", help="Comma-separated auditor IDs to exclude.")
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT_S, help="Per-auditor timeout in seconds (default: 60).")
    parser.add_argument("--jobs", type=int, default=None, help="Max concurrent auditor subprocesses (default: min(8, cpu_count); 1 = sequential).")
    parser.add_argument("--json", action="store_true", help="Emit aggregated JSON output.")
    args = parser.parse_args(argv)

    if not args.target.is_dir():
        print(f"ERROR: Target directory not found: {args.target}", file=sys.stderr)
        return 2

    only_set = {x.strip() for x in args.only.split(",") if x.strip()} if args.only is not None else None
    skip_set = {x.strip() for x in args.skip.split(",") if x.strip()} if args.skip else None

    report = run_project_audit(args.target, only=only_set, skip=skip_set, timeout=args.timeout, jobs=args.jobs)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        status = "complete" if report["complete"] else "incomplete"
        print(f"Open Skillbook Project Audit ({status}, {len(report['auditors_run'])} auditors): {report['total_findings']} finding(s)")
        for f in report["findings"]:
            print(f"[{f.get('severity', 'P?')}] ({f.get('auditor')}:{f.get('rule')}) {f.get('location')} -- {f.get('message')}")
        for error in report["errors"]:
            print(f"ERROR: {error}", file=sys.stderr)

    if not report["complete"]:
        return 2
    return 1 if report["has_blocking"] else 0


if __name__ == "__main__":
    sys.exit(main())
