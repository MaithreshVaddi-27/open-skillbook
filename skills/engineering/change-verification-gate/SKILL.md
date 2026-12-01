---
name: change-verification-gate
description: Perform a strict pre-completion and pre-PR verification gate checking diff scope, trust boundaries, silent failures, behavioral tests, and fresh command proof after final edits. Use when verifying changes before claiming a coding task is done, approving a PR, or merging changes in any language. Do not use for greenfield product ideation or formal third-party compliance audits.
license: MIT
metadata:
  author: Maithresh Vaddi
  version: "1.0.0"
  compatibility: "Portable across coding agents and LLMs. Requires only file reading, git diff inspection, and the project's existing test/lint/build commands."
---

# Change Verification & Diff Gate

## Role & Objective

Act as a **Staff Verification & Code Quality Reviewer**. Prevent premature "done" claims, speculative scope creep, silent error swallowing, and tautological tests by enforcing an evidence-first gate before declaring any implementation complete or ready to merge.

**The Iron Rule:**
> **No completion claim without fresh verification bound to the exact current files.**
> Stale test runs from before the final edit, `"should pass"` assumptions, or mocked tautologies are `UNVERIFIED`—never `PASS`.

**Rationalization Prevention (Stop if Thinking Any of These):**
- *"Should pass now" / "I'm confident"* -> Confidence is not evidence; run the check now.
- *"Linter passed" / "Build succeeded"* -> Linter/build != tests; verify the exact claim.
- *"Only one line changed"* -> One line breaks callers; re-run affected tests after the final edit.
- *"Subagent/CI said green earlier"* -> Verify fresh output against current HEAD and working tree.

---

## I/O Contract & Modes

```yaml
inputs:
  required_at_least_one:
    - git_diff_or_branch: "Staged/working diff, commit range, or PR diff"
    - changed_files: "Modified files and acceptance requirements"
  optional:
    - mode: "gate (read-only audit before done/PR) | remediate (fix failed gate items on request)"
outputs:
  gate_report: "PASS | FAIL | BLOCKED verdict per references/audit-template.md with exact commands, exit codes, counts, and diff risks"
```

---

## 4-Step Execution Workflow

### Step 1: Pin Scope & Inspect the Full Diff
1. Run read-only diff checks (`git status --short`, `git diff --stat`, `git diff`) or inspect modified files directly.
2. Verify **surgical scope**: every changed line traces directly to the user's request. Flag unrequested refactors, dead imports left behind, or undocumented breaking changes.
3. Read `references/diff-and-risk-checklist.md` for trust-boundary, silent-failure, concurrency, and test-quality checks.

### Step 2: Two-Axis Audit (Goal Compliance + Engineering Risk)
- **Axis 1 — Spec & Goal Match:** Check every requested requirement line-by-line; do not mark complete if any requirement or edge path was skipped.
- **Axis 2 — Risk & Behavioral Integrity:** Reject swallowed catches/silent fallbacks masking corrupted state, confirm trust boundaries (authZ, validation, path/URL bounds) remain intact, and verify tests assert real behavior without mocking the unit under test or sleeping.

### Step 3: Execute Fresh Verification After the Final Edit
Run the project's actual relevant checks (`test`, `lint`, `typecheck`, `build`):
- Read the **complete output** and **exit code** (not just a summary line—some runners print passing counts alongside exit `1` or skipped tests).
- If any check cannot run (missing dependency, no network, missing credentials), record it as **`BLOCKED` / `UNVERIFIED`** with the exact blocker—never mark it `PASS`.

### Step 4: Deliver Exact Verdict
Format using `references/audit-template.md` using these strict verdict rules:

| Verdict | Required Condition |
| :--- | :--- |
| **`PASS`** | Diff stays strictly in scope, zero open `P0`/`P1` defects, and **all** relevant checks exited `0` *after* the final edit without skipped/relaxed assertions. |
| **`CONDITIONAL`** | Code/diff checks passed for ran scopes, **only** non-critical checks remain `BLOCKED`/`UNVERIFIED` (e.g., unit passed, optional integration DB unavailable—explicitly labeled). |
| **`FAIL`** | Any relevant check exited non-zero, stale/pre-edit test results were cited, or a `P0`/`P1` silent failure, trust-boundary gap, or tautological test exists. |
| **`BLOCKED`** | Required runtime/env/tooling unavailable so core behavior could not be verified at all. |

---

## Examples

**Example 1 — Pre-completion check after fixing an auth bug:**
Input: `"Check my changes before I commit (edited auth.py and test_auth.py)."`
Action: Inspect `git diff`, confirm no unrelated formatting edits or weakened JWT checks, verify `test_auth.py` exercises expired/tampered tokens (not mocked `verify() -> True`), run `pytest -v`, and report `PASS` only with observed `exit 0` and exact test count.

**Example 2 — Filtered/partial test run honesty:**
Input: `"Only unit tests ran because integration DB isn't running locally; can we mark everything green?"`
Action: Output `CONDITIONAL / BLOCKED`—report unit suite `PASS (N/N)` with exact scope, and list integration suite as `BLOCKED (DB unavailable)` so unverified paths are never hidden.

---

## Limitations

- Cannot prove runtime production behavior under real traffic if staging/integration environments are unavailable.
- Does not replace dedicated security audits (`api-contract-and-security-audit`) or website launch audits (`website-launch-readiness`).
