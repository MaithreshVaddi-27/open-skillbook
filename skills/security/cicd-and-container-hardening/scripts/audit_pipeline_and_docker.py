#!/usr/bin/env python3
"""audit_pipeline_and_docker.py: Static linter for GitHub Actions YAML & Dockerfiles.

Zero external dependencies. Detects:
- Workflows: P0 pull_request_target checking out PR head; P0 inline ${{ github.event.* }} / head_ref
  inside run steps; P1 missing/broad permissions; P1 third-party uses: not pinned to 40-hex SHA
- Dockerfiles: P0 secret-looking ARG/ENV variables; P1 FROM ...:latest; P1 missing USER directive
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "dist", "build", "__pycache__"}
MAX_BYTES = 1_500_000

UNTRUSTED_CTX_RE = re.compile(
    r"\$\{\{\s*(?:github\.event\.(?:issue|pull_request|comment|discussion|review|pages_build|commits)\.[^}]+|github\.head_ref)\s*\}\}"
)
SHA_USES_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_./-]+@[0-9a-fA-F]{40}\b")
SECRET_DOCKER_VAR_RE = re.compile(
    r"^\s*(?:ARG|ENV)\s+[A-Z0-9_]*(?:SECRET|TOKEN|PASSWORD|PASSWD|API_KEY|PRIVATE_KEY|ACCESS_KEY)\b",
    re.I,
)


@dataclass
class PipelineFinding:
    severity: str
    rule: str
    location: str
    message: str


def audit_workflow(path: Path, root: Path) -> list[PipelineFinding]:
    """Audit a single GitHub Actions workflow file."""
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    rel = path.relative_to(root).as_posix() if path != root else path.name
    findings: list[PipelineFinding] = []

    has_prt = bool(re.search(r"\bpull_request_target\b", text))
    checks_out_head = bool(re.search(r"github\.event\.pull_request\.head\.(?:sha|ref)|refs/pull/\$\{\{", text))
    if has_prt and checks_out_head:
        findings.append(
            PipelineFinding(
                "P0",
                "pwn-request-checkout",
                f"{rel}:1",
                "pull_request_target combined with PR head checkout lets fork code run with write token/secrets.",
            )
        )

    # AI-agent action vectors: attacker-controlled event data reaching an agent prompt,
    # or a sandbox/allowlist configuration that removes the agent's guardrails.
    has_ai_action = bool(
        re.search(r"(?:claude-code-action|run-gemini-cli|gemini-cli-action|codex-action|actions/ai-inference)", text)
    )
    if has_ai_action:
        for lineno, line in enumerate(lines, start=1):
            if re.match(r"\s*(?:direct_prompt|override_prompt|prompt|prompt-file)\s*:", line) and UNTRUSTED_CTX_RE.search(line):
                findings.append(
                    PipelineFinding(
                        "P0",
                        "ai-prompt-expression-injection",
                        f"{rel}:{lineno}",
                        "Untrusted GitHub event expression flows directly into an AI agent prompt; fetch it as data at runtime instead of interpolating it into the prompt.",
                    )
                )
        if re.search(
            r"^\s*[A-Za-z_][A-Za-z0-9_]*\s*:[^\n]*\$\{\{\s*(?:github\.event\.(?:issue|pull_request|comment|discussion|review|pages_build|commits)\.[^}]+|github\.head_ref)\s*\}\}",
            text,
            re.M,
        ):
            findings.append(
                PipelineFinding(
                    "P1",
                    "ai-env-intermediary-possible",
                    f"{rel}:1",
                    "Event data is bound into env: in a workflow that runs an AI agent; verify no prompt field reads that variable (indirect injection path).",
                )
            )
    if re.search(r"danger-full-access|--yolo|safety-strategy\s*:\s*unsafe|Bash\(\*\)", text):
        findings.append(
            PipelineFinding(
                "P1",
                "dangerous-ai-sandbox-config",
                f"{rel}:1",
                "AI agent sandbox is effectively disabled (danger-full-access/--yolo/unsafe/Bash(*)); with any injection path this becomes unguarded code execution.",
            )
        )
    if re.search(r"(?:allowed_non_write_users|allow-users|allowed_bots|allow-bots)\s*:\s*[\"']?\*", text):
        findings.append(
            PipelineFinding(
                "P1",
                "wildcard-ai-allowlist",
                f"{rel}:1",
                "AI agent trigger allowlist is a wildcard; any actor can invoke the agent. Scope it to named trusted users/bots.",
            )
        )

    if not re.search(r"^\s*permissions\s*:", text, re.M):
        findings.append(
            PipelineFinding(
                "P1",
                "missing-permissions",
                f"{rel}:1",
                "Workflow lacks explicit `permissions:` block; declare minimal `permissions: contents: read`.",
            )
        )
    elif re.search(r"^\s*permissions\s*:\s*write-all\b", text, re.M):
        findings.append(
            PipelineFinding(
                "P1",
                "broad-permissions",
                f"{rel}:1",
                "`permissions: write-all` violates least privilege; scope permissions explicitly.",
            )
        )

    in_run_block = False
    run_indent = -1
    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(line) - len(line.lstrip())
        if in_run_block and indent <= run_indent and not stripped.startswith(("-", "|", ">")):
            in_run_block = False

        if re.match(r"^(?:-\s*)?run\s*:", stripped):
            in_run_block = True
            run_indent = indent
            if UNTRUSTED_CTX_RE.search(line):
                findings.append(
                    PipelineFinding(
                        "P0",
                        "workflow-expression-injection",
                        f"{rel}:{lineno}",
                        "Untrusted GitHub event expression interpolated inline in `run:`; pass via `env:` instead.",
                    )
                )
            continue

        if in_run_block and UNTRUSTED_CTX_RE.search(line):
            findings.append(
                PipelineFinding(
                    "P0",
                    "workflow-expression-injection",
                    f"{rel}:{lineno}",
                    "Untrusted GitHub event expression interpolated inside multi-line `run:`; pass via `env:`.",
                )
            )

        uses_match = re.match(r"^(?:-\s*)?uses\s*:\s*[\"']?([^\"'\s#]+)", stripped)
        if uses_match:
            ref = uses_match.group(1)
            if not ref.startswith(("./", "docker://")) and not SHA_USES_RE.match(ref):
                findings.append(
                    PipelineFinding(
                        "P1",
                        "unpinned-action-ref",
                        f"{rel}:{lineno}",
                        f"Third-party action `{ref}` is not pinned to a full 40-char commit SHA.",
                    )
                )

    return findings


def audit_dockerfile(path: Path, root: Path) -> list[PipelineFinding]:
    """Audit a single Dockerfile for layer secrets, mutable tags, and root execution."""
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    rel = path.relative_to(root).as_posix() if path != root else path.name
    findings: list[PipelineFinding] = []
    has_non_root_user = False

    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if SECRET_DOCKER_VAR_RE.match(line):
            findings.append(
                PipelineFinding(
                    "P0",
                    "dockerfile-baked-secret",
                    f"{rel}:{lineno}",
                    "Secret-named ARG/ENV in Dockerfile persists in image history; use BuildKit secret mount or runtime env.",
                )
            )
        if re.match(r"^FROM\s+[^\s@]+:latest(?:\s|$)", stripped, re.I):
            findings.append(
                PipelineFinding(
                    "P1",
                    "dockerfile-latest-tag",
                    f"{rel}:{lineno}",
                    "Base image uses mutable `:latest` tag; pin an explicit version or `@sha256:` digest.",
                )
            )
        user_match = re.match(r"^USER\s+(\S+)", stripped, re.I)
        if user_match and user_match.group(1).lower() not in {"root", "0", "0:0"}:
            has_non_root_user = True

    if re.search(r"^FROM\s+", text, re.M) and not has_non_root_user:
        findings.append(
            PipelineFinding(
                "P1",
                "dockerfile-runs-as-root",
                f"{rel}:1",
                "Dockerfile has no non-root `USER` directive; container processes default to root.",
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
    parser = argparse.ArgumentParser(description="Lint GitHub Actions workflows and Dockerfiles for security hazards.")
    parser.add_argument("target", type=Path, help="Repository directory or workflow/Dockerfile path.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.target.exists():
        print(f"ERROR: Target not found: {args.target}", file=sys.stderr)
        return 2

    files = [args.target] if args.target.is_file() else _walk_files(args.target, SKIP_DIRS)
    base = args.target.parent if args.target.is_file() else args.target
    findings: list[PipelineFinding] = []

    for p in files:
        if any(part in SKIP_DIRS for part in p.parts) or not p.is_file() or p.is_symlink() or p.stat().st_size > MAX_BYTES:
            continue
        posix = p.as_posix()
        name = p.name
        if ".github/workflows/" in posix and p.suffix.lower() in {".yml", ".yaml"}:
            findings.extend(audit_workflow(p, base))
        elif name == "Dockerfile" or name.startswith("Dockerfile."):
            findings.extend(audit_dockerfile(p, base))

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Pipeline & Docker Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
