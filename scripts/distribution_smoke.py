#!/usr/bin/env python3
"""Distribution smoke test for `npx skills` installs (CI + local).

Exercises, in throwaway temp dirs only (never the real home):
project --copy install for every claimed agent flag, canonical
.agents/skills layout, lockfile hash, list, duplicate re-add,
invalid-agent rejection, remove, and a faked-HOME global install.

Usage: python scripts/distribution_smoke.py [--json]
Exit: 0 = all checks pass, 1 = a check failed, 2 = usage/environment error.
Stdlib only. Requires Node >= 22 on PATH (npx).
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SKILLS_CLI = "skills@1.10.1"
AGENTS = [
    "claude-code", "opencode", "codex", "cursor", "droid",
    "gemini-cli", "github-copilot", "antigravity-cli",
]
SKILL = "root-cause-debugger"
TIMEOUT_S = 240


def run_cli(args: list[str], cwd: Path, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    npx = shutil.which("npx")
    if not npx:
        raise RuntimeError("npx not found on PATH; install Node >= 22")
    full_env = dict(os.environ)
    if env:
        full_env.update(env)
    if os.name == "nt":
        # cmd.exe quoting differs from POSIX shlex; list2cmdline is the
        # Windows-native argv->command-line conversion.
        command = subprocess.list2cmdline([npx, "-y", SKILLS_CLI, *args])
        return subprocess.run(command, cwd=cwd, capture_output=True, text=True,
                              encoding="utf-8", errors="replace",
                              timeout=TIMEOUT_S, shell=True, env=full_env)
    return subprocess.run([npx, "-y", SKILLS_CLI, *args], cwd=cwd,
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=TIMEOUT_S, env=full_env)


def check(results: list[dict], name: str, ok: bool, detail: str = "") -> None:
    results.append({"check": name, "ok": ok, "detail": detail[:300]})
    print(f"{'PASS' if ok else 'FAIL'}: {name}" + (f" -- {detail[:160]}" if detail and not ok else ""))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="emit JSON results")
    args = parser.parse_args()
    results: list[dict] = []

    try:
        with tempfile.TemporaryDirectory(prefix="skillbook-dist-") as tmp_raw:
            tmp = Path(tmp_raw)
            proj = tmp / "proj"
            proj.mkdir()
            fake_home = tmp / "home"
            fake_home.mkdir()

            r = run_cli(["add", str(REPO), "-a", *AGENTS, "-s", SKILL, "-y", "--copy", "--json"], proj)
            installed = proj / ".agents" / "skills" / SKILL / "SKILL.md"
            check(results, "project copy-install exits 0", r.returncode == 0, r.stdout + r.stderr)
            check(results, "canonical .agents/skills layout", installed.is_file())
            check(results, "copy mode is not a symlink", installed.is_file() and not installed.is_symlink())
            lock = proj / "skills-lock.json"
            lock_data = json.loads(lock.read_text(encoding="utf-8")) if lock.is_file() else {}
            entry = lock_data.get("skills", {}).get(SKILL, {})
            check(results, "lockfile records hash + copy mode",
                  bool(entry.get("computedHash")) and entry.get("installMode") == "copy", str(entry))

            r = run_cli(["list", "--json"], proj)
            try:
                listed = {item.get("name") for item in json.loads(r.stdout.split("npm notice")[-1].strip() or "[]") if isinstance(item, dict)}
            except json.JSONDecodeError:
                listed = set()
            if SKILL not in listed and SKILL in r.stdout:
                listed = {SKILL}
            check(results, "list reports installed skill", r.returncode == 0 and SKILL in listed, r.stdout)

            r = run_cli(["add", str(REPO), "-a", "claude-code", "-s", SKILL, "-y", "--copy", "--json"], proj)
            check(results, "duplicate install tolerated (overwrite)", r.returncode == 0, r.stdout + r.stderr)

            r = run_cli(["add", str(REPO), "-a", "not-a-real-agent", "-s", SKILL, "-y"], proj)
            out = r.stdout + r.stderr
            check(results, "invalid agent rejected loudly", r.returncode != 0 and "Invalid agents" in out, out)

            fake_env = {"HOME": str(fake_home), "USERPROFILE": str(fake_home)}
            r = run_cli(["add", str(REPO), "-a", "claude-code", "codex", "-s", SKILL, "-g", "-y", "--json"],
                        proj, env=fake_env)
            global_skill = fake_home / ".agents" / "skills" / SKILL / "SKILL.md"
            check(results, "global install under faked HOME", r.returncode == 0 and global_skill.is_file(),
                  r.stdout + r.stderr)

            r = run_cli(["remove", SKILL, "-y"], proj)
            check(results, "remove cleans project install", r.returncode == 0 and not installed.exists(),
                  r.stdout + r.stderr)
    except (RuntimeError, subprocess.TimeoutExpired, OSError) as exc:
        check(results, "smoke environment runnable", False, str(exc))

    passed = bool(results) and all(item["ok"] for item in results)
    if args.json:
        print(json.dumps({"ok": passed, "results": results}, indent=2))
    else:
        print(f"{sum(1 for i in results if i['ok'])}/{len(results)} checks passed")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
