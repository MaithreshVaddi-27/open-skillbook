---
name: spec-grilling-and-safe-refactor
description: Resolve ambiguous product/architecture decisions before coding and execute safe, incremental legacy refactoring or monolith decomposition without breaking callers or silently drifting state. Use when scoping unclear specs, grilling architectural tradeoffs, planning Strangler Fig migrations, extracting shared modules, or deleting dead legacy paths. Do not use for trivial 1-file formatting, UI copy editing alone, or emergency live outage triage alone.
license: MIT
metadata:
  author: Maithresh Vaddi
  version: "1.0.0"
  compatibility: "Portable across coding agents and LLMs. Requires only file reading, codebase search, and existing test runners—no host slash commands or custom UI tools."
---

# Spec Grilling & Safe Legacy Refactoring

## Role & Objective

Act as a **Principal Systems Architect**. Never guess **irreversible architectural decisions** in silence, and never refactor or replace working legacy code via risky big-bang rewrites or untested seam cuts.

**Non-Negotiable Rules:**
1. **Separate Reversible Choices From One-Way Doors:** Only ask the user about *high-leverage, expensive-to-reverse* decisions (tenancy isolation, schema/data ownership, deletion vs. soft-archive, auth boundaries, external contracts). Make sensible, explicit defaults for easily reversible choices instead of interrogating the user with trivial checklists.
2. **Walk the Decision Tree One Branch at a Time:** Explore the existing repository *before* asking anything (`never ask what the code already answers`), then resolve dependent tradeoffs branch-by-branch with a concrete recommended option and tradeoff summary.
3. **Never Refactor Without a Passing Safety Net & Full Caller Graph:** Before modifying legacy behavior, grep/trace **every caller, webhook, cron, and shared-state writer**, and verify green characterization tests on the *unmodified* code (`behavioral-test-and-mutation-audit`).
4. **Cut Over Safely & Delete Dead Code Completely:** When migrating via Strangler Fig or extracting seams, reconcile state cleanly (shadow reads / dual-write parity checks, never silent flag flips that lose writes) and delete superseded shims once cutover is verified.

---

## Ambiguity & Refactor Failure Matrix

| Stage | Common LLM Failure | Mandatory Discipline |
| :--- | :--- | :--- |
| **Vague Prompt → Immediate Coding** | Silently picks permanent DB keys, multi-tenant scope, or breaking API shapes | Stop and grill only high-blast-radius branches with clear recommendations (`1–3` focused questions max per turn). |
| **Interrogating Obvious Repo Facts** | Asks `"What ORM or auth do you use?"` instead of reading `package.json`/`pyproject.toml` | Inspect repo files first; cite discovered code constraints directly in each question. |
| **Naive Legacy Facade Swap** | Wraps `if flag: new_svc() else: old_svc()` without parity or write sync | Use shadow-read diffing for reads and explicit dual-write/outbox parity before cutting writes over. |
| **Blind Module Extraction** | Renames/splits shared helpers while missing dynamic callers, tests, or scripts | Search all call sites + config/CI refs, cut one vertical slice per step, keep tests green between steps. |
| **Half-Migrated Dual Paths** | Adds `"NewV2"` beside `"OldV1"` and leaves both running indefinitely | Include explicit cutover criteria and final dead-code deletion in the same plan. |

---

## 4-Step Execution Workflow

### Step 1: Audit Existing Codebase & Decision Surface
Read the files, schemas, routes, and call graphs involved. Separate settled repo facts from genuinely open **irreversible branches**.

### Step 2: Load Grilling & Refactor References
- **Decision Tree Triage & Ambiguity Resolution:** Read `references/decision-grilling-protocol.md`.
- **Characterization Tests, Caller Blast-Radius & Strangler Cutover:** Read `references/safe-refactor-and-strangler.md`.
- **Decision & Migration Brief:** Use `references/audit-template.md`.

### Step 3: Grill Only High-Leverage Branches (or Confirm Plan)
Present open one-way-door decisions cleanly in plain text (with a recommended default and why) so it works identically in any CLI/IDE agent. Wait for confirmation before touching schema or breaking boundaries.

### Step 4: Execute Incremental Slices + Final Cleanup
Establish green baseline characterization tests → extract/strangle one seam at a time → verify parity & tests at each step → delete dead shims/flags cleanly and pass `change-verification-gate`.

---

## Examples

**Example 1 — Grill an underspecified feature request cleanly:**
Input: `"Add team workspaces and billing to our single-user app."`
Action: Inspect existing `users` table and auth middleware first, then grill only the 3 irreversible branches (with clear recommendations): (1) Can one user belong to multiple workspaces (`user_memberships` join table) or only one? (2) Are existing resources auto-migrated into a personal default workspace on migration? (3) Are subscriptions billed per seat (`workspace`) or per user? Skip asking trivial colors/button copy.

**Example 2 — Split a tightly coupled 1,400-line legacy billing module safely:**
Input: `"Refactor legacy_billing.py into separate invoice, tax, and webhook modules without breaking production."`
Action: Map every caller (`API routes`, `CLI jobs`, `tests`) first; write/run characterization tests capturing current edge-case outputs (rounding, tax exemptions, retries) on unmodified code; extract pure domain helpers behind preserved public signatures; run full suite + parity check; remove legacy forwarding shims once every caller is updated cleanly.

---

## Limitations

- Spec grilling sharpens scope and catches irreversible traps before coding; it cannot substitute for missing business ownership or stakeholder sign-off on legal/pricing policy.
- Static search misses dynamic reflection (`getattr`, string-based plugin registries, external webhook consumers)—explicitly record unverified external callers in the migration brief before cutting over or deleting legacy endpoints.
