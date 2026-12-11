#!/usr/bin/env python3
"""In-host activation smoke for Open Skillbook skills.

Installs one skill into a throwaway project at each host's native project
path (copy, never symlink), then runs the host headless with:
  1. a discovery+task prompt matching the skill description, and
  2. an unrelated prompt (must NOT invoke the skill).
Invocation evidence comes from structured output where available
(opencode/claude stream-json tool events, agy json, droid exec text).

Usage: python scripts/harness_smoke.py [--host opencode|claude|droid|agy] [--json] [--timeout 240]
Exit: 0 = invoked on match and not on mismatch, 1 = wrong activation, 2 = host unavailable/error.
Stdlib only. Requires the host CLI on PATH and its normal credentials.
"""

from __future__ import annotations

import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SKILL_NAME = "root-cause-debugger"
SKILL_DIR = next(REPO.glob(f"skills/*/{SKILL_NAME}"))

MATCH_PROMPT = (
    "First list the names of skills available in this project, one per line. Then: "
    "our checkout passes locally but crashes in CI with "
    "'TypeError: cannot read price of undefined in total()'. "
    "Find the first broken invariant causing it."
)
NOMATCH_PROMPT = "Write a haiku about autumn leaves. Nothing else."

HOST_PROJECT_PATHS = {
    "opencode": ".opencode/skills",
    "claude": ".claude/skills",
    "droid": ".factory/skills",
    "agy": ".agents/skills",
}


def run_cmd(argv: list[str], cwd: Path, timeout: int) -> subprocess.CompletedProcess[str]:
    if os.name == "nt":
        command = subprocess.list2cmdline(argv)
        return subprocess.run(command, cwd=cwd, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=timeout, shell=True)
    return subprocess.run(argv, cwd=cwd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout)


def host_argv(host: str, prompt: str) -> list[str]:
    if host == "opencode":
        return ["opencode", "run", "--format", "json", "--auto", prompt]
    if host == "claude":
        return ["claude", "-p", "--verbose", "--output-format", "stream-json", prompt]
    if host == "droid":
        return ["droid", "exec", "--auto", "medium", prompt]
    if host == "agy":
        return ["agy", "--output-format", "json", "--dangerously-skip-permissions", f"--print={prompt}"]
    raise ValueError(host)


def invoked_in_output(host: str, text: str) -> bool:
    """True only with positive evidence a skill tool fired for SKILL_NAME.

    opencode/claude stream-json: a single-line event carrying both the skill
    tool name and this skill's id/name. droid/agy text/json: the response must
    reference the skill at its installed project path (their transcripts echo
    loaded skills by path); a bare name mention -- e.g. the discovery listing
    the match prompt asks for first -- does not count as invocation.
    """
    if host in ("opencode", "claude"):
        for line in text.splitlines():
            lowered = line.lower()
            is_tool_event = "tool_use" in lowered or '"tool":"skill"' in lowered or '"tool": "skill"' in lowered
            if is_tool_event and SKILL_NAME in lowered:
                return True
        return False
    return f"{HOST_PROJECT_PATHS[host]}/{SKILL_NAME}" in text


AUTH_ERROR_MARKERS = (
    "not logged in", "please run /login", "authentication failed",
    "no active subscription", "payment required",
)


def is_auth_error(text: str) -> bool:
    """True when host output shows missing credentials/subscription (BLOCKED, not FAIL)."""
    lowered = text.lower()
    return any(marker in lowered for marker in AUTH_ERROR_MARKERS)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", choices=["opencode", "claude", "droid", "agy"], required=True)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--timeout", type=int, default=240)
    args = parser.parse_args()

    if not shutil.which(args.host if args.host != "agy" else "agy"):
        print(f"ERROR: host CLI '{args.host}' not on PATH", file=sys.stderr)
        return 2

    results: dict = {"host": args.host, "skill": SKILL_NAME}
    try:
        with tempfile.TemporaryDirectory(prefix=f"skillbook-{args.host}-") as tmp:
            proj = Path(tmp) / "proj"
            dest = proj / HOST_PROJECT_PATHS[args.host] / SKILL_NAME
            dest.parent.mkdir(parents=True)
            shutil.copytree(SKILL_DIR, dest)
            results["project_path"] = str(dest.relative_to(proj))

            for label, prompt, expect in (("match", MATCH_PROMPT, True), ("nomatch", NOMATCH_PROMPT, False)):
                try:
                    r = run_cmd(host_argv(args.host, prompt), proj, args.timeout)
                    out = (r.stdout or "") + (r.stderr or "")
                    if is_auth_error(out):
                        results[label] = {"error": "auth: host not logged in / no active subscription (BLOCKED, not FAIL)",
                                          "expect_invoked": expect, "exit": r.returncode}
                        continue
                    invoked = invoked_in_output(args.host, out)
                    discovered = SKILL_NAME in out
                    results[label] = {
                        "exit": r.returncode,
                        "invoked": invoked,
                        "discovered_or_mentioned": discovered,
                        "expect_invoked": expect,
                        "output_tail": out[-1200:],
                    }
                except subprocess.TimeoutExpired:
                    results[label] = {"error": f"timeout after {args.timeout}s", "expect_invoked": expect}
    except OSError as exc:
        results["error"] = str(exc)

    match = results.get("match", {})
    nomatch = results.get("nomatch", {})
    ok = bool(match.get("invoked")) and not nomatch.get("invoked", True)
    results["ok"] = ok
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        print(f"host={args.host} ok={ok} match_invoked={match.get('invoked')} nomatch_invoked={nomatch.get('invoked')}")
        for label in ("match", "nomatch"):
            entry = results.get(label, {})
            if "error" in entry:
                print(f"  {label}: ERROR {entry['error']}")
            elif entry:
                print(f"  {label}: exit={entry.get('exit')} mentioned={entry.get('discovered_or_mentioned')}")
    if "error" in results or "error" in match or "error" in nomatch:
        return 2
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
