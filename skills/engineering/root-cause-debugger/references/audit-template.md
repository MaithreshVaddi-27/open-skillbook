# Root-Cause Debugging Evidence Template

```markdown
# Root-Cause Investigation Report

- **Symptom:** `<exact error message, exit code, or unexpected behavior>`
- **Mode:** `Diagnose (Read-Only) | Fix & Regression Proof`
- **Context:** `<revision, environment, input, order, or seed>`
- **Reproduction:** `<exact command and observed result, or UNREPRODUCED (reason)>`

---

## Investigation Trace
1. **Failure Site:** `<file:line — exact stack frame or broken invariant>`
2. **Origin / Root Cause:** `<location and evidence; mark as confirmed incident cause, demonstrated code defect, or hypothesis>`
   **Discriminating check:** `<prediction, alternative, and observed result or proposed check>`
3. **Callers Checked:** `<other call sites using the same shared function/config>`
4. **Ruled-Out Hypotheses:** `<what was checked and falsified>`

---

## Root-Cause Fix & Regression Proof
- **Fix Applied (or Proposed):** `<minimal change fixing the shared root cause>`
- **Regression Test:** `<test name/path and observed red/green results; otherwise state which result is unverified and why, or N/A for diagnosis only>`
- **Verification Output:** `<exact command, revision, exit code, and counts for checks run; list checks not run separately>`
- **Unverified Limits:** `<any production/environment conditions not locally reproducible>`
```
