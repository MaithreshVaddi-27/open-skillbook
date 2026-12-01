# Flake Elimination & Deterministic Test Isolation

## 1. Root Causes of Flaky Suites & Exact Fixes

| Flake Source | How It Fails in CI | Deterministic Fix |
| :--- | :--- | :--- |
| **Arbitrary `sleep()` Waits** | Passes on fast laptop; races under loaded CI VM | Poll condition/barrier (`asyncio.Event`, `waitFor`, callback future) with clear timeout. |
| **Wall-Clock `now()` & Timezones** | Fails near UTC midnight, month-end, or DST switchover | Inject deterministic clock/frozen timestamp spanning standard, midnight, and DST dates. |
| **Fixed Network Ports (`:8080`)** | Fails when tests run in parallel or port is busy | Bind ephemeral port `0` (`127.0.0.1:0`) and read assigned `.port`. |
| **Shared Mutable Globals / Singletons** | Test B passes alone, fails after Test A mutates cache/dict | Create fresh instance / `tempfile.TemporaryDirectory` / rolled-back DB transaction per test. |
| **Dict/Set Ordering Assumptions** | Fails across Python `PYTHONHASHSEED` or concurrent async timing | Sort unordered collections or assert set membership rather than accidental order. |
| **Silent Live Internet Calls** | Breaks offline, rate-limits, or mutates real third-party sandboxes | Stub HTTP transport with recorded deterministic responses; verify request args offline. |
