# Skill Evaluation

[`cases.jsonl`](cases.jsonl) contains **85** prompts and review rubrics covering all **68** skills (merged hosts carry their retired skills' cases). [`trigger-cases.jsonl`](trigger-cases.jsonl) holds **177** positive, near-miss, multi-intent, ambiguous, and adversarial queries covering **68/68 skills positively and negatively**, scored by [`scripts/trigger_eval.py`](../scripts/trigger_eval.py) (`--runner lexical` zero-token pre-screen + coverage/confusion matrix, `--runner opencode --mode isolated` live single-query runner, `--runner manual` offline scoring).

Under `evals/runners/` and `evals/tasks/`:
- [`runners/analyze_eval_runs.py`](runners/analyze_eval_runs.py) — pure-stdlib paired exact McNemar, Wilson 95% CI, task-level cluster bootstrap, `pass@k` vs `pass^k`, judge Cohen's κ / QWK / Krippendorff's α / swap & verbosity bias, and n-gram train/eval leakage checks.
- [`runners/run_ablation.py`](runners/run_ablation.py) — reproducible verifier-backed harness (`--mode verify-only`, `--mode reference`, `--mode command`) with commit pinning and real activation trace checks.
- [`runners/render_review.py`](runners/render_review.py) — HTML-escaped offline single-file evaluation viewer.
- `tasks/<skill>/<task-id>/` — **21** hard multi-file fixture repos with deterministic `verifier.py` scripts covering all 18 innovation skills plus 3 core skills (`api-openapi-ref-rename`, `crypto-multi-defect`, `numerics-logsumexp-drift`, `isolation-oncall-write-skew`, `eval-stats-small-n-hype`, `diff-ssrf-lockfile`, `pcap-custom-crc-frame`, `diff-fuzz-varint-boundary`, `proto-oauth-mixup-xsw`, `lockfree-three-lock-relaxed`, `ml-nan-zero-grad`, `solver-ftcs-cfl-dims`, `agent-graph-retry-race`, `sql-plan-misestimate-spill`, `iam-passrole-chain`, `unicode-bidi-dup-json`, `build-march-native-date`, `otel-skew-waterfall`, `abi-lp64-field-shift`, `temporal-jan31-dst-gap`, `fin-loan-penny-xirr`).

## Catalog & offline verifier checks in CI

```bash
python3 evals/score_ablation.py
python3 scripts/trigger_eval.py --runner lexical --check-coverage
python3 evals/runners/run_ablation.py --mode verify-only   # expects exit 0 (every broken workspace fails its verifier)
python3 evals/runners/run_ablation.py --mode reference     # expects exit 0 (every golden solution passes)
```

These checks validate coverage, schema integrity, description confusion pairs, and deterministic verifiers without invoking models or burning tokens.

## Live comparison

1. **Check discovery and activation separately.** Confirm the host sees the intended skill version in a clean project. Run both a prompt that should trigger the skill and a near miss that should not. Look for a host trace or an observed skill-file read. If neither is available, mark activation unverified. Explicit attachment tests execution, not natural activation.
2. **Compare behavior on matched synthetic fixtures.** Run no-skill, previous-skill, and revised-skill arms with the same host, model, settings, permissions, prompts, and starting workspace. Reset between runs and exclude unrelated skills. Grade every arm against the same rubric and retain diffs, outputs, and any blocked or skipped evidence.
3. **Score paired results.** Write one JSONL object per evaluated case, for example `{"id":"eng-03","passed":true}`. Use a JSON boolean, not a string or number. IDs must be known and unique within each file, and both files must contain the same IDs. A matching nonempty subset is valid.

```bash
python3 evals/score_ablation.py --baseline baseline.jsonl --with-skill revised.jsonl --json
python3 evals/score_ablation.py --baseline previous.jsonl --with-skill revised.jsonl --json
```

Report host and model versions, settings, skill and fixture revisions, evaluated and catalog counts, and regression IDs alongside the pass-rate delta. A successful scorer exit means the input was valid, not that behavior improved.
