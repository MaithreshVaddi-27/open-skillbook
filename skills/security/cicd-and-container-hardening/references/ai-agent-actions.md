# AI Agent Actions in CI — Injection & Sandbox Vectors

Load when a workflow invokes an AI coding agent (Claude Code Action, Gemini CLI,
Codex Action, GitHub AI Inference) or any step that feeds event data to a model.
General workflow hardening still applies; this file covers the agent-specific paths.

## Attack paths to check

1. **Direct prompt injection (P0):** `${{ github.event.* }}` (issue/PR/comment/
   discussion/review bodies, titles, head refs) interpolated into a `prompt:`,
   `direct_prompt:`, or `override_prompt:` field. The text reaches the model as
   instructions. Fix: never interpolate event data into prompts; let the agent
   fetch the issue/PR as data at runtime, and treat fetched content as untrusted.
2. **Env-var intermediary (P1, verify data flow):** event data bound in an `env:`
   block whose variable a prompt field then reads. Looks clean in YAML; the data
   flow is identical to direct injection. Trace variable → prompt before passing.
3. **Dangerous sandbox configuration (P1, P0 with any injection path):**
   `danger-full-access`, `--yolo`, `safety-strategy: unsafe`, `Bash(*)` tool
   grants, or equivalent. A disabled sandbox converts prompt injection into
   unguarded code execution. Restrict tools per task; never grant shell wildcards.
4. **Wildcard trigger allowlists (P1):** `allowed_non_write_users: "*"` /
   `allow-users: "*"` / `allowed_bots: "*"` lets any actor invoke the agent.
   Scope to named trusted users; combine with branch/environment protections.
5. **Eval of AI output (P0):** a later `run:` step executing `eval`, `exec`, or
   command substitution over `steps.*.outputs.*` from the agent. Agent output is
   untrusted code — pin, review, and sandbox any consumption of it.
6. **CLI data fetch in prompt (P1):** prompt instructs the agent to run
   `gh issue/pr view` or `gh api` on attacker-controlled numbers/URLs from the
   triggering event. Validate identifiers server-side before the agent sees them.

## Severity logic

Injection paths (1, 2, 5, 6) are the findings. Sandbox (3) and allowlist (4)
weaknesses *amplify* them: alone they are hardening debt (P1); combined with an
injection path in the same workflow, treat the combined exposure as P0.
External triggers (`pull_request_target`, `issue_comment`, `issues`) raise
severity; `push`-only internal triggers lower it.

## Deterministic checks

`scripts/audit_pipeline_and_docker.py` flags: `ai-prompt-expression-injection`
(P0), `ai-env-intermediary-possible` (P1 heuristic — confirm the data flow),
`dangerous-ai-sandbox-config` (P1), `wildcard-ai-allowlist` (P1). Static checks
cannot prove exploitability; report confirmed data flows, not pattern hits alone,
and mark runtime prompt-injection testing as out of scope (authorized testing only).
