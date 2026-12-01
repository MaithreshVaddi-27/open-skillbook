# Worker Isolation, Auth Fixtures & CI Determinism

## 1. Parallel-Safe Data & Auth Isolation

Flaky E2E suites almost always fail because Worker 1 and Worker 2 collide on the same rows, users, or browser storage:
- **Per-Worker / Per-Test Tenant Seeding:** Mint a unique user/workspace via an internal test-only seed helper or API before the spec (`test.extend` fixture) and tear down or scope assertions by unique ID/timestamp—never assume an empty global table.
- **Avoid Repeated UI Login Tax:** Authenticate via API or Playwright `storageState` / `cy.session` per worker role (`owner`, `member`, `viewer`), keeping **one dedicated test** covering the actual UI login form (validation, cookies, redirect).
- **Never Share Mutated Global Fixtures:** Read-only reference fixtures may be shared; any record edited, archived, or deleted MUST be owned by that specific test.

---

## 2. Contract Honesty & CI Failure Artifacts

| Rule | Detail |
| :--- | :--- |
| **No Internal API Stubbing in E2E** | Mocking your own `/api/*` endpoints turns E2E into a brittle UI snapshot test. Stub only external third-party boundaries (Stripe webhook triggers via test helper, LLM provider via deterministic local mock server when testing UI streaming) while keeping your backend validation + DB real. |
| **Block Committed Focus/Skips** | Fail CI on `.only(...)` (`test.only`, `it.only`, `describe.only`) and require a tracking issue/reason for `.skip`. |
| **Capture Rich Forensics on Retry/Failure** | Configure `trace: 'retain-on-failure'` (or `'on-first-retry'`), `screenshot: 'only-on-failure'`, and browser console/pageerror listeners failing the test on uncaught JS `pageerror` or unexpected `5xx` API responses. |
| **Prove Stability With Repeat Runs** | Before trusting a fix for a flaky spec, run it `>= 5` times under full parallel worker concurrency (`--repeat-each=5 --workers=4`). |
