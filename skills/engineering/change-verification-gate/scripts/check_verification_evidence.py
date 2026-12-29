#!/usr/bin/env python3
"""check_verification_evidence.py: Audit a verification report for snapshot-matched evidence.

Checks each report file (.md/.txt/.json) for the evidence a readiness verdict needs:
- P0: No snapshot pin (commit/SHA/staged/working-tree/diff) — verdict cannot be tied to reviewed code
- P1: No executed commands visible — claims are not backed by runs
- P1: No outcomes (pass/fail/exit codes) — results are not recorded
- P1: No verdict (PASS/FAIL/CONDITIONAL/BLOCKED) — gate did not decide
- P2: No UNVERIFIED/BLOCKED declaration — unrun checks are silently treated as passing

Structured JSON verification manifests (when a .json file parses as a dict containing
`verdict`, `commands`, or `commit`) are also validated structurally:
- P0: Missing/invalid `commit` / `snapshot` SHA pin (or unreachable SHA when `--verify-git`)
- P0: `verdict` is `PASS` while any command exited non-zero (`exit_code != 0`)
- P1: `verdict` is `PASS` while `skipped` commands exist without `CONDITIONAL` verdict
- P1: Missing `commands` list or entries missing `command`/`exit_code`
- P2: Missing `unverified` array declaration
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", ".venv", "venv", "__pycache__"}
REPORT_EXTS = {".md", ".txt", ".json"}
MAX_BYTES = 1_500_000
SELF_PATH = Path(__file__).resolve()

SNAPSHOT_RE = re.compile(r"\b(?:commit|sha\b|staged|working[\s-]*tree|diff|snapshot|HEAD\b|PR #?\d+)", re.I)
COMMAND_RE = re.compile(r"```|\bran\b|\brun:|command:|\$\s+\w", re.I)
OUTCOME_RE = re.compile(r"\bpass(?:ed)?\b|\bfail(?:ed|ure)?\b|exit\s*(?:code\s*)?\d+|✓|✗|OK\b", re.I)
VERDICT_RE = re.compile(r"\b(?:PASS|FAIL|CONDITIONAL|BLOCKED)\b")
UNVERIFIED_RE = re.compile(r"unverified|blocked|not run|manual(?:ly)?\s+(?:check|verif)|UNTESTED", re.I)
SHA_RE = re.compile(r"^[0-9a-fA-F]{7,40}$")
VALID_VERDICTS = {"PASS", "FAIL", "CONDITIONAL", "BLOCKED"}


@dataclass
class EvidenceFinding:
    severity: str
    rule: str
    location: str
    message: str


def _verify_git_commit(sha: str, repo: Path) -> bool | None:
    git_bin = shutil.which("git")
    if not git_bin or not (repo / ".git").exists():
        return None
    proc = subprocess.run(
        [git_bin, "-C", str(repo), "cat-file", "-e", f"{sha}^{{commit}}"],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    return proc.returncode == 0


def scan_structured_json(data: dict, rel: str, verify_git: bool, repo: Path) -> list[EvidenceFinding]:
    """Validate structured JSON verification evidence manifests."""
    findings: list[EvidenceFinding] = []

    def add(severity: str, rule: str, message: str) -> None:
        findings.append(EvidenceFinding(severity, rule, rel, message))

    snapshot = data.get("commit") or data.get("snapshot") or data.get("sha")
    if not isinstance(snapshot, str) or not snapshot.strip():
        add("P0", "missing-snapshot-pin", "Structured report lacks `commit`/`snapshot`/`sha` pin.")
    elif verify_git and SHA_RE.match(snapshot.strip()):
        exists = _verify_git_commit(snapshot.strip(), repo)
        if exists is False:
            add("P0", "unknown-snapshot-commit", f"Pinned commit `{snapshot.strip()}` was not found in git repo {repo}.")

    verdict = data.get("verdict")
    if not isinstance(verdict, str) or verdict.upper() not in VALID_VERDICTS:
        add("P1", "missing-verdict", "Structured report must set `verdict` to PASS, FAIL, CONDITIONAL, or BLOCKED.")
        verdict_u = ""
    else:
        verdict_u = verdict.upper()

    commands = data.get("commands")
    failed_cmds = 0
    if not isinstance(commands, list) or not commands:
        add("P1", "missing-executed-commands", "Structured report must include a non-empty `commands` list.")
    else:
        for idx, item in enumerate(commands):
            if not isinstance(item, dict) or "command" not in item or "exit_code" not in item:
                add("P1", "malformed-command-entry", f"`commands[{idx}]` must contain `command` and `exit_code`.")
                continue
            code = item.get("exit_code")
            if not isinstance(code, int) or isinstance(code, bool):
                add("P1", "malformed-command-entry", f"`commands[{idx}].exit_code` must be an integer.")
            elif code != 0:
                failed_cmds += 1

    if verdict_u == "PASS" and failed_cmds > 0:
        add("P0", "verdict-contradicts-exit-code", f"`verdict` is PASS despite {failed_cmds} command(s) exiting non-zero.")

    skipped = data.get("skipped")
    skipped_count = len(skipped) if isinstance(skipped, list) else (skipped if isinstance(skipped, int) and not isinstance(skipped, bool) else 0)
    if verdict_u == "PASS" and skipped_count > 0:
        add("P1", "pass-with-skipped-checks", f"`verdict` is PASS with {skipped_count} skipped check(s); use CONDITIONAL or explain skips.")

    if "unverified" not in data or not isinstance(data.get("unverified"), list):
        add("P2", "missing-unverified-declaration", "Structured report should include an `unverified` list (empty `[]` if none).")
    return findings


def scan_file(path: Path, root: Path, *, verify_git: bool = False, repo: Path | None = None) -> list[EvidenceFinding]:
    """Check one report file for required snapshot-matched evidence markers."""
    findings: list[EvidenceFinding] = []
    text = path.read_text(encoding="utf-8", errors="replace")
    rel = path.relative_to(root).as_posix() if path != root else path.name

    if path.suffix.lower() == ".json":
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            parsed = None
        if isinstance(parsed, dict) and ({"verdict", "commands", "commit", "snapshot", "sha"} & parsed.keys()):
            return scan_structured_json(parsed, rel, verify_git, repo or root)

    def add(severity: str, rule: str, message: str) -> None:
        findings.append(EvidenceFinding(severity, rule, rel, message))

    if not SNAPSHOT_RE.search(text):
        add("P0", "missing-snapshot-pin", "Report never pins the reviewed snapshot (commit/SHA, staged diff, or working tree); a verdict without a snapshot proves nothing about the code under review.")
    if not COMMAND_RE.search(text):
        add("P1", "missing-executed-commands", "Report shows no executed commands; list the exact commands that were run so claims are reproducible.")
    if not OUTCOME_RE.search(text):
        add("P1", "missing-outcomes", "Report records no outcomes (pass/fail or exit codes); record each command's result, not just that it ran.")
    if not VERDICT_RE.search(text):
        add("P1", "missing-verdict", "Report reaches no verdict (PASS / FAIL / CONDITIONAL / BLOCKED); the gate must decide.")
    if not UNVERIFIED_RE.search(text):
        add("P2", "missing-unverified-declaration", "Report never declares unverified/blocked checks; list what was not run as UNVERIFIED instead of implying full coverage.")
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
    parser = argparse.ArgumentParser(description="Check verification report(s) for snapshot-matched evidence.")
    parser.add_argument("target", type=Path, help="Report file or directory of reports to check.")
    parser.add_argument("--verify-git", action="store_true", help="Verify pinned commit SHA exists in --repo (or cwd).")
    parser.add_argument("--repo", type=Path, default=Path("."), help="Git repository path for --verify-git.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.target.exists():
        print(f"ERROR: Target not found: {args.target}", file=sys.stderr)
        return 2

    files = [args.target] if args.target.is_file() else _walk_files(args.target, SKIP_DIRS)
    base = args.target.parent if args.target.is_file() else args.target
    findings: list[EvidenceFinding] = []

    for p in files:
        if p.resolve() == SELF_PATH or not p.is_file() or p.is_symlink():
            continue
        if p.suffix.lower() not in REPORT_EXTS or p.stat().st_size > MAX_BYTES:
            continue
        findings.extend(scan_file(p, base, verify_git=args.verify_git, repo=args.repo))

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Verification Evidence Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
