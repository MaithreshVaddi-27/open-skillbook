#!/usr/bin/env python3
"""Anthropic-style trigger evaluation for Open Skillbook descriptions.

Measures activation precision/recall of skill *descriptions* (the routing
surface every host matches on) with repeated batched trials, a deterministic
60/40 train/test split, and per-trial timing capture.

Modes:
  --runner opencode   Ask OpenCode (headless) to pick a skill per query from
                      name+description only, --trials times (default 3).
  --runner manual     Score a predictions file instead (offline/CI):
                      {"trials": [[{"id": "pos-01", "predicted": "x"|null}, ...], ...]}
                      (a bare list of trial lists is also accepted)

Usage:
  python scripts/trigger_eval.py --runner opencode --trials 3 --json evals/results/trigger-run.json
  python scripts/trigger_eval.py --runner manual --predictions preds.json

Exit: 0 = test-split precision and recall both >= thresholds,
      1 = below threshold, 2 = usage/runner error.
Stdlib only; no network except the chosen runner CLI.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
CASES = REPO / "evals" / "trigger-cases.jsonl"
SKILLS_GLOB = "skills/*/*/SKILL.md"
CMD_META_RE = re.compile(r"[%&|<>^!\r\n]")

if str(REPO / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO / "scripts"))
from validate_skills import parse_frontmatter  # noqa: E402


def load_catalog() -> list[tuple[str, str]]:
    catalog = []
    for path in sorted(REPO.glob(SKILLS_GLOB)):
        text = path.read_text(encoding="utf-8")
        try:
            fm, _ = parse_frontmatter(text)
        except Exception:  # noqa: BLE001
            continue
        name = fm.get("name")
        desc = fm.get("description")
        if isinstance(name, str) and isinstance(desc, str) and name.strip() and desc.strip():
            catalog.append((name.strip(), " ".join(desc.split())))
    return catalog


def load_cases() -> list[dict]:
    cases = []
    for line in CASES.read_text(encoding="utf-8").splitlines():
        if line.strip():
            cases.append(json.loads(line))
    return cases


def split_of(case_id: str) -> str:
    digest = int(hashlib.sha256(case_id.encode("utf-8")).hexdigest(), 16) % 100
    return "train" if digest < 60 else "test"


def build_prompt(catalog: list[tuple[str, str]], cases: list[dict]) -> str:
    lines = [
        "You are a skill router. For each query, pick the single best-matching skill from the catalog,",
        "or null if none clearly applies. Judge by description fit only.",
        "Reply with ONLY a JSON array: [{\"qid\": <n>, \"skill\": \"<name-or-null>\"}, ...] for every query.",
        "",
        "Catalog:",
    ]
    for name, desc in catalog:
        lines.append(f"- {name}: {desc}")
    lines += ["", "Queries:"]
    for i, case in enumerate(cases, start=1):
        lines.append(f"{i}. {case['query']}")
    return "\n".join(lines)


def extract_predictions(text: str, cases: list[dict]) -> dict[str, str | None]:
    """Extract the last JSON array of {qid, skill} decisions from runner output."""
    candidates = re.findall(r"\[.*?\]", text, re.S)
    best: dict[str, str | None] | None = None
    for cand in candidates:
        try:
            data = json.loads(cand)
        except json.JSONDecodeError:
            continue
        if not isinstance(data, list) or not data or not isinstance(data[0], dict):
            continue
        parsed: dict[str, str | None] = {}
        ok = True
        for item in data:
            qid = item.get("qid", item.get("id"))
            skill = item.get("skill", item.get("predicted"))
            if qid is None or "skill" not in item and "predicted" not in item:
                # qid keys are 1-based positions in this runner's prompt
                ok = False
                break
            try:
                idx = int(qid) - 1
            except (TypeError, ValueError):
                ok = False
                break
            if not (0 <= idx < len(cases)):
                ok = False
                break
            parsed[cases[idx]["id"]] = skill if isinstance(skill, str) and skill else None
        if ok and parsed:
            best = parsed
    if best is None:
        raise ValueError("no parseable prediction array found in runner output")
    return best


def _event_texts_and_tokens(raw: str) -> tuple[str, dict]:
    """Pull assistant text and token usage out of opencode --format json events."""
    texts: list[str] = []
    tokens = {"input": 0, "output": 0, "reasoning": 0, "cache_read": 0}
    for line in raw.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        stack = [event]
        while stack:
            node = stack.pop()
            if isinstance(node, dict):
                if isinstance(node.get("text"), str):
                    texts.append(node["text"])
                usage = node.get("tokens")
                if isinstance(usage, dict) and "input" in usage:
                    tokens["input"] += int(usage.get("input") or 0)
                    tokens["output"] += int(usage.get("output") or 0)
                    tokens["reasoning"] += int(usage.get("reasoning") or 0)
                    cache = usage.get("cache") or {}
                    tokens["cache_read"] += int(cache.get("read") or 0)
                stack.extend(node.values())
            elif isinstance(node, list):
                stack.extend(node)
    tokens["total"] = tokens["input"] + tokens["output"] + tokens["reasoning"]
    return "\n".join(texts), tokens


def run_opencode_trial(prompt: str, timeout: int) -> tuple[dict[str, str | None], dict]:
    exe = shutil.which("opencode")
    if not exe:
        raise FileNotFoundError("opencode CLI not found on PATH")
    argv = [exe, "run", "--format", "json", prompt]
    if os.name == "nt" and exe.lower().endswith((".cmd", ".bat")):
        if any(CMD_META_RE.search(arg) for arg in argv[1:]):
            raise ValueError("Refusing to pass cmd.exe metacharacters to Windows .cmd/.bat shim without shell=True")
    with tempfile.TemporaryDirectory(prefix="trigger-eval-") as tmp:
        proc = subprocess.run(
            argv,
            cwd=tmp,
            shell=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    raw = (proc.stdout or "") + (proc.stderr or "")
    text, tokens = _event_texts_and_tokens(raw)
    try:
        return extract_predictions(text, _CASES_CACHE), tokens
    except ValueError:
        return extract_predictions(raw, _CASES_CACHE), tokens


_CASES_CACHE: list[dict] = []


def normalize_manual(data) -> list[dict[str, str | None]]:
    trials_raw = data["trials"] if isinstance(data, dict) else data
    trials = []
    for trial in trials_raw:
        parsed = {}
        for item in trial:
            case_id = item.get("id", item.get("case_id"))
            predicted = item.get("predicted", item.get("skill"))
            if case_id is not None:
                parsed[case_id] = predicted if isinstance(predicted, str) and predicted else None
        trials.append(parsed)
    return trials


def score(cases: list[dict], trials: list[dict[str, str | None]]) -> dict:
    def bucket(split: str) -> dict:
        tp = fp = fn = correct = total = forbidden = 0
        per_case = []
        for case in cases:
            if split_of(case["id"]) != split:
                continue
            # Dataset semantics: positives expect case["skill"]; negatives
            # forbid case["skill"] and expect should_trigger_skill (or null).
            expected = case["skill"] if case.get("should_trigger") else case.get("should_trigger_skill")
            # only trials that actually predicted this case vote; a missing
            # prediction is silence, not a null vote
            votes = [t[case["id"]] for t in trials if case["id"] in t]
            # majority vote across trials (null counts as a vote); a tie for
            # first place resolves to null (no clear majority -> no activation)
            # so results never depend on set iteration order.
            if votes:
                counts: dict[str | None, int] = {}
                for v in votes:
                    counts[v] = counts.get(v, 0) + 1
                top = max(counts.values())
                winners = [v for v, c in counts.items() if c == top]
                predicted = winners[0] if len(winners) == 1 else None
            else:
                predicted = None
            total += 1
            is_correct = predicted == expected
            correct += int(is_correct)
            if expected is not None and predicted == expected:
                tp += 1
            if predicted is not None and predicted != expected:
                fp += 1
            if expected is not None and predicted != expected:
                fn += 1
            if predicted is not None and not case.get("should_trigger") and predicted == case.get("skill") and predicted != expected:
                forbidden += 1
            per_case.append({
                "id": case["id"], "expected": expected, "predicted": predicted,
                "consistent": len(set(votes)) == 1, "correct": is_correct,
            })
        return {
            "tp": tp, "fp": fp, "fn": fn, "correct": correct, "total": total,
            "forbidden_activations": forbidden,
            "precision": tp / (tp + fp) if (tp + fp) else None,
            "recall": tp / (tp + fn) if (tp + fn) else None,
            "accuracy": correct / total if total else None,
            "per_case": per_case,
        }

    return {"train": bucket("train"), "test": bucket("test"),
            "consistency": {
                split: (sum(1 for c in bucket(split)["per_case"] if c["consistent"]) /
                        max(1, bucket(split)["total"]))
                for split in ("train", "test")}}


def main() -> int:
    global _CASES_CACHE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runner", choices=["opencode", "manual"], required=True)
    parser.add_argument("--predictions", type=Path, help="manual mode: predictions JSON file")
    parser.add_argument("--trials", type=int, default=3)
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--precision-threshold", type=float, default=0.9)
    parser.add_argument("--recall-threshold", type=float, default=0.9)
    parser.add_argument("--json", type=Path, help="write full report JSON to this path")
    args = parser.parse_args()

    cases = load_cases()
    _CASES_CACHE = cases
    trials: list[dict[str, str | None]] = []
    trial_meta = []

    if args.runner == "manual":
        if not args.predictions or not args.predictions.is_file():
            print("ERROR: --predictions file required for manual runner", file=sys.stderr)
            return 2
        trials = normalize_manual(json.loads(args.predictions.read_text(encoding="utf-8")))
    else:
        catalog = load_catalog()
        if not catalog:
            print("ERROR: empty skill catalog", file=sys.stderr)
            return 2
        prompt = build_prompt(catalog, cases)
        for t in range(1, args.trials + 1):
            start = time.monotonic()
            try:
                preds, tokens = run_opencode_trial(prompt, args.timeout)
            except (subprocess.TimeoutExpired, ValueError, OSError) as exc:
                print(f"ERROR: trial {t} failed: {exc}", file=sys.stderr)
                return 2
            trials.append(preds)
            trial_meta.append({"trial": t, "duration_ms": round((time.monotonic() - start) * 1000),
                               "tokens": tokens})

    report = {
        "runner": args.runner,
        "trials": len(trials),
        "trial_meta": trial_meta,
        "cases": len(cases),
        "catalog_size": len(load_catalog()),
        "results": score(cases, trials) if trials else None,
    }
    test = report["results"]["test"] if report["results"] else {}
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"runner={args.runner} trials={len(trials)} cases={len(cases)}")
    if test:
        print(f"test: precision={test['precision']} recall={test['recall']} "
              f"accuracy={test['accuracy']} forbidden={test['forbidden_activations']} "
              f"(tp={test['tp']} fp={test['fp']} fn={test['fn']})")
    ok = (test.get("precision") is not None and test["precision"] >= args.precision_threshold
          and test.get("recall") is not None and test["recall"] >= args.recall_threshold)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
