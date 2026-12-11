# Diff Scope, Trust Boundary & Test Integrity Checklist

## 1. Surgical Scope & Simplicity
- [ ] Every modified file and hunk maps directly to the requested task.
- [ ] Zero unrequested edits to unrelated comments, formatting, or working functions.
- [ ] No speculative abstractions, unused config flags, or duplicated copy-paste blocks introduced by the diff.
- [ ] Any imports, helpers, or files orphaned by this change were cleaned up.

## 2. Trust Boundaries & Silent Failures
- [ ] Input validation, authZ/authN checks, path traversal guards, and size/timeout bounds remain intact or strengthened.
- [ ] Errors are never silently swallowed (`except: pass`, empty `catch`, unchecked error returns).
- [ ] Fallback values never mask corrupted state, missing auth, or failed persistence.
- [ ] External/untrusted inputs (HTML, webhooks, filenames, URLs) are treated as untrusted data.

## 3. Caller Drift, Schema & Concurrency Hazards
- [ ] Every caller of a changed function signature, return type, or schema field was searched and updated consistently.
- [ ] Database/state mutations avoid check-then-act races (`TOCTOU`), wrap multi-step writes atomically, and bound list queries (`LIMIT` / pagination).
- [ ] Schema migrations are lock-safe (no `NOT NULL` without default on existing tables, `CREATE INDEX CONCURRENTLY` outside transactions where supported, schema separated from heavy data backfills).

## 4. Test Quality & Anti-Tautology
- [ ] New or changed behavior has runnable verification (unit, integration, or assert-based check).
- [ ] Tests cover at least one **failure/boundary path**, not only the happy path.
- [ ] Mocks replace external I/O boundaries only—never the core logic under test.
- [ ] Assertions verify real outputs/side effects (no relaxed `assert True`, skipped assertions, or timing sleeps).
- [ ] When fixing a bug, the test fails without the fix and passes with it.

## 5. Fresh Verification Honesty
- [ ] Each check covers the reviewed snapshot, including relevant code, tests, and config.
- [ ] Checks ran after the final affecting edit or CI identifies the matching tested snapshot.
- [ ] Actual exit and reported counts/skips were inspected; missing required evidence blocks approval.
- [ ] Filtered, mocked, or skipped suites are explicitly labeled as partial scope.
