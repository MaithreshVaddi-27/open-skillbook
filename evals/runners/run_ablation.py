#!/usr/bin/env python3
"""run_ablation.py: Reproducible A0 / A1 / A2 skill benchmark harness runner.

Runs verifier-backed task directories under `evals/tasks/<skill>/<task-id>/` inside
fresh disposable copies of `workspace/`. Captures exact commit SHA, wall duration,
token usage (when exposed by executor JSON), and real tool-trace activation evidence.

Task layout:
  evals/tasks/<skill>/<task-id>/
    task.json        {"id", "skill", "prompt_file", "verifier", "read_only"}
    prompt.md        Realistic prompt (never mentions skill name)
    workspace/       Starting fixture repository (copied per arm & trial)
    verifier.py      Deterministic checker: python verifier.py <workspace> --output <path> -> exit 0 PASS, 1 FAIL

Modes:
  --mode verify-only   Run each task's `verifier.py` against its untouched `workspace/`
                       (proves broken fixtures fail baseline deterministically with 0 LLM cost).
  --mode reference     Run each task's `verifier.py` against its optional `reference/` dir
                       (proves golden solutions pass deterministically).
  --mode command       Run an external agent executor command template per arm:
                       e.g. --cmd-a0 "..." --cmd-a2 "..." (no shell=True; argv JSON template).

Outputs a commit-pinned JSON artifact suitable for `evals/runners/render_review.py`
and `evals/runners/analyze_eval_runs.py compare`.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_TASKS = ROOT / "evals" / "tasks"
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))
if str(ROOT / "evals" / "runners") not in sys.path:
    sys.path.insert(0, str(ROOT / "evals" / "runners"))

from _common import canonical_json_dumps, git_head_sha, safe_run, utc_now_iso  # noqa: E402
from analyze_eval_runs import compare_runs  # noqa: E402


def discover_tasks(tasks_root: Path, only_skills: set[str] | None = None) -> list[dict[str, Any]]:
    tasks: list[dict[str, Any]] = []
    if not tasks_root.is_dir():
        return tasks
    for meta_path in sorted(tasks_root.glob("*/*/task.json")):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        tdir = meta_path.parent
        skill = meta.get("skill") or tdir.parent.name
        if only_skills and skill not in only_skills:
            continue
        workspace = tdir / meta.get("workspace_dir", "workspace")
        verifier = tdir / meta.get("verifier", "verifier.py")
        prompt_file = tdir / meta.get("prompt_file", "prompt.md")
        reference = tdir / meta.get("reference_dir", "reference")
        tasks.append({
            "id": meta["id"],
            "skill": skill,
            "dir": tdir,
            "workspace": workspace,
            "verifier": verifier,
            "prompt_file": prompt_file,
            "reference": reference if reference.is_dir() else None,
            "read_only": bool(meta.get("read_only", False)),
            "timeout_s": int(meta.get("timeout_s", 60)),
        })
    return tasks


def run_verifier(verifier: Path, workspace: Path, output_file: Path, timeout_s: int) -> dict[str, Any]:
    start = time.monotonic()
    res = safe_run(
        [sys.executable, str(verifier), str(workspace), "--output", str(output_file)],
        cwd=workspace,
        timeout=timeout_s,
    )
    elapsed_ms = round((time.monotonic() - start) * 1000)
    detail: dict[str, Any] = {}
    if res.stdout.strip().startswith("{"):
        try:
            detail = json.loads(res.stdout)
        except json.JSONDecodeError:
            detail = {"raw_stdout": res.stdout[-500:]}
    else:
        detail = {"raw_stdout": res.stdout[-500:], "raw_stderr": res.stderr[-500:]}
    return {
        "passed": res.returncode == 0,
        "exit_code": res.returncode,
        "duration_ms": elapsed_ms,
        "detail": detail,
        "skill_activated": None,
    }


def _run_executor_trial(
    argv_template: list[str],
    workspace: Path,
    prompt_text: str,
    skill_dir: Path | None,
    timeout_s: int,
) -> tuple[Path, bool, dict[str, Any], int]:
    """Run an external executor command inside workspace and collect output + activation trace."""
    start = time.monotonic()
    output_file = workspace / ".agent-output.txt"
    rendered = [
        arg.replace("{workspace}", str(workspace))
           .replace("{prompt}", prompt_text)
           .replace("{skill_dir}", str(skill_dir or ""))
        for arg in argv_template
    ]
    try:
        res = safe_run(rendered, cwd=workspace, timeout=timeout_s)
    except subprocess.TimeoutExpired:
        elapsed_ms = round((time.monotonic() - start) * 1000)
        output_file.write_text("ERROR: executor timed out\n", encoding="utf-8")
        return output_file, False, {"executor_exit": -1, "executor_timed_out": True}, elapsed_ms
    elapsed_ms = round((time.monotonic() - start) * 1000)
    combined = (res.stdout or "") + (res.stderr or "")
    output_file.write_text(combined, encoding="utf-8")

    activated = False
    if skill_dir is not None:
        skill_name = skill_dir.name.lower()
        normalized = combined.replace("\\", "/").lower()
        if f".agents/skills/{skill_name}" in normalized or f".opencode/skills/{skill_name}" in normalized or f".claude/skills/{skill_name}" in normalized:
            activated = True
        else:
            for line in combined.splitlines():
                s = line.strip()
                if s.startswith("{"):
                    try:
                        ev = json.loads(s)
                    except json.JSONDecodeError:
                        continue
                    dump = json.dumps(ev).lower()
                    if '"skill"' in dump and skill_name in dump and ("tool_use" in dump or '"tool":' in dump):
                        activated = True
                        break
    return output_file, activated, {"executor_exit": res.returncode}, elapsed_ms


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tasks-dir", type=Path, default=DEFAULT_TASKS)
    parser.add_argument("--mode", choices=["verify-only", "reference", "command"], default="verify-only")
    parser.add_argument("--only-skills", help="Comma-separated skill names to include.")
    parser.add_argument("--trials", type=int, default=1)
    parser.add_argument("--exec-timeout", type=int, default=180, help="Executor timeout in seconds (command mode).")
    parser.add_argument("--cmd-a0", help="JSON argv list for baseline executor (command mode).")
    parser.add_argument("--cmd-a2", help="JSON argv list for with-skill executor (command mode).")
    parser.add_argument("--json", type=Path, help="Optional output artifact path.")
    args = parser.parse_args(argv)

    only = {s.strip() for s in args.only_skills.split(",") if s.strip()} if args.only_skills else None
    tasks = discover_tasks(args.tasks_dir, only)
    if not tasks:
        print(f"ERROR: No tasks found under {args.tasks_dir}", file=sys.stderr)
        return 2

    results: list[dict[str, Any]] = []
    all_ok = True
    base_stat_rows: list[dict[str, Any]] = []
    cand_stat_rows: list[dict[str, Any]] = []

    if args.mode in ("verify-only", "reference"):
        for task in tasks:
            source_dir = task["workspace"] if args.mode == "verify-only" else task["reference"]
            if source_dir is None:
                results.append({"id": task["id"], "skill": task["skill"], "arms": {args.mode: {"passed": None, "skipped": "no reference/"}}})
                continue
            with tempfile.TemporaryDirectory(prefix=f"ablation-{task['id']}-") as tmp:
                copy_dir = Path(tmp) / "ws"
                shutil.copytree(source_dir, copy_dir)
                out_file = Path(tmp) / "empty-output.txt"
                out_file.write_text("", encoding="utf-8")
                ver = run_verifier(task["verifier"], copy_dir, out_file, task["timeout_s"])
            expect_pass = args.mode == "reference"
            ok = ver["passed"] == expect_pass
            if not ok:
                all_ok = False
            results.append({"id": task["id"], "skill": task["skill"], "expect_pass": expect_pass, "arms": {args.mode: ver}})
    else:
        if not args.cmd_a0 or not args.cmd_a2:
            print("ERROR: --cmd-a0 and --cmd-a2 JSON argv lists are required for command mode", file=sys.stderr)
            return 2
        cmd_a0 = json.loads(args.cmd_a0)
        cmd_a2 = json.loads(args.cmd_a2)
        if not isinstance(cmd_a0, list) or not isinstance(cmd_a2, list):
            print("ERROR: --cmd-a0 and --cmd-a2 must be JSON arrays of strings", file=sys.stderr)
            return 2
        for task in tasks:
            prompt_text = task["prompt_file"].read_text(encoding="utf-8")
            skill_dir = next(ROOT.glob(f"skills/*/{task['skill']}"), None)
            if skill_dir is None:
                print(f"ERROR: Skill dir not found for {task['skill']}", file=sys.stderr)
                return 2
            a0_trials: list[bool] = []
            a2_trials: list[bool] = []
            arms_summary: dict[str, Any] = {}
            for arm_label, cmd, sdir, bucket in (("A0", cmd_a0, None, a0_trials), ("A2", cmd_a2, skill_dir, a2_trials)):
                arm_runs = []
                for _ in range(args.trials):
                    with tempfile.TemporaryDirectory(prefix=f"ablation-{task['id']}-{arm_label}-") as tmp:
                        ws = Path(tmp) / "ws"
                        shutil.copytree(task["workspace"], ws)
                        installed_sdir: Path | None = None
                        if sdir is not None:
                            dest = ws / ".agents" / "skills" / sdir.name
                            dest.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copytree(sdir, dest)
                            installed_sdir = dest
                        out_file, activated, exec_meta, exec_ms = _run_executor_trial(cmd, ws, prompt_text, installed_sdir, args.exec_timeout)
                        ver = run_verifier(task["verifier"], ws, out_file, task["timeout_s"])
                        ver["skill_activated"] = activated if sdir is not None else False
                        ver["duration_ms"] = exec_ms + ver["duration_ms"]
                        ver.update(exec_meta)
                        bucket.append(ver["passed"])
                        arm_runs.append(ver)
                arms_summary[arm_label] = {
                    "passed": sum(bucket) > len(bucket) / 2,
                    "trials": bucket,
                    "duration_ms": round(sum(r["duration_ms"] for r in arm_runs) / len(arm_runs)),
                    "skill_activated": any(r["skill_activated"] for r in arm_runs),
                }
            base_stat_rows.append({"id": task["id"], "trials": a0_trials})
            cand_stat_rows.append({"id": task["id"], "trials": a2_trials})
            results.append({"id": task["id"], "skill": task["skill"], "arms": arms_summary})

    payload: dict[str, Any] = {
        "schema_version": 1,
        "commit": git_head_sha(ROOT),
        "timestamp": utc_now_iso(),
        "runner": "run_ablation.py",
        "mode": args.mode,
        "trials": args.trials,
        "tasks_count": len(tasks),
        "tasks": results,
    }
    if base_stat_rows and cand_stat_rows:
        payload["stats"] = compare_runs(base_stat_rows, cand_stat_rows, k=max(1, args.trials))

    rendered = canonical_json_dumps(payload)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")

    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
