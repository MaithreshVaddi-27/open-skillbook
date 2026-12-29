#!/usr/bin/env python3
"""Anthropic-style trigger evaluation for Open Skillbook descriptions.

Measures activation precision/recall of skill *descriptions* (the routing
surface every host matches on) with repeated trials, a deterministic
60/40 train/test split, zero-token lexical overlap/confusion diagnostics,
coverage auditing across the full catalog, and per-trial timing capture.

Modes:
  --runner opencode   Ask OpenCode (headless) to pick a skill per query from
                      name+description only, --trials times (default 3).
                      Defaults to --mode isolated (1 query per call, no
                      cross-query leakage); use --mode batched for legacy runs.
  --runner lexical    Zero-token TF-IDF pre-screen + description confusion
                      matrix + per-skill coverage report (CI/PR safe).
  --runner manual     Score a predictions file instead (offline/CI):
                      {"trials": [[{"id": "pos-01", "predicted": "x"|null}, ...], ...]}
                      (a bare list of trial lists is also accepted)

Usage:
  python scripts/trigger_eval.py --runner lexical --check-coverage --json evals/results/lexical.json
  python scripts/trigger_eval.py --runner opencode --mode isolated --only-skills skill-a --trials 3
  python scripts/trigger_eval.py --runner manual --predictions preds.json

Exit: 0 = thresholds met (and coverage met if --check-coverage),
      1 = below threshold / coverage gap, 2 = usage/runner error.
Stdlib only; no network except the chosen runner CLI.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
CASES = REPO / "evals" / "trigger-cases.jsonl"
SKILLS_GLOB = "skills/*/*/SKILL.md"
CMD_META_RE = re.compile(r"[%&|<>^!\r\n]")
TOKEN_RE = re.compile(r"[a-z0-9]+")
STOPWORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "by", "do", "for", "from",
    "in", "into", "is", "it", "not", "of", "on", "or", "our", "that", "the",
    "this", "to", "use", "using", "when", "with", "without", "your",
})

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


def build_isolated_prompt(catalog: list[tuple[str, str]], case: dict) -> str:
    """Single-query isolated prompt eliminating cross-query context leakage."""
    return build_prompt(catalog, [case])


def _tokenize(text: str) -> list[str]:
    return [t for t in TOKEN_RE.findall(text.lower()) if len(t) > 1 and t not in STOPWORDS]


def _tfidf_vectors(docs: list[str]) -> tuple[list[dict[str, float]], dict[str, float]]:
    tokenized = [_tokenize(d) for d in docs]
    df: Counter[str] = Counter()
    for toks in tokenized:
        for tok in set(toks):
            df[tok] += 1
    n = max(1, len(tokenized))
    idf = {tok: math.log((n + 1.0) / (count + 1.0)) + 1.0 for tok, count in df.items()}
    vecs: list[dict[str, float]] = []
    for toks in tokenized:
        tf = Counter(toks)
        raw = {tok: (1.0 + math.log(cnt)) * idf[tok] for tok, cnt in tf.items()}
        norm = math.sqrt(sum(v * v for v in raw.values())) or 1.0
        vecs.append({tok: v / norm for tok, v in raw.items()})
    return vecs, idf


def _cosine(v1: dict[str, float], v2: dict[str, float]) -> float:
    if len(v1) > len(v2):
        v1, v2 = v2, v1
    return sum(val * v2.get(tok, 0.0) for tok, val in v1.items())


def description_confusion_matrix(catalog: list[tuple[str, str]], top_pairs: int = 10) -> list[dict]:
    """Return top-N closest skill-description pairs by TF-IDF cosine similarity."""
    docs = [f"{name.replace('-', ' ')} {desc.split('Do not use', 1)[0]}" for name, desc in catalog]
    vecs, _ = _tfidf_vectors(docs)
    pairs = []
    for i in range(len(catalog)):
        for j in range(i + 1, len(catalog)):
            sim = _cosine(vecs[i], vecs[j])
            pairs.append({
                "skill_a": catalog[i][0],
                "skill_b": catalog[j][0],
                "tfidf_cosine": round(sim, 4),
            })
    pairs.sort(key=lambda item: (-item["tfidf_cosine"], item["skill_a"], item["skill_b"]))
    return pairs[:top_pairs]


def lexical_predictions(
    catalog: list[tuple[str, str]],
    cases: list[dict],
    min_score: float = 0.14,
) -> dict[str, str | None]:
    """Zero-token TF-IDF routing pre-screen (positive part of description only)."""
    docs = [f"{name.replace('-', ' ')} {desc.split('Do not use', 1)[0]}" for name, desc in catalog]
    vecs, idf = _tfidf_vectors(docs)
    preds: dict[str, str | None] = {}
    for case in cases:
        tf = Counter(_tokenize(case.get("query", "")))
        q_raw = {tok: (1.0 + math.log(cnt)) * idf[tok] for tok, cnt in tf.items() if tok in idf}
        q_norm = math.sqrt(sum(v * v for v in q_raw.values())) or 1.0
        q_vec = {tok: v / q_norm for tok, v in q_raw.items()}
        best_skill: str | None = None
        best_score = min_score
        for (name, _desc), d_vec in zip(catalog, vecs):
            sim = _cosine(q_vec, d_vec)
            if sim > best_score:
                best_score = sim
                best_skill = name
        preds[case["id"]] = best_skill
    return preds


def coverage_report(catalog: list[tuple[str, str]], cases: list[dict]) -> dict:
    """Measure per-skill positive and negative trigger coverage across the catalog."""
    names = sorted(name for name, _ in catalog)
    pos = {name: 0 for name in names}
    neg = {name: 0 for name in names}
    for case in cases:
        sk = case.get("skill")
        if sk not in pos:
            continue
        if case.get("should_trigger"):
            pos[sk] += 1
        else:
            neg[sk] += 1
            alt = case.get("should_trigger_skill")
            if alt in pos:
                pos[alt] += 1
    missing_pos = [n for n in names if pos[n] == 0]
    missing_neg = [n for n in names if neg[n] == 0]
    return {
        "catalog_size": len(names),
        "covered_positive": len(names) - len(missing_pos),
        "covered_negative": len(names) - len(missing_neg),
        "missing_positive": missing_pos,
        "missing_negative": missing_neg,
        "full_coverage": not missing_pos and not missing_neg,
    }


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
    def bucket(split: str, *, exclude_multi: bool = False) -> dict:
        tp = fp = fn = correct = total = forbidden = 0
        per_case = []
        for case in cases:
            if split_of(case["id"]) != split:
                continue
            if exclude_multi and case.get("kind") == "multi_intent":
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

    train_b = bucket("train")
    test_b = bucket("test")
    test_single_b = bucket("test", exclude_multi=True)
    return {
        "train": train_b,
        "test": test_b,
        "test_single_intent": test_single_b,
        "consistency": {
            "train": sum(1 for c in train_b["per_case"] if c["consistent"]) / max(1, train_b["total"]),
            "test": sum(1 for c in test_b["per_case"] if c["consistent"]) / max(1, test_b["total"]),
        },
    }


def main() -> int:
    global _CASES_CACHE
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--runner", choices=["opencode", "lexical", "manual"], required=True)
    parser.add_argument("--mode", choices=["isolated", "batched"], default="isolated",
                        help="Live opencode mode: isolated (1 query/call, default) or batched (legacy).")
    parser.add_argument("--only-skills", help="Comma-separated skills to filter evaluated queries (live/lexical).")
    parser.add_argument("--predictions", type=Path, help="manual mode: predictions JSON file")
    parser.add_argument("--trials", type=int, default=3)
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--min-lexical-score", type=float, default=0.14)
    parser.add_argument("--precision-threshold", type=float, default=0.9)
    parser.add_argument("--recall-threshold", type=float, default=0.9)
    parser.add_argument("--check-coverage", action="store_true",
                        help="Exit 1 if any catalog skill lacks >=1 positive or >=1 negative trigger case.")
    parser.add_argument("--json", type=Path, help="write full report JSON to this path")
    args = parser.parse_args()

    catalog = load_catalog()
    all_cases = load_cases()
    cov = coverage_report(catalog, all_cases)
    cases = all_cases
    if args.only_skills:
        wanted = {s.strip() for s in args.only_skills.split(",") if s.strip()}
        cases = [c for c in all_cases if c.get("skill") in wanted or c.get("should_trigger_skill") in wanted]
        if not cases:
            print(f"ERROR: No trigger cases matched --only-skills={args.only_skills}", file=sys.stderr)
            return 2
    _CASES_CACHE = cases
    trials: list[dict[str, str | None]] = []
    trial_meta = []
    confusion = description_confusion_matrix(catalog, top_pairs=10) if catalog else []

    if args.runner == "manual":
        if not args.predictions or not args.predictions.is_file():
            print("ERROR: --predictions file required for manual runner", file=sys.stderr)
            return 2
        trials = normalize_manual(json.loads(args.predictions.read_text(encoding="utf-8")))
    elif args.runner == "lexical":
        if not catalog:
            print("ERROR: empty skill catalog", file=sys.stderr)
            return 2
        start = time.monotonic()
        trials = [lexical_predictions(catalog, cases, min_score=args.min_lexical_score)]
        trial_meta.append({"trial": 1, "duration_ms": round((time.monotonic() - start) * 1000), "tokens": {"total": 0}})
    else:
        if not catalog:
            print("ERROR: empty skill catalog", file=sys.stderr)
            return 2
        for t in range(1, args.trials + 1):
            start = time.monotonic()
            agg_tokens = {"input": 0, "output": 0, "reasoning": 0, "cache_read": 0, "total": 0}
            try:
                if args.mode == "batched":
                    _CASES_CACHE = cases
                    preds, tokens = run_opencode_trial(build_prompt(catalog, cases), args.timeout)
                    for k in agg_tokens:
                        agg_tokens[k] += int(tokens.get(k) or 0)
                else:
                    preds = {}
                    for case in cases:
                        _CASES_CACHE = [case]
                        one_pred, tokens = run_opencode_trial(build_isolated_prompt(catalog, case), args.timeout)
                        preds.update(one_pred)
                        for k in agg_tokens:
                            agg_tokens[k] += int(tokens.get(k) or 0)
            except (subprocess.TimeoutExpired, ValueError, OSError) as exc:
                print(f"ERROR: trial {t} failed: {exc}", file=sys.stderr)
                return 2
            trials.append(preds)
            trial_meta.append({"trial": t, "duration_ms": round((time.monotonic() - start) * 1000),
                               "tokens": agg_tokens})

    report = {
        "runner": args.runner,
        "mode": args.mode if args.runner == "opencode" else args.runner,
        "trials": len(trials),
        "trial_meta": trial_meta,
        "cases": len(cases),
        "catalog_size": len(catalog),
        "coverage": cov,
        "top_confusion_pairs": confusion,
        "results": score(cases, trials) if trials else None,
    }
    test = report["results"]["test"] if report["results"] else {}
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"runner={args.runner} mode={report['mode']} trials={len(trials)} cases={len(cases)} "
          f"coverage={cov['covered_positive']}/{cov['catalog_size']}pos {cov['covered_negative']}/{cov['catalog_size']}neg")
    if test:
        print(f"test: precision={test['precision']} recall={test['recall']} "
              f"accuracy={test['accuracy']} forbidden={test['forbidden_activations']} "
              f"(tp={test['tp']} fp={test['fp']} fn={test['fn']})")
        single = report["results"].get("test_single_intent") or {}
        if single and single.get("total") != test.get("total"):
            print(f"test_single_intent: precision={single['precision']} recall={single['recall']} "
                  f"accuracy={single['accuracy']} forbidden={single['forbidden_activations']} "
                  f"(n={single['total']}/{test['total']})")
    if args.runner == "lexical":
        ok = (not args.check_coverage) or cov["full_coverage"]
    else:
        ok = (
            test.get("precision") is not None
            and test["precision"] >= args.precision_threshold
            and test.get("recall") is not None
            and test["recall"] >= args.recall_threshold
            and ((not args.check_coverage) or cov["full_coverage"])
        )
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
