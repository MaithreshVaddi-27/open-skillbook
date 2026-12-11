# Failure Playbooks & Isolation Strategies

In diagnose-only mode, start with existing logs and read-only inspection. Run checks only when their side effects are understood and allowed. Creating files, instrumenting, bisecting, or changing checkouts requires authorization; otherwise propose the check without claiming execution.

## 1. Regression After Recent Changes
- Run `git log --oneline -n 15` and `git diff` against the last known green commit.
- Narrow with `git bisect` (or manual midpoint checkout) when the failing commit is unclear.
- Look for subtly changed function contracts, renamed env vars, or partial edits that skipped one caller.

## 2. Async, Concurrency & Flaky Test Failures
- **Never** "fix" a flaky test with `sleep()` or retries—find what shares state:
  - Shared module globals, mutable default arguments (`def f(x=[])`), unisolated temp dirs/ports, or cached singletons across tests.
  - Unawaited promises/tasks, missing locks around read-modify-write, or wall-clock time-of-day/timezone assumptions (`UTC` vs local).
- Reproduce deterministically by running the suspected test pair in sequence or stressing with repeated iterations.

## 3. Environment, Build & Path Failures
- Compare runtime versions (`node -v`, `python --version`, lockfile hash), OS path separators (`/` vs `\`), case-sensitive filesystems (macOS APFS vs Linux ext4!), and missing env vars.
- Check silent encoding defaults (Windows `cp1252` vs UTF-8).

## 4. Data, Serialization & Silent-Failure Masking
- Search for `except ...: pass`, empty `catch`, or `|| fallback` near the failure—an earlier swallowed error often surfaces 3 layers later as a `None`/`undefined` crash.
- Verify null/empty/boundary inputs (`0`, `""`, `[]`, `NaN`, non-ASCII) at the parser/DB boundary.

## 5. Escalation Rule (3-Strike Stop)
If 2–3 consecutive hypotheses fail to explain the failure, **stop patching**. Re-read the architecture, verify assumptions about what code is actually executing (stale build cache, wrong virtualenv, shadowed module), and check logs at the boundary.

## 6. Symptom vs. Root-Cause Anti-Patterns

| Failure Symptom | Wrong Band-Aid (Reject) | Root-Cause Fix |
| :--- | :--- | :--- |
| **`KeyError` / `TypeError: null`** | Add `.get("k", 0)` or `?.` at the crash line | Trace upstream to why the contract violated the invariant and validate/fix at the producer boundary. |
| **Flaky async / CI test** | Add `sleep(500)` or test-level retry wrapper | Isolate shared globals, unawaited tasks, fixed-port collisions, or wall-clock dependencies; prove determinism over N runs. |
| **DB timeout / connection spike** | Bump pool max to 500 | Inspect slow queries (`EXPLAIN (ANALYZE, BUFFERS)`), missing transactions/unclosed clients, and N+1 loops inside request handlers. |
