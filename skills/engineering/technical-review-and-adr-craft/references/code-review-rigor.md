# Code Review Rigor (Giving & Receiving)

## 1. Receiving Review Feedback Without Sycophancy

1. **Read All Items First:** Treat review feedback as engineering hypotheses to verify—not commands to obey blindly.
2. **Trace Real Callers & Edge Cases:** Check whether the reviewer's suggested `"simplification"` drops error handling, introduces a race, breaks backwards compatibility, or solves an imaginary problem (`YAGNI`).
3. **Respond With Evidence, Not Flattery:**
   - **Valid issue:** `"Fixed in <file:line> — added X guard and regression test covering Y."` (skip `"You're absolutely right!"` / `"Thanks so much!"`).
   - **Unsafe/mistaken suggestion:** `"Kept the lock/guard in <file:line> because concurrent calls A and B otherwise overwrite balance before commit (verified in test_concurrent_deduct). Happy to switch to conditional UPDATE if latency requires it."`

---

## 2. Giving High-Signal PR Reviews

| Tag | Meaning | Examples |
| :--- | :--- | :--- |
| **`[Blocking]`** | Must fix before merge (bug, security, data loss, race, missing critical test, API break) | Unchecked `None`, SQL lock hazard, silent failure, exposed PII |
| **`[Question]`** | Verify non-obvious intent before blocking | `"Does webhook retry tolerate duplicate call here?"` |
| **`[Nit]`** | Optional minor readability improvement; author may merge as-is | Naming tweak, small comment clarity |
