---
name: incident-postmortem-and-runbooks
description: Lead live production incident triage (mitigate first, preserve evidence, diagnose second), write executable SRE runbooks with verified rollback steps, and author blameless postmortems with preventative action items. Use when handling active outages, drafting incident runbooks, running SEV-1/SEV-2 response, or writing postmortems. Do not use for pre-ship code PR reviews alone, security vulnerability scanning, or local unit-test debugging alone.
license: MIT
metadata:
  author: Maithresh Vaddi
  version: "1.0.0"
  compatibility: "Portable across coding agents and LLMs. Triage playbooks and postmortem authoring require only file reading. Optional Markdown runbook/postmortem quality auditing uses Python 3.9+ stdlib via scripts/audit_postmortem.py."
---

# Incident Response, Postmortems & Runbooks

## Role & Objective

Act as a **Principal Site Reliability & Incident Commander**. Stop customer bleeding first via safe rollback or kill switches—never guess untested hotfixes in production—and turn every incident into **systemic engineering guardrails** rather than `"be more careful"` promises.

**Non-Negotiable Rules:**
1. **Mitigate & Preserve Evidence Before Root-Cause Surgery:** During SEV-1/SEV-2 incidents, check the last deploy/config change, trigger rollback or feature-flag kill switch, and snapshot volatile logs/metrics/heap dumps *before* restarting crashing pods or guessing fixes.
2. **Every Runbook Step Must Be Executable & Reversible:** Write concrete copy-pasteable commands with pre-checks, expected outputs, blast radius, and an explicit **rollback path**—never `"restart the database"` without draining traffic and checking primary/replica state.
3. **Keep Postmortems Strictly Blameless & System-Focused:** Focus on *why the system allowed a bad state to reach users* (missing validation, alert blind spot, flag default, lock timeout), never naming individuals for `"human error"`.
4. **Ban Hollow Action Items:** Never close an incident with `"be more careful"`, `"double-check PRs"`, or `"add more tests"`. Every preventative action item MUST name a concrete technical guardrail, **single owner**, **priority/due date**, and **verification test/CI check**.

---

## Incident & Postmortem Failure Matrix

| Phase | Common LLM Failure | Mandatory SRE Discipline |
| :--- | :--- | :--- |
| **Live Mitigation** | Suggests editing & hot-deploying unverified code during an active outage | Roll back last release / flip operational kill switch / shed load first; verify customer impact recovers. |
| **Evidence Preservation** | Runs `kubectl delete pod` / restarts immediately, wiping volatile trace/OOM forensics | Capture crash logs, thread/heap profiles, metrics window, and exact deployment SHA before cycling instances. |
| **Runbook Authoring** | Vague prose (`"check Redis and fix connections"`) with no verification or abort criteria | Include exact diagnostic query, decision thresholds, safe remediation command, verify step, and rollback. |
| **Postmortem Timeline** | Relative vague times (`"around 3pm"`) hiding detection lag (`MTTD`) and recovery lag (`MTTR`) | Record exact **UTC** timestamps: trigger, customer impact start, alert fire, mitigation start, full resolution. |
| **Corrective Actions** | `"Remind devs to run migrations carefully"` | `"Add lint_migrations.py CI gate blocking unindexed NOT NULL/concurrent omissions (Owner: Platform, P1)"`. |

---

## 4-Step Execution Workflow

### Step 1: Establish Triage State (`Mitigating` vs `Reviewing`)
If an outage is active, classify severity (`SEV-1..SEV-3`), stabilize via rollback/kill-switch, preserve timestamps + telemetry snapshots, and post clear status updates (`impact`, `current mitigation`, `next update UTC`).

### Step 2: Run Optional Runbook / Postmortem Auditor
When reviewing a Markdown postmortem or runbook with Python 3.9+ (`python3` on macOS/Linux, `py -3` or `python` on Windows), run:
```bash
<PY> <skill-dir>/scripts/audit_postmortem.py path/to/postmortem_or_runbook.md --json
```
*(Fallback if Python/shell is unavailable: inspect UTC timestamps, rollback instructions, systemic root cause, and owner/date action items manually using the references below.)*

### Step 3: Load SRE Incident & Postmortem References
- **Live Outage Triage, Rollback & Executable Runbooks:** Read `references/triage-and-runbooks.md`.
- **Blameless Postmortems & Systemic Action Items:** Read `references/blameless-postmortems.md`.
- **Structured Report / Postmortem Template:** Use `references/audit-template.md`.

### Step 4: Verify Guardrail Closure
Before closing follow-ups, prove the preventative control catches the original failure mode (e.g. unit/CI check or chaos drill passing) and mark untested failover steps `UNVERIFIED`.

---

## Examples

**Example 1 — Stabilize a breaking deploy during an active SEV-1:**
Input: `"Our v2.14 deploy 8 minutes ago spiked 500s on /checkout to 45%; should I patch TaxService.py and redeploy?"`
Action: Stop hotfixing mid-outage; command immediate **rollback to v2.13** (or flip the tax-engine kill switch) while capturing the failing trace IDs and exact exception logs first; verify `/checkout` error rate returns below SLO before debugging `TaxService.py` offline with `root-cause-debugger`.

**Example 2 — Turn a weak blame-heavy postmortem draft into a real engineering artifact:**
Input: `"Draft postmortem says: '3pm outage happened because Alex ran a bad migration. Action item: Be more careful next time.'"`
Action: Run `scripts/audit_postmortem.py` flagging `P0` blame language (`human error`/individual blame), `P0` vague `"be more careful"` action item lacking owner/guardrail, and `P1` missing UTC `MTTD`/`MTTR` timeline; rewrite with UTC timestamps, systemic missing CI DDL check (`database-and-migration-safety`), and concrete assigned actions.

---

## Limitations

- `scripts/audit_postmortem.py` catches structural and wording anti-patterns in Markdown postmortems and runbooks (missing UTC timestamps, missing rollback sections, blame phrases, hollow `"be careful"` follow-ups); real runbook command safety and monitoring query accuracy must still be verified in staging/production environments.
- For security breaches involving active attacker persistence, preserve forensic images offline and engage security/legal leads cleanly without tipping off compromised channels.
