# Blameless Postmortems & Systemic Prevention

## 1. Required Postmortem Anatomy

| Section | What Good Looks Like | What Fails Review |
| :--- | :--- | :--- |
| **Impact & UTC Timeline** | Exact `YYYY-MM-DD HH:MM UTC` for trigger, start, detect (`MTTD`), mitigate (`MTTR`), resolve + exact `%`/count of failed requests | `"Yesterday afternoon, down for a bit"` |
| **Contributing Factors (5-Whys Tree)** | Multiple systemic causes: code change + missing CI gate + delayed alert threshold + manual runbook gap | `"Bob ran the wrong script (human error)"` |
| **What Went Well / Where We Got Lucky** | Fast rollback mechanism, accurate alert routing, clear user communication | Skipping what actually saved recovery time |
| **Corrective Action Items** | **Prevent** (CI lint / schema lock), **Detect** (burn-rate alert), **Mitigate** (kill-switch) — each with Owner + Target Date + Verification proof | `"Be more careful"`, `"Review PRs harder"` |

---

## 2. Rewriting Hollow Action Items

- `"Developer should check migrations carefully"` → `"Enable lint_migrations.py in PR CI blocking unindexed concurrent locks (Owner: @backend-platform, Due: 2026-12-10)"`
- `"Add better monitoring"` → `"Add p95 latency + 5xx multi-window burn-rate alert on /api/checkout routing to primary on-call (Owner: @sre-team, Due: 2026-12-08)"`
