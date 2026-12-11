# Evidence Trace & Boundary Instrumentation

Load when a failure is reproduced but the first broken invariant is unknown, or when
two plausible causes remain. Goal: replace guessing with a trace that names the exact
boundary where expected state first diverges.

## Boundary instrumentation checklist

Instrument only the boundaries the failing path crosses, in order:

1. **Input boundary** — log the exact request/event/config reaching the failing handler
   (redact secrets/PII first). Compare against the last known-good input.
2. **State boundary** — before/after snapshots of the mutated entity (row, cache key,
   queue message) around each write. Note timestamps and actor/tenant IDs.
3. **Dependency boundary** — outbound call URL/operation, status, latency, retry count.
   A dependency that returns success with wrong-shaped data is a defect candidate.
4. **Time boundary** — timelines from at least two sources (app log, DB clock, queue
   broker). Clock skew invalidates ordering conclusions; record the offsets.

Stop instrumenting once the first divergent boundary is found; deeper logs rarely
change the fix and add noise (and secret-leak surface).

## Evidence trace (fill before proposing a fix)

| Step | Observed value | Expected value | Source (file:line / log / query) |
| :--- | :--- | :--- | :--- |
| Input reaches handler | | | |
| State read | | | |
| State written | | | |
| Dependency response | | | |
| User-visible result | | | |

Rules:

- The **first row that diverges** is the defect site; rows after it are symptoms.
  Fixing a symptom row without naming the divergent row is a guess — say so.
- Every cell needs a source. “Probably” is not evidence; mark the cell `UNVERIFIED`.
- If two boundaries diverge simultaneously (e.g. bad input *and* bad state), trace
  both; the earlier one in wall-clock order usually owns the fix.

## Bisect & isolation protocol

- `git bisect` only with a repeatable binary pass/fail; record the exact command and
  the good/bad refs. A flaky oracle makes bisect results fiction — stabilize or
  widen to N runs per step and record the failure rate.
- Isolate by subtraction: disable one layer at a time (cache, queue, feature flag,
  dependency mock) and re-run. The layer whose removal removes the failure owns it.
- For "works alone, fails together": suspect shared state first — ports, temp dirs,
  DB schemas, env vars, module-level caches. Diff the environments before the code.
