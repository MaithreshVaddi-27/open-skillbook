# Root-Cause Debugging Evidence Template

```markdown
# Root-Cause Investigation Report

- **Symptom:** `<exact error message, exit code, or unexpected behavior>`
- **Mode:** `Diagnose (Read-Only) | Fix & Regression Proof`
- **Reproduction Command:** `<exact command or UNREPRODUCED (reason)>`

---

## Investigation Trace
1. **Failure Site:** `<file:line — exact stack frame or broken invariant>`
2. **Origin / Root Cause:** `<file:line — where invalid state, missing check, or race originated>`
3. **Callers Checked:** `<other call sites using the same shared function/config>`
4. **Ruled-Out Hypotheses:** `<what was checked and falsified>`

---

## Root-Cause Fix & Regression Proof
- **Fix Applied (or Proposed):** `<minimal change fixing the shared root cause>`
- **Regression Test:** `<test name/path — confirmed failing before fix, passing after>`
- **Verification Output:** `<exact post-edit command + exit code + counts>`
- **Unverified Limits:** `<any production/environment conditions not locally reproducible>`
```
