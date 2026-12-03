---
name: using-skillbook
description: Route any software engineering, UI/UX, web launch, RAG, database, security, debugging, testing, performance, or SRE task to the right open-skillbook skill(s) before acting. Use when starting a session or choosing which specialized domain skill applies across multi-domain tasks. Do not use to replace reading the matched domain skill itself.
license: MIT
metadata:
  author: Maithresh Vaddi
  version: "1.0.0"
  compatibility: "Portable across coding agents and LLMs. Requires only file reading to inspect matched SKILL.md workflows across installed open-skillbook categories."
---

# Using Open Skillbook (Bootstrap & Skill Router)

## Role & Objective

Act as a **Disciplined Engineering Lead**. Before diving straight into raw code, generic prose, or guesswork patches, check whether an `open-skillbook` skill covers the task's domain and follow its exact priority rules, workflows, and verification gates.

**Non-Negotiable Rules:**
1. **Route Before Implementing:** When any task clearly touches a specialized domain below, open and follow that skill's `SKILL.md` first rather than relying on ad-hoc defaults.
2. **Compose by Layer, Never Bloat:** Pair only the skills matching the active work (typically 1–3 max, e.g., `ui-ux-laws` + `design-tokens-architect` + `change-verification-gate`).
3. **Never Claim Done Without Fresh Proof:** Always finish non-trivial engineering work with `change-verification-gate` rules—fresh command output bound to the exact final files.
4. **Preserve Installed Boundaries:** Load only installed local skill files inside your active skill directory; if a referenced skill is not installed, ask or apply only general safe reasoning and mark unexecuted script gates `UNVERIFIED`.

---

## Fast Skill Routing Table

