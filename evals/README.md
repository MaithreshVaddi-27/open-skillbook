# Skill Benchmark & Ablation Evals

This directory holds a reproducible 30-case benchmark suite (`cases.jsonl`) — one high-signal failure scenario for every skill in `open-skillbook` — plus an offline validation and paired-scoring utility (`score_ablation.py`).

## What Runs in CI (Zero API Keys)

```bash
python3 evals/score_ablation.py
```

Verifies every skill under `skills/` has a matching golden case, valid category alignment, unique prompt/ID, and concrete `must_satisfy` criteria.

## Running Live Model Ablations (Baseline vs. With-Skill)

To benchmark how much `open-skillbook` improves a specific model or agent CLI (`claude`, `codex`, `opencode`, `gemini`), run each prompt in `cases.jsonl` twice against clean identical workspaces:

1. **Baseline run:** No skills installed. Record `{"id": "<case_id>", "passed": true|false}` after running deterministic `must_satisfy` / repo linter checks into `baseline.jsonl`.
2. **With-skill run:** Install `open-skillbook` (`npx skills add . -y` or attach the matched `SKILL.md` + `references/`). Record `with_skill.jsonl`.
3. **Compare paired delta:**

```bash
python3 evals/score_ablation.py --baseline baseline.jsonl --with-skill with_skill.jsonl --json
```

> [!NOTE]
> Live ablation scores are not pre-filled or fabricated in CI because results depend on the chosen model version, temperature, and host harness. Always report the model ID, sample count, and exact regressed case IDs alongside delta pass rates.
