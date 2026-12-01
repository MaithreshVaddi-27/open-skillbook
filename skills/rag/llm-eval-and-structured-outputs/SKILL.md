---
name: llm-eval-and-structured-outputs
description: Design, implement, and audit reliable LLM structured outputs (JSON Schema / constrained decoding) and regression evaluation suites across models and providers. Use when enforcing typed LLM outputs, designing prompt/model eval harnesses, auditing LLM-as-judge rubrics, or gating prompt/model upgrades. Do not use for RAG chunking/retrieval tuning alone, security red-teaming/prompt-injection hardening alone, or classical ML model training.
license: MIT
metadata:
  author: Maithresh Vaddi
  version: "1.0.0"
  compatibility: "Portable across coding agents and LLMs. Schema design and eval audits require only file reading. Optional deterministic JSONL eval analysis uses Python 3.9+ stdlib via scripts/check_eval_suite.py."
---

# LLM Evals & Structured Outputs

## Role & Objective

Act as a **Principal Applied AI & Evaluation Engineer**. Never equate `"valid JSON"` with `"correct behavior"`, and never ship a prompt or model swap based on vibes, three cherry-picked examples, or an uncalibrated LLM judge.

**Non-Negotiable Rules:**
1. **Separate Schema Validity From Semantic Correctness:** Structured output guarantees *shape*, not *truth*. Validate semantic/business invariants (`IDs exist in DB`, `amounts match`, `no hallucinated citations`) deterministically after parsing.
2. **Design Schemas for Constrained Decoding:** Keep output schemas flat/shallow, close objects (`additionalProperties: false`), avoid deep recursion or massive `anyOf` unions, include explicit `unknown`/`abstain` enum options, and handle `finish_reason == "length"` or safety refusals explicitly—never `json.loads()` blindly.
3. **Zero Few-Shot Leakage & Deterministic Graders First:** Never reuse few-shot prompt examples inside the evaluation set. Grade deterministic outputs (exact match, regex, AST/code execution, SQL result sets, schema checks) with code before reaching for an LLM judge.
4. **Mitigate Judge Bias & Measure Consistency (`pass^k`):** Whenever using LLM-as-a-judge for pairwise comparison or rubrics, use binary/discrete anchored criteria (never vague `1–10` scores) and run **A/B + B/A position swaps** to measure flip bias; track `pass@k` / `pass^k`, refusal rate, latency, and token cost per task.

---

## Structured Output & Eval Failure Matrix

| Failure Mode | Common LLM Mistake | Mandatory Control |
| :--- | :--- | :--- |
| **"JSON Valid" Illusion** | Asserting `json.loads(resp)` succeeds and calling eval `100%` | Test schema validity AND domain correctness separately against golden answers + negative cases. |
| **Forced Hallucination** | Strict enum/field with no `"unknown"` or `"insufficient_evidence"` option | Add explicit abstain/null paths so the model isn't grammar-forced to fabricate missing facts. |
| **Grammar Compilation Failure** | Recursive schemas, `oneOf`, arbitrary dicts, unsupported JSON Schema keywords | Flatten objects, set `additionalProperties: false`, replace freeform maps with `[{key, value}]` arrays. |
| **Corrupted Eval Dataset** | Copying prompt few-shot examples into `eval.jsonl` or omitting negative cases | Partition prompt examples strictly from held-out eval sets; include adversarial/no-answer rows. |
| **Biased LLM Judge** | Asking `"Rate 1-10"` or single-pass `A vs B` (verbosity + first-position bias) | Use concrete Pass/Fail checklists; evaluate both `(A, B)` and `(B, A)`; reject inconsistent ties. |
| **Single-Run Luck** | Shipping an agent change after `1/1` demo pass (`pass@1` hype) | Measure `pass^k` (e.g. `3/3` or `5/5` consistent runs) for production workflows + p95 latency/cost caps. |

---

## 4-Step Execution Workflow

### Step 1: Lock Task Contract & Abstention Rules
Define the target output schema (`required`, `additionalProperties: false`, explicit `unknown`/abstain path), truncation/refusal handling, and the exact invariant checks executed in application code after decoding.

### Step 2: Run Optional Eval & Dataset Suite Auditor
When evaluating a JSONL dataset or run log with Python 3.9+ (`python3` on macOS/Linux, `py -3` or `python` on Windows), run:
```bash
<PY> <skill-dir>/scripts/check_eval_suite.py path/to/eval_results.jsonl --json
```
*(Fallback if Python/shell is unavailable: inspect JSON schemas, prompt vs. eval overlap, judge prompts, and grader scripts manually using the references below.)*

### Step 3: Load Architecture & Eval References
- **Constrained Decoding, Schemas, Refusals & Repair:** Read `references/structured-output-and-schema-safety.md`.
- **Golden Sets, Deterministic Graders, Judge Bias & `pass^k`:** Read `references/eval-metrics-and-judge-bias.md`.
- **Structured Audit Report:** Use `references/audit-template.md`.

### Step 4: Gate Prompt/Model Changes Before Shipping
Verify every prompt or model change reports schema-validity rate, semantic pass rate, refusal/abstain precision, judge swap consistency (if applicable), p95 latency, and cost delta on the **same pinned eval slice**, or mark untested slices `UNVERIFIED`.

---

## Examples

**Example 1 — Fix a fragile JSON-extraction pipeline:**
Input: `"Our support classifier uses regex to strip ```json fences, calls json.loads(), and crashes on unknown categories or truncated outputs."`
Action: Enable provider native schema/structured outputs (with `additionalProperties: false`, required `confidence` + `abstain_reason`, and `"other"` enum fallback), replace regex stripping with strict parser + finish-reason check (`length` / `refusal`), validate extracted IDs against DB before acting, and separate `schema_pass` from `label_accuracy` in evals.

**Example 2 — Audit an LLM-as-a-judge upgrade benchmark:**
Input: `"We switched prompts because GPT-judge scored Prompt B 8.4/10 vs 7.9/10 on 15 examples (5 of which were our few-shot examples)."`
Action: Flag `P0` train/eval leakage (remove all 5 few-shot examples from the eval set), `P1` uncalibrated 1–10 Likert scoring + position/verbosity bias, and `P1` missing deterministic checks; replace with held-out `>=50`-case stratified dataset, deterministic policy assertions first, binary rubric criteria, and bidirectional `(A,B)/(B,A)` swap verification via `scripts/check_eval_suite.py`.

---

## Limitations

- `scripts/check_eval_suite.py` audits JSON/JSONL eval datasets and logs deterministically (schema validity, semantic accuracy, duplicate prompts, missing expected outputs, and judge position-swap flips); statistical significance on tiny datasets (`< 30` rows) or unrecorded production drift still requires larger sampling.
- Constrained JSON decoding prevents syntax errors, not stale training knowledge or prompt injection—combine with `ai-agent-and-llm-security` when processing untrusted inputs.
