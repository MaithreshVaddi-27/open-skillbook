#!/usr/bin/env python3
"""_common.py: Shared Python 3.10+ stdlib helpers for REPO-LEVEL scripts only.

Do NOT import this module from individual skill scripts under `skills/*/*/scripts/`.
Individual skill helpers must remain self-contained so single-skill `npx skills add`
installs work without copying the repository `scripts/` directory.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import subprocess
from collections.abc import Iterator
from pathlib import Path
from typing import Any

DEFAULT_SKIP_DIRS = frozenset({
    ".git",
    "node_modules",
    ".next",
    ".nuxt",
    "dist",
    "build",
    ".venv",
    "venv",
    "__pycache__",
})
CMD_META_RE = re.compile(r"[%&|<>^!\r\n]")


def utc_now_iso() -> str:
    """Return an ISO-8601 UTC timestamp with second precision."""
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def normalize_newlines(text: str) -> str:
    """Normalize CRLF and lone CR line endings to LF."""
    return text.replace("\r\n", "\n").replace("\r", "\n")


def canonical_json_dumps(payload: Any) -> str:
    """Serialize JSON deterministically for manifests and eval artifacts."""
    return json.dumps(payload, indent=2, sort_keys=False, ensure_ascii=False) + "\n"


def pruned_walk(root: Path, skip_dirs: frozenset[str] = DEFAULT_SKIP_DIRS) -> Iterator[Path]:
    """Yield non-symlink files under `root`, pruning `skip_dirs` before descending."""
    for dirpath, dirnames, filenames in os.walk(root, topdown=True, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if d not in skip_dirs)
        base = Path(dirpath)
        for name in sorted(filenames):
            path = base / name
            if not path.is_symlink() and path.is_file():
                yield path


def safe_run(
    argv: list[str],
    *,
    cwd: Path | None = None,
    timeout: int = 60,
    env: dict[str, str] | None = None,
    input_text: str | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run an executable without `shell=True`, guarding Windows `.cmd`/`.bat` shims."""
    if not argv:
        raise ValueError("argv must not be empty")
    exe = shutil.which(argv[0]) if not Path(argv[0]).is_file() else argv[0]
    if not exe:
        raise FileNotFoundError(f"Executable not found on PATH: {argv[0]}")
    if os.name == "nt" and exe.lower().endswith((".cmd", ".bat")):
        if any(CMD_META_RE.search(arg) for arg in argv[1:]):
            raise ValueError("Refusing to pass cmd.exe metacharacters to Windows .cmd/.bat shim without shell=True")
    full_env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    if env:
        full_env.update(env)
    return subprocess.run(
        [exe, *argv[1:]],
        cwd=cwd,
        env=full_env,
        input=input_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        shell=False,
        check=False,
    )


def git_head_sha(repo: Path) -> str:
    """Return the current HEAD commit SHA, or 'unknown' if Git is unavailable."""
    try:
        res = safe_run(["git", "rev-parse", "HEAD"], cwd=repo, timeout=10)
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return "unknown"
    return res.stdout.strip() if res.returncode == 0 and res.stdout.strip() else "unknown"
