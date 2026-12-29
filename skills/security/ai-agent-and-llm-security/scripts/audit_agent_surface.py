#!/usr/bin/env python3
"""audit_agent_surface.py: Static risk auditor for LLM & AI-agent codebases.

Detects high-confidence code-level hazards in Python/JS/TS agent apps:
- shell=True subprocesses and dynamic eval/exec/Function sinks
- unsanitized dangerouslySetInnerHTML / innerHTML assignments
- hardcoded provider/token prefixes in source files
- unbounded `while True:` orchestration loops without visible break/step limits
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", ".venv", "venv", "__pycache__", "tests"}
CODE_EXTS = {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}
MAX_BYTES = 1_500_000
SELF_PATH = Path(__file__).resolve()

RULES: list[tuple[str, str, re.Pattern[str], str]] = [
    (
        "P0",
        "shell-exec-sink",
        re.compile(r"\bsubprocess\.\w+\([^)]*shell\s*=\s*True|\bchild_process\.exec(?:Sync)?\("),
        "Avoid shell=True / child_process.exec in agent handlers; use argument lists and strict allowlists.",
    ),
    (
        "P0",
        "dynamic-code-eval",
        re.compile(r"(?<![.\w])(?:eval|exec)\s*\(|\bnew\s+Function\s*\("),
        "Avoid eval/exec/new Function on model-generated strings; isolate untrusted code execution in a sandbox.",
    ),
    (
        "P0",
        "hardcoded-provider-secret",
        re.compile(r"['\"](?:sk-[A-Za-z0-9_-]{20,}|(?:sk|rk)_(?:live|test)_[A-Za-z0-9]{16,}|AIza[0-9A-Za-z_-]{30,}|ghp_[0-9A-Za-z]{30,})['\"]"),
        "Possible hardcoded secret literal; load from environment/secret manager and keep out of prompts.",
    ),
    (
        "P1",
        "unsafe-html-sink",
        re.compile(r"dangerouslySetInnerHTML|\.innerHTML\s*="),
        "Ensure model/Markdown HTML is sanitized with an allowlist sanitizer (e.g., DOMPurify) before DOM insertion.",
    ),
    (
        "P1",
        "sql-string-interpolation",
        re.compile(r"\.execute\s*\(\s*(?:f['\"]|`[^`]*\$\{)"),
        "Interpolated SQL string in execute(); bind parameters cleanly and never inject model arguments.",
    ),
]


@dataclass
class AgentSecurityFinding:
    severity: str
    rule: str
    location: str
    message: str


def scan_file(path: Path, root: Path) -> list[AgentSecurityFinding]:
    """Scan a single source file for agent/LLM boundary hazards."""
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    rel = path.relative_to(root).as_posix() if path != root else path.name
    findings: list[AgentSecurityFinding] = []

    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith(("#", "//", "*")):
            continue
        for sev, rule_id, pat, msg in RULES:
            if pat.search(line):
                if rule_id == "unsafe-html-sink" and "DOMPurify" in line:
                    continue
                findings.append(AgentSecurityFinding(sev, rule_id, f"{rel}:{lineno}", msg))
        if re.match(r"^\s*while\s+(?:True|1|\(true\))\b", line):
            window = "\n".join(lines[lineno - 1 : min(len(lines), lineno + 18)])
            if not re.search(r"\b(?:max_steps|maxTurns|max_turns|step\s*[<>]=?|attempts\s*[<>]=?|break)\b", window):
                findings.append(
                    AgentSecurityFinding(
                        "P1",
                        "unbounded-agent-loop",
                        f"{rel}:{lineno}",
                        "Unbounded `while True` loop without visible step/turn limit nearby; enforce max_steps.",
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
    parser = argparse.ArgumentParser(description="Audit AI/agent source files for static boundary hazards.")
    parser.add_argument("target", type=Path, help="File or directory to audit.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.target.exists():
        print(f"ERROR: Target not found: {args.target}", file=sys.stderr)
        return 2

    files = [args.target] if args.target.is_file() else _walk_files(args.target, SKIP_DIRS)
    base = args.target.parent if args.target.is_file() else args.target
    findings: list[AgentSecurityFinding] = []

    for p in files:
        if any(part in SKIP_DIRS for part in p.parts) or not p.is_file() or p.is_symlink() or p.suffix.lower() not in CODE_EXTS:
            continue
        if p.resolve() == SELF_PATH or p.stat().st_size > MAX_BYTES:
            continue
        findings.extend(scan_file(p, base))

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Agent Security Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
