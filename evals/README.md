# Skill Evaluation

[`cases.jsonl`](cases.jsonl) contains 65 prompts and review rubrics covering all 50 skills (merged hosts carry their retired skills' cases). [`trigger-cases.jsonl`](trigger-cases.jsonl) holds 36 positive, near-miss, ambiguous, and adversarial queries scored by [`scripts/trigger_eval.py`](../scripts/trigger_eval.py) (model-driven via OpenCode locally; manual-prediction mode for offline scoring). `cases.jsonl` itself runs no agents; trigger results land in [`results/trigger-opencode.json`](results/trigger-opencode.json) when the runner is executed.

## Catalog check in CI

```bash
python3 evals/score_ablation.py
```

This checks skill coverage, category alignment, unique IDs and prompts, and rubric structure. It does not build fixtures, invoke models, or grade responses.

## Live comparison

1. **Check discovery and activation separately.** Confirm the host sees the intended skill version in a clean project. Run both a prompt that should trigger the skill and a near miss that should not. Look for a host trace or an observed skill-file read. If neither is available, mark activation unverified. Explicit attachment tests execution, not natural activation.
2. **Compare behavior on matched synthetic fixtures.** Run no-skill, previous-skill, and revised-skill arms with the same host, model, settings, permissions, prompts, and starting workspace. Reset between runs and exclude unrelated skills. Grade every arm against the same rubric and retain diffs, outputs, and any blocked or skipped evidence.
3. **Score paired results.** Write one JSONL object per evaluated case, for example `{"id":"eng-03","passed":true}`. Use a JSON boolean, not a string or number. IDs must be known and unique within each file, and both files must contain the same IDs. A matching nonempty subset is valid.

```bash
python3 evals/score_ablation.py --baseline baseline.jsonl --with-skill revised.jsonl --json
python3 evals/score_ablation.py --baseline previous.jsonl --with-skill revised.jsonl --json
```

Report host and model versions, settings, skill and fixture revisions, evaluated and catalog counts, and regression IDs alongside the pass-rate delta. A successful scorer exit means the input was valid, not that behavior improved.