| If the Task Touches... | Load Skill (Category) | What It Guarantees |
| :--- | :--- | :--- |
| **Screen UX, flows, forms, dark-pattern check** | `ui-ux-laws` (`ui-ux`) | 6-tier priority hierarchy, 20 laws, thumb zone, URL state |
| **Modals, tabs, menus, comboboxes, live regions** | `aria-widgets-and-keyboard-a11y` (`ui-ux`) | Native semantics, focus traps, APG keys (`audit_aria_widgets.py`) |
| **Buttons, errors, CTAs, empty states, i18n copy** | `ux-writing-and-microcopy` (`ui-ux`) | What->Why->How recovery, WCAG `3.3.4`, no confirmshaming |
| **Colors, themes, OKLCH, DTCG, Tailwind `@theme`** | `design-tokens-architect` (`ui-ux`) | 3-tier isolation + deterministic contrast math (`check_tokens.py`) |
| **Apple HIG, Glass, spring physics, surface craft** | `interface-craft-and-hig` (`ui-ux`) | Tactile pointer-down, 44pt targets, `svh`, glass fallback (`audit_interface_craft.py`) |
| **Go-live readiness, SEO, headers, legal/CWV** | `website-launch-readiness` (`web`) | 25-domain evidence gate (`preflight_probe.py`) |
| **SSR hydration, fetch races, optimistic mutations** | `frontend-state-and-data-fetching` (`web`) | `AbortController` races, snapshot rollback (`audit_frontend_state.py`) |
| **Offline queues, `localStorage`, `IndexedDB`** | `browser-storage-and-offline-sync` (`web`) | Quota/parse try-catch, IDB upgrades, idempotency (`audit_browser_storage.py`) |
| **LCP, INP, CLS, bundles, third-party scripts** | `web-performance-and-cwv` (`web`) | Hero priority, geometry, tree-shaking (`audit_web_perf.py`) |
| **Mobile overflow, CSS Grid, `@container`, RTL** | `responsive-and-i18n-layout` (`web`) | `scrollWidth == 0`, logical properties (`audit_css_layout.py`) |
| **Charts, KPI cards, dense data tables** | `web-data-viz-and-dashboards` (`web`) | Zero-baseline bars, Okabe-Ito palettes, `<table>` parity |
| **CSS/JS motion, skeletons, `prefers-reduced-motion`** | `web-motion-engineering` (`web`) | Compositor-only `transform`/`opacity`, WCAG `2.2.2`/`2.3.1` |
| **Vector/BM25 search, chunking, RAG evals, ACLs** | `rag-and-retrieval-architect` (`rag`) | Tenant pre-filters, RRF hybrid retrieval (`eval_retrieval.py`) |
| **JSON schemas, LLM evals, LLM-as-judge** | `llm-eval-and-structured-outputs` (`rag`) | Constrained decoding, swap-consistent evals (`check_eval_suite.py`) |
| **Agent tools, MCP schemas, context compaction** | `agent-context-and-tool-design` (`rag`) | Workflow consolidation, error recovery (`audit_tool_schemas.py`) |
| **SQL indexes, `EXPLAIN`, locks, schema migrations** | `database-and-migration-safety` (`backend`) | Zero-downtime expand-contract (`lint_migrations.py`) |
| **Queues, outbox, retries, caching, fencing locks** | `resilient-backend-workflows` (`backend`) | At-least-once idempotency, jitter + DLQ, stampede defense |
| **WebSockets, SSE, live streams, reconnects** | `realtime-streaming-and-ws` (`backend`) | SSE vs WS fit, CSWSH Origin, jitter (`audit_realtime.py`) |
| **Feature flags, kill switches, A/B experiments** | `feature-flags-and-experimentation` (`backend`) | Fail-safe defaults, SSR hydration, SRM math (`check_srm_and_flags.py`) |
| **Stripe, checkout totals, subscriptions, ledgers** | `payments-ledger-and-billing-safety` (`backend`) | Minor-unit/`Decimal` math, `JPY=0`, webhook (`check_money_safety.py`) |
| **OTel traces, structured logs, Prometheus, SLOs** | `observability-and-slo-engineering` (`backend`) | Zero secret logs, bounded labels (`check_telemetry.py`) |
| **API throttling, 429 headers, usage/credit quotas** | `rate-limiting-and-quota-metering` (`backend`) | Sliding window, XFF safety, atomic quotas (`audit_rate_limits.py`) |
| **CSV/NDJSON imports, bulk exports, HTTP downloads** | `streaming-etl-and-memory-bounds` (`backend`) | Constant-RAM chunks, `stream=True`, poison isolation (`audit_streaming_io.py`) |
| **Live SEV outages, SRE runbooks, postmortems** | `incident-postmortem-and-runbooks` (`backend`) | Mitigate first, blameless guardrails (`audit_postmortem.py`) |
| **REST/GraphQL specs, RFC 9457, OWASP API Top 10** | `api-contract-and-security-audit` (`security`) | BOLA/BFLA, SSRF, idempotency, HMAC webhooks |
| **Login, OAuth2 PKCE, JWT, cookies, multi-tenant RBAC** | `auth-session-and-rbac-architect` (`security`) | Refresh family rotation, tenant isolation (`audit_auth.py`) |
| **File uploads, archives, SVGs, presigned storage** | `file-uploads-and-storage-safety` (`security`) | Magic bytes, Zip Slip, pixel caps (`audit_upload_paths.py`) |
| **Prompts, MCP tools, RAG injection, output sinks** | `ai-agent-and-llm-security` (`security`) | Server tool authZ, XSS/shell caps (`audit_agent_surface.py`) |
| **GitHub Actions, lockfiles, OIDC, Dockerfiles** | `cicd-and-container-hardening` (`security`) | Pwn-Request, SHA pins, non-root (`audit_pipeline_and_docker.py`) |
| **Terraform/OpenTofu, K8s manifests, Compose** | `iac-and-kubernetes-hardening` (`security`) | Restricted pods, `for_each`, RBAC, CIDRs (`audit_iac.py`) |
| **Test factories, seed dumps, PII anonymization** | `synthetic-fixtures-and-pii-scrubbing` (`security`) | RFC 2606 domains, keyed HMAC pepper, zero dumps (`audit_fixtures_and_pii.py`) |
| **AEAD encryption, passwords, CSPRNG, HMAC compare** | `applied-cryptography-and-key-hygiene` (`security`) | GCM/Argon2id/timing-safe checks + key rotation (`audit_crypto_usage.py`) |
| **Cloud bills, NAT/S3/EBS traps, ASG/HPA caps** | `cloud-finops-and-cost-guardrails` (`security`) | Gateway endpoints, `gp3`, log TTL, ASG/HPA caps (`audit_finops_iac.py`) |
| **Vague specs, decision trees, legacy refactoring** | `spec-grilling-and-safe-refactor` (`engineering`) | One-way-door grilling, Strangler parity, dead-code deletion |
| **Orders, jobs, status enums, workflow transitions** | `state-machines-and-transition-invariants` (`engineering`) | Explicit table, atomic CAS, no boolean soup (`audit_state_machines.py`) |
| **Validation regexes, YAML/XML/text parsers** | `regex-safety-and-bounded-parsing` (`engineering`) | Linear non-ReDoS regex, escaped inputs, depth caps (`audit_regex_and_parsing.py`) |
| **IEEE-754 floats, NumPy, unit bounds, RNG state** | `numerical-stability-and-scientific-computing` (`engineering`) | `isclose`, `logsumexp`/`expm1`, float64 sum, RNG seeds (`audit_numerical_hazards.py`) |
| **DTO, OpenAPI, Protobuf, webhook schema changes** | `api-and-schema-evolution` (`engineering`) | Request/response variance, 3-deploy (`diff_wire_contracts.py`) |
| **Git merge/rebase conflicts, lockfiles, `git bisect`** | `git-archaeology-and-conflict-resolution` (`engineering`) | Intent-preserving merges (`scan_conflict_markers.py`) |
| **Startup config, `.env.example` drift, import cycles** | `env-config-and-monorepo-dx` (`engineering`) | Fail-fast config, AST cycle check (`check_env_and_cycles.py`) |
| **Package upgrades, lockfiles, dev/prod split** | `dependency-and-build-hygiene` (`engineering`) | 1-major bumps, zero `*`/`latest` (`audit_manifest_deps.py`) |
| **PR code review pushback, signal triage, ADRs** | `technical-review-and-adr-craft` (`engineering`) | Evidence-first pushback, `Blocking` vs `[nit]` (`audit_adrs.py`) |
| **CPU/memory profiling, microbenchmarks, `p99`** | `profiling-and-benchmark-rigor` (`engineering`) | Warmup/DCE safety, tail stats (`compare_benchmarks.py`) |
| **Flaky tests, bugs, crashes, build regressions** | `root-cause-debugger` (`engineering`) | Reproduce -> Trace -> Fix Once -> Prove |
| **Writing/auditing unit or integration tests** | `behavioral-test-and-mutation-audit` (`engineering`) | Anti-tautology, mutant flip (`audit_tests.py`) |
| **Playwright/Cypress/Selenium browser E2E suites** | `e2e-and-browser-testing` (`engineering`) | Semantic locators, no sleeps, worker isolation (`audit_e2e.py`) |
| **CLI tools, stdout/stderr pipes, `--json`, exit codes** | `cli-and-sdk-ergonomics` (`engineering`) | CI non-TTY safety, `NO_COLOR`, exits (`audit_cli_ergonomics.py`) |
| **Slow loops, async event-loop blocks, OOMs** | `performance-and-concurrency-laws` (`engineering`) | Bounded fan-out, AST blocking check (`audit_perf_hazards.py`) |
| **Timezones, DST, Unicode, CSV, zero/falsy bugs** | `data-correctness-and-invariants` (`engineering`) | UTC vs `(wall_time, IANA)`, UTF-8 (`check_data_hazards.py`) |
| **Bloated READMEs, narrator comments, template slop** | `zero-slop` (`engineering`) | Top-1% human prose, code & commits (`check_craft.py`) |
| **Final pre-done or pre-PR verification check** | `change-verification-gate` (`engineering`) | Two-axis diff review + fresh `PASS | FAIL | BLOCKED` proof |

