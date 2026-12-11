# Safe Legacy Refactoring & Strangler Fig Protocol

## 1. Pre-Refactor Safety Net Checklist

1. **Trace Every Caller & Side Effect First:** Search symbol definitions, re-exports, dynamic route tables, background jobs, CLI entrypoints, and SQL triggers. List every caller before touching signatures.
2. **Write Characterization ("Golden Master") Tests on Unmodified Code:** Capture *actual* current behavior—weird rounding quirks, null handling, status codes—and watch them pass green on the **untouched** code first.
3. **Distinguish Bug Fix From Structural Refactor:** Never mix behavior changes and broad file/module moves in the same step unless a failing test proves an agreed bug fix—otherwise reviewers and regression tests cannot tell what changed behavior.

---

## 2. Strangler Fig & Zero-Drift Migration Steps

Replacing an old service or monolith endpoint with a simple `if env_flag:` toggle causes **silent state split** if writes happen in only one system or legacy edge cases diverge. Follow the 5-stage safe cutover:

| Stage | Action | Exit Gate |
| :--- | :--- | :--- |
| **1. Wrap at a Stable Seam** | Place an interface/facade at the natural I/O or domain boundary; preserve external signature | Zero behavioral diff; existing suite passes 100%. |
| **2. Build New Path + Unit Tests** | Implement target module cleanly without adding unused speculative abstractions | New unit/contract suite green. |
| **3. Shadow Read / Parity Diff** | For reads, compute both legacy & new outputs in background and log structural diffs (`!=` alerts) without serving new output yet | Zero unexplained mismatches across representative traffic. |
| **4. Reconciled Write Cutover** | Specify the authoritative writer and how to reconcile writes already accepted if rollback occurs. Dual-write only when required and when partial failures can be reconciled. | Parity, rollback, and operational checks pass before authorized cutover. |
| **5. Compatibility Cleanup** | Keep the legacy path until removal is authorized and usage or deprecation evidence supports it. | Removal checks pass, or the path is retained and the missing evidence is recorded. |
