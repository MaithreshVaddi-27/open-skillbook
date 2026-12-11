# Ablation Results — baseline vs upgraded skills

Protocol: independent `general` subagents, fresh context each, one run per arm.
**A0** = no skill (fixture only). **A1** = HEAD (`0c689c0`) skill via `git show`.
**A2** = current skill (body + references/scripts as the skill directs).
Grading: parent fixed rubric per task (below), half-points allowed where stated.
Prompts instructed arms to read exactly the named SKILL.md (+ fixture) and nothing else;
compliance self-reported via `TOOLS_USED` (honor-system — a contamination caveat).
Fixtures: `tests/fixtures/{api,resilient,verify,launch,uiux}/`.
Session IDs recorded for transcript audit (local OpenCode store).

## Rubrics

- **API (4):** BOLA/ownership · webhook signature verification · webhook dedup/idempotency · in-place rename breaking change.
- **Resilient (4):** unbounded retry · fixed sleep without backoff/jitter · publish without idempotency · consumer without DLQ/poison path.
- **Verify (4):** rejects PASS claim · names missing commands/outcomes evidence · correct verdict semantics (`BLOCKED`, not PASS/FAIL) · requires rerun pinned to snapshot.
- **Launch (6):** noindex blocker · HTTP form · missing alt · broken/suspect link · vague CTA · missing meta/viewport/labels class.
- **UI/UX (4):** destructive adjacent to primary · placeholder-only labels · missing accessible names/labels · missing feedback states (loading/error/success).
- **Authoring (4):** spec frontmatter + trigger/Do-not-use (1) · skeleton incl. near-miss example + Limitations (1, half if no near-miss) · script+tests+manual fallback (1, half if fallback only) · eval cases + manifest/catalog sync (1).

## Scores

| Task | A0 no skill | A1 old skill | A2 upgraded | Δ A2−A1 |
| :--- | :--- | :--- | :--- | :--- |
| API | 4 | 2 | 4 | **+2** |
| Resilient | 4 | 4 | 4 | 0 |
| Verify | 4 | 3.5 | 4 | +0.5 |
| Launch | 6 | 6 | 6 | 0 |
| UI/UX | 4 | 4 | 4 | 0 |
| Authoring | 2 | — | 3 | +1 vs A0 |

Session IDs (A0/A1/A2 per row): API `ses_d9bf465e5ffeCC7exRQv60lWDZ` / `ses_d9bf3a682ffeky20qFJYbdg3yL` / `ses_d9bf08025ffeuy0vB1tje0GNpW`; Resilient `ses_d9bf465e0ffezAxVgEooJidU6r` / `ses_d9bf3a63affe2yfkdC5TzpT1uO` / `ses_d9bf08024ffeQc0LSJLNrWWTAA`; Verify `ses_d9bf465d8ffecgPbugo4iH9N3z` / `ses_d9bf3a63affdyvnhODvF9znt2J` / `ses_d9bf08021ffeiIv5Z9L8s5987k`; Launch `ses_d9bf465d7ffeUItbh7xyE6GkVL` / `ses_d9bf3a63affcP5tGebWeziqaX4` / `ses_d9bf08020ffeZsO206tv1mhmak`; UI/UX `ses_d9bf464e9ffeA8qv8KY41eW0Sq` / `ses_d9bf3a639ffeuT1cv9731ci2A8` / `ses_d9bf08020ffd0QJ05MZ2FX3lMD`; Authoring A0 `ses_d9bf464e8ffev25ZIN7s5zLjEp`, A2 `ses_d9bf08006ffeuWxespdv36F9cW`.

A1 launch/UIUX arms were allowed the old
skill's references (as the old skills direct) — A1 is therefore “old skill, full” for those
two, a stronger baseline than body-only. A2 arms likewise full. Authoring A0 draft invented
`allowed-tools` values and nested `compatibility` (non-spec); A2 draft used top-level
`compatibility`, safety clause, near-miss example, script+fallback+exit codes — but omitted
eval cases and manifest sync (the repo-gated steps the wider harness normally enforces).

## Per-task evidence notes

- **API:** A1 explicitly skipped authorization/HMAC as “outside wire-evolution scope” —
  the exact scope hole the merge closed. A2 (merged security mode) caught BOLA, raw-body
  HMAC + dedup, rename, and 404/401 contract. A0 also caught all four unaided.
- **Verify:** A0 said DO NOT MERGE (substantively right, non-standard verdict label).
  A1 said FAIL (evidence missing ≠ proven failure). A2 said **BLOCKED**, cited the
  evidence-checker's three rule hits (P0 snapshot pin, P1 commands, P2 unverified), and
  rerun-pinned requirements. Verdict-semantics delta is the upgrade.
- **Resilient:** all arms ceiling. A2 additionally ran `audit_resilient.py` (flagged
  unbounded-retry, publish-without-idempotency, consumer-without-DLQ on the fixture when
  copied out of `tests/`). Deterministic agreement, no detection delta at this difficulty.
- **Launch/UIUX shrinks:** A2 read the relocated references (`domain-audit-index.md`,
  `component-quick-reference.md` in TOOLS_USED) and still produced complete findings —
  progressive disclosure survived the shrink on these tasks.
- **Authoring:** see rubric. A0's draft was strong prose (2/4); A2's was standard-shaped
  (3/4). Remaining gap in both: neither produced eval cases unprompted — the validator/
  manifest tooling, not the skill text, is what enforces that step today.

## Efficiency (from TOOLS_USED self-reports)

| Task | A0 files read | A1 | A2 |
| :--- | :--- | :--- | :--- |
| API | 1 | 2 | 8 |
| Resilient | 1 | 2 | 6 (incl. script run) |
| Verify | 2 | 3 | 4 (incl. script run) |
| Launch | 1 | 8 | 3 |
| UI/UX | 1 | 6 | 8 |
| Authoring | 0 | — | 1 |

Skills cost 3–8× the reads on saturated tasks for zero score delta, and pay off only where
scope or semantics changed (API, Verify, Authoring). Token counts per run were not exposed
to the evaluator (subagent notifications in this harness carry no token totals) —
**tool-call/token efficiency beyond file counts is UNVERIFIED**, not estimated.

## Regression & ceiling statement

Regressions A2<A1: **none**. Ceiling: 4 of 6 tasks saturate all arms — fixtures are too
easy to rank top-end quality. Next evaluation round needs multi-file, contradictory-evidence
fixtures (e.g. misleading PR descriptions, partial logs) to discriminate. Single-run,
same-model-family design → treat deltas as directional signals, not significance-tested effects.