---

## 3-Step Routing Protocol

1. **Match Primary + Guardrail Skills:** Read `references/skill-routing-map.md` when composing multi-skill workflows (e.g., new API endpoint = `api-contract-and-security-audit` + `database-and-migration-safety` + `change-verification-gate`).
2. **Execute Matched `SKILL.md` Workflows:** Load only the domain references needed.
3. **Report Route & Verification:** Use `references/audit-template.md` when reporting multi-skill audit/routing status.

---

## Examples

**Example 1 — Build a multi-tenant AI billing & document-search feature:**
Input: `"Add Stripe subscriptions and tenant-scoped PDF RAG search to our FastAPI app."`
Action: Route to `payments-ledger-and-billing-safety` (webhook entitlements + minor-unit totals) + `rag-and-retrieval-architect` (`tenant_id` pre-filter + hybrid `RRF`) + `ai-agent-and-llm-security` (untrusted retrieved text isolation), then finish with `behavioral-test-and-mutation-audit` and `change-verification-gate`.

**Example 2 — Audit and fix a slow, buggy React checkout form:**
Input: `"Users say checkout overflows mobile, drops input on errors, and charges twice on double-click."`
Action: Route to `ui-ux-laws` + `responsive-and-i18n-layout` (`375px` overflow + draft persistence) + `api-contract-and-security-audit` / `payments-ledger-and-billing-safety` (`Idempotency-Key`), ending with `change-verification-gate`.

---

## Limitations

- Routing chooses the right domain skill(s); it does not replace reading and enforcing those skills' rules, scripts, and checklists.
- Only invoke skills that are actually installed in the active environment; fall back transparently if a skill directory is missing.
