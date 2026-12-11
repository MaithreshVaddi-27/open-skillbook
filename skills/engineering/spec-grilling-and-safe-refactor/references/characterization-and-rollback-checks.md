# Characterization & Rollback Checks

Load before restructuring working code whose behavior is only partly specified.
Characterization tests pin current behavior (including quirks) so a refactor can
prove parity; rollback checks prove the change can be undone safely.

## Characterization protocol

1. **Pick observable seams** — public APIs, CLI output, DB rows, events emitted.
   Never characterize private internals; they are what you intend to change.
2. **Capture before changing** — for each seam, record input → output/status/side
   effects on the current code. Include edge inputs already present in prod data.
3. **Quirks are pinned, not blessed** — a characterization test that encodes a bug
   gets a comment naming it a known quirk. Fixing the quirk is a behavior change,
   not a refactor, and needs its own decision.
4. **Parity run** — after restructuring, the same characterization suite must pass
   unmodified. Any edit to a characterization test during the refactor is a red
   flag: justify it in the PR or revert.

## Rollback verification checklist

Before cutover, answer each item with evidence, not intention:

- [ ] **Data:** can old code read data written by new code (expand-contract held)?
      Name the compat window and the cleanup deploy that ends it.
- [ ] **Config/flags:** does reverting need a flag flip, env change, or redeploy?
      Who/what performs it, and how long does it take?
- [ ] **External effects:** emails sent, webhooks fired, payments captured during
      the window cannot be unsent — are they idempotent or compensable?
- [ ] **Contract:** do consumers still accept the old shape after rollback?
      (Readers-first ordering from the strangler playbook.)
- [ ] **Detection:** what signal (metric, error budget, synthetic check) tells you
      rollback is needed, and what threshold triggers it?

If any item is `UNVERIFIED`, the cutover is not rollback-safe yet — either verify
it or narrow the blast radius (shadow read, dual-write with reconciliation, canary)
until the unverified item no longer gates the release.
