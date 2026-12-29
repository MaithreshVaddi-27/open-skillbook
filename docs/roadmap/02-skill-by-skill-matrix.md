# 02 — Skill-by-Skill Audit & Action Matrix (All 50 Skills)

## Action Taxonomy

| Action | Meaning | Count |
| :--- | :--- | ---: |
| **`RETAIN`** | Well-scoped, accurate, high signal; minimal maintenance only (sync doc/placeholder/contract if flagged) | 9 |
| **`IMPROVE-SCRIPT`** | Strong scope, but helper script has confirmed bugs (`P0`-only exit, regex false positives, missing `$ref`, `rglob`, etc.) or needs AST/semantic upgrade | 21 |
| **`DEEPEN`** | High-value domain, but `references/` and/or deterministic verification are too thin vs. frontier-LLM baselines (target deeper playbooks + hard SkillsBench-style fixtures) | 13 |
| **`REFRAME-OR-SPLIT`** | Over-broad, noisy, or mis-scoped relative to repo's core engineering positioning; reframe as focused companion/optional pack or tighten boundary | 5 |
| **`MERGE-CANDIDATE`** | Significant conceptual overlap with a stronger neighbor; evaluate consolidation to cut always-on L1 context tokens | 2 |
| **`REMOVE`** | *None unconditionally* — no skill is broken/harmful enough to delete outright without eval data; 3 `MERGE-CANDIDATE` + 2 optional-pack candidates (`zero-slop`, `ux-writing-and-microcopy`) are flagged for Phase 2 pruning if non-saturating evals show Δ ≈ 0 | 0 |

Legend for **Reg** = registered in `scripts/audit_project.py` (`Y`/`N`/`—`); **Type** = `AST` / `Regex` / `JSON` / `None`; **T+/−** = positive / negative queries in `evals/trigger-cases.jsonl`; **L / RW** = `SKILL.md` lines / total `references/` words.

---

## `ui-ux/` (5 skills)

| Skill | L / RW | Script (Type, Reg) | T+/− | Key Finding `[VERIFIED]` | Action |
| :--- | :---: | :--- | :---: | :--- | :--- |
| `aria-widgets-and-keyboard-a11y` | 76 / 733 | `audit_aria_widgets.py` (Regex, Y) | 2/0 | Concrete APG keyboard/focus rules; `rglob` perf cliff; shallow refs (11L `composite-apg-widgets.md`) | **DEEPEN** — expand APG state-machine specs (combobox/treegrid/roving tabindex) + JSX AST parser |
| `design-tokens-architect` | 92 / 985 | `check_tokens.py` (Regex, **N**) | 0/0 | Real contrast math + 3 assets; unregistered in `audit_project.py`; non-standard JSON output schema; 0 triggers | **IMPROVE-SCRIPT** — unify `--json` envelope, add APCA/OKLCH gamut-clip checks, wire into `audit_project.py` (gated on token JSON/CSS), add triggers |
| `interface-craft-and-hig` | 67 / 1,739 | `audit_interface_craft.py` (Regex, Y) | 1/1 | Good depth after motion merge; **AUD-01 live bug** (exits `0` on `P1` → `audit_project.py` exit `2`); hardcoded `python3 scripts/`; `finding_count` schema | **IMPROVE-SCRIPT** — fix P1 exit code + JSON key + `<PY> <skill-dir>/` |
| `ui-ux-laws` | 98 / 4,699 | *(None)* | 2/2 | One of only 2 deep ref playbooks; still generalist overlap with 4 specialists; 0% delta in saturated UI/UX ablation | **RETAIN** — keep as `web-ui` pack anchor; test on dark-pattern/conflict-hierarchy hard fixtures |
| `ux-writing-and-microcopy` | 88 / 1,145 | *(None)* | 0/0 | Clean prose rules & solid refs; 0 triggers; low specialist depth relative to frontier LLMs (high saturation risk `[HYPOTHESIS]`) | **REFRAME-OR-SPLIT** — move out of `core` into optional `web-ui` pack; add trigger pair & hard ICU/bidi-copy fixture |

---

## `web/` (6 skills)

| Skill | L / RW | Script (Type, Reg) | T+/− | Key Finding `[VERIFIED]` | Action |
| :--- | :---: | :--- | :---: | :--- | :--- |
| `browser-storage-and-offline-sync` | 55 / 804 | `audit_browser_storage.py` (Regex, Y) | 0/0 | Strong offline/IDB rules; **AUD-01 live bug** (exits `0` on `P1`); hardcoded `python3 scripts/`; `finding_count` schema; 0 triggers | **IMPROVE-SCRIPT** — fix P1 exit code, JSON key, `<PY> <skill-dir>/`; add Web Locks/SW background-sync conflict cases |
| `frontend-state-and-data-fetching` | 75 / 817 | `audit_frontend_state.py` (Regex, Y) | 2/0 | High signal on races/hydration/optimistic rollback; complements Vercel React rules; regex-only misses custom hook wrappers | **RETAIN** — add hard multi-file race/TanStack/RSC boundary fixtures |
| `responsive-and-i18n-layout` | 84 / 880 | `audit_css_layout.py` (Regex, Y) | 0/0 | Good logical-property/RTL focus; simplest web auditor (120L regex); 0 triggers | **IMPROVE-SCRIPT** — add CSS AST/tokenizer for container queries, `100vh` inside media blocks, bidi-isolation checks, triggers |
| `web-data-viz-and-dashboards` | 81 / 1,129 | *(None, 2 assets)* | 0/0 | Accessible HTML/SVG starters are solid; 0 triggers; overlaps `ui-ux-laws` on visual polish `[HYPOTHESIS]` | **RETAIN** — move to optional `web-ui` pack; add triggers + small-multiples/log-scale misuse checks |
| `web-performance-and-cwv` | 76 / 701 | `audit_web_perf.py` (Regex, Y) | 0/0 | Current CWV thresholds; 0 triggers; regex scanner misses dynamic imports & RSC bundle leaks | **IMPROVE-SCRIPT** — add import-graph/hydration-payload checks + triggers; link Vercel rule packs rather than duplicating |
| `website-launch-readiness` | 90 / 5,596 | `preflight_probe.py` (Regex/net, **N**) | 1/1 | Deepest refs + best probe (DNS-pinning verified!); unregistered (intentionally networked); non-standard `status` schema; `P0`-only exit | **RETAIN** — keep explicit network-mode CLI; add `--schema-version` doc + automated mock-server SSRF/redirect/TLS regression tests |

---

## `rag/` (3 skills)

| Skill | L / RW | Script (Type, Reg) | T+/− | Key Finding `[VERIFIED]` | Action |
| :--- | :---: | :--- | :---: | :--- | :--- |
| `agent-context-and-tool-design` | 76 / 640 | `audit_tool_schemas.py` (JSON, **N**) | 0/0 | Current MCP/compaction focus; unregistered; 0 triggers; thin refs on multi-agent handoff/context-rot/tool-selection scaling | **DEEPEN** — add context-budget accounting, schema-ambiguity pair scoring (confusing sibling tool descriptions!), observation-masking traces |
| `llm-eval-and-structured-outputs` | 75 / 920 | `check_eval_suite.py` (JSON, **N**) | 0/0 | Unregistered; 0 triggers; mixes JSON-Schema constrained decoding with eval statistics — lacks Wilson CIs, McNemar, Cohen's κ, Krippendorff's α | **REFRAME-OR-SPLIT** — keep constrained-decoding & rubric hygiene here; spin out statistical rigor into net-new Top-5 skill `eval-statistics-and-bias-calibration` (see [04](04-top-5-technical-designs.md)) |
| `rag-and-retrieval-architect` | 77 / 943 | `eval_retrieval.py` (JSON, **N**) | 1/1 | Best `rag/` skill; deterministic RRF/NDCG/tenant-leak check + asset; `finding_count` schema; unregistered; lacks late-chunking/contextual retrieval/ACL-drift edge cases | **IMPROVE-SCRIPT** — unify JSON envelope, add contextual-retrieval & stale-index tombstone/ACL-revocation tests + hard fixture |

---

## `backend/` (9 skills)

| Skill | L / RW | Script (Type, Reg) | T+/− | Key Finding `[VERIFIED]` | Action |
| :--- | :---: | :--- | :---: | :--- | :--- |
| `database-and-migration-safety` | 75 / 1,048 | `lint_migrations.py` (Regex, Y) | 4/1 | Flagship skill, 4 pos triggers; regex SQL linter misses multi-statement PG transactions, ORM migrations (Prisma/Alembic/Drizzle), MySQL `ALGORITHM=INPLACE`/`INSTANT` limits, SQLite table-rebuild locks | **IMPROVE-SCRIPT** — upgrade to statement-level SQL lexer + PG transaction-block tracker (`BEGIN`/`COMMIT` around `CONCURRENTLY`) + Alembic/Prisma parsers |
| `feature-flags-and-experimentation` | 77 / 807 | `check_srm_and_flags.py` (Regex, Y) | 0/0 | Real SRM chi-square math; 0 triggers; mixes experimentation stats with flag-lifecycle hygiene | **IMPROVE-SCRIPT** — add sequential testing (mSPRT / alpha-spending), CUPED check, multi-variant Bonferroni/BH correction; add triggers |
| `incident-postmortem-and-runbooks` | 76 / 631 | `audit_postmortem.py` (Regex, **N**) | 0/0 | Good mitigate-first order; unregistered; 0 triggers; keyword-only Markdown auditor cannot detect causal blame disguised as systemic prose; overlaps `root-cause-debugger` on triage | **REFRAME-OR-SPLIT** — keep as optional `ops` pack skill; deepen runbook executable-verification & alert-fatigue metrics |
| `observability-and-slo-engineering` | 74 / 729 | `check_telemetry.py` (Regex, Y) | 1/0 | Solid cardinality/redaction basics; misses multi-window multi-burn-rate math (Google SRE workbook formulas!), tail-based sampling error retention, exemplars | **DEEPEN** — add stdlib burn-rate/error-budget calculator + OTel semantic-convention validator |
| `payments-ledger-and-billing-safety` | 73 / 642 | `check_money_safety.py` (Regex, Y) | 1/0 | Strong high-value rules; refs are thin (13L `money-math-and-ledgers.md`!); misses double-entry balance-sum invariant verifier, proration/tax-inclusive rounding modes, FX triangulation, chargeback reversals | **DEEPEN** — add double-entry ledger invariant checker (`sum(debits) == sum(credits)` per tx & currency) + rounding-mode edge-case playbook |
| `rate-limiting-and-quota-metering` | 74 / 643 | `audit_rate_limits.py` (Regex, Y) | 0/0 | Spoof-proof XFF & atomic reserve rules are strong; 0 triggers; thin refs on Redis Lua atomicity, distributed clock skew, sliding-window counter bias | **DEEPEN** — add Redis Lua race-free pattern + cost-based LLM token-bucket reservation (pre-reserve vs post-reconcile!) + triggers |
| `realtime-streaming-and-ws` | 76 / 1,022 | `audit_realtime.py` (AST+Regex, Y) | 0/0 | Strong CSWSH/slow-consumer rules; 0 triggers; misses HTTP/2-vs-HTTP/1.1 SSE connection-limit trap, WS subprotocol auth, sticky-session/pub-sub fanout | **IMPROVE-SCRIPT** — tighten AST coverage for Node/Python WS handlers, add triggers |
| `resilient-backend-workflows` | 72 / 715 | `audit_resilient.py` (Regex, Y) | 2/1 | Good domain; **README omits script**; **AUD-05 bug** (`r"retr"` matches `"retrieve"`, whole-file `outbox`/`dlq` substring checks!) | **IMPROVE-SCRIPT** — rewrite per-function AST/scope checks (Python `ast` + scoped JS/Go tokenizer) + update README |
| `streaming-etl-and-memory-bounds` | 76 / 625 | `audit_streaming_io.py` (AST+Regex, Y) | 0/0 | Solid OOM rules; 0 triggers; misses Parquet/arrow row-group sizing, generator-exhaustion bugs, gzip-bomb decompression limits | **RETAIN** — add triggers + Parquet/NDJSON resume-offset invariant tests |

---

## `security/` (7 skills)

| Skill | L / RW | Script (Type, Reg) | T+/− | Key Finding `[VERIFIED]` | Action |
| :--- | :---: | :--- | :---: | :--- | :--- |
| `ai-agent-and-llm-security` | 74 / 777 | `audit_agent_surface.py` (Regex, Y) | 0/1 | Excellent threat framing; regex misses indirect prompt-injection dataflow & MCP schema-diff pinning; **0 positive triggers** | **DEEPEN** — add MCP tool-manifest pin/diff verifier (hash descriptions/schemas to catch rug-pulls!) + positive triggers |
| `applied-cryptography-and-key-hygiene` | 54 / 633 | `audit_crypto_usage.py` (AST+Regex, Y) | 1/0 | Strong core; **AUD-05 bugs** (misses positional `iv`/`nonce`, `AnnAssign`, constant var nonces, reversed JS `===`, `PBKDF2` iterations, `CBC` w/o MAC); hardcoded `python3 scripts/`; latent P0-only exit; `finding_count` schema | **IMPROVE-SCRIPT** — fix AST gaps, add P1 rules + matching exit code, unify JSON envelope, fix `<PY> <skill-dir>/`, add Wycheproof edge-case refs |
| `auth-session-and-rbac-architect` | 73 / 857 | `audit_auth.py` (Regex, Y) | 0/0 | Smallest security script (108L regex); **0 triggers**; misses multi-tenant query-scope AST check, OAuth2 `iss`/mix-up attacks, passkey/WebAuthn RP-ID/UV traps, SAML XML signature wrapping | **DEEPEN** — expand OAuth/OIDC/WebAuthn protocol bugs + AST tenant-scoping checks + triggers |
| `cicd-and-container-hardening` | 74 / 1,130 | `audit_pipeline_and_docker.py` (Regex, Y) | 2/0 | Practices what it preaches on this repo; regex YAML scanner misses cross-file reusable workflows, `workflow_call` secret inheritance, BuildKit `--mount=type=secret`, SLSA provenance | **IMPROVE-SCRIPT** — add subset YAML structural parser + reusable-workflow cross-file check |
| `file-uploads-and-storage-safety` | 75 / 1,102 | `audit_upload_paths.py` (AST+Regex, Y) | 0/0 | Good Zip-Slip/SVG/bomb depth; **0 triggers**; misses polyglot image/PDF parsers, S3 path-style vs virtual-host, CRLF header injection on `Content-Disposition` | **RETAIN** — add triggers + RFC 6266 `filename*` tests |
| `iac-and-kubernetes-hardening` | 79 / 1,404 | `audit_iac.py` (Regex, Y), `audit_finops_iac.py` (Regex, Y) | 0/1 | **AUD-01 live bug** (`audit_finops_iac.py` exits `0` on `P1` → `audit_project.py` exit `2`); **0 positive triggers**; `audit_project.py` triggers both on *any* `.yaml` file; FinOps & K8s Security are distinct modes | **IMPROVE-SCRIPT** — fix P1 exit + JSON key; tighten surface detection (`kind:`/`resource "` instead of bare `.yaml`); add RBAC-graph escalation check + positive triggers |
| `synthetic-fixtures-and-pii-scrubbing` | 56 / 650 | `audit_fixtures_and_pii.py` (AST+Regex, Y) | 0/0 | Good HMAC-pepper & RFC 2606 focus; **AUD-01 P0-only exit bug** (latent exit `2` on P1-only target!); hardcoded `python3 scripts/`; `finding_count` schema; **0 triggers** | **IMPROVE-SCRIPT** — fix P1 exit code + JSON key + `<PY> <skill-dir>/` + triggers |

---

## `engineering/` (20 skills)

| Skill | L / RW | Script (Type, Reg) | T+/− | Key Finding `[VERIFIED]` | Action |
| :--- | :---: | :--- | :---: | :--- | :--- |
| `api-and-schema-evolution` | 82 / 1,682 | `diff_wire_contracts.py` (JSON, **N**) | 1/3 | **AUD-03** (`$ref`/composition/parameters ignored!) & **AUD-04** (`SKILL.md:34` enum rule contradiction!); unregistered; asset present | **IMPROVE-SCRIPT** — add full `$ref`/`allOf`/`oneOf`/`anyOf`/`items`/parameter resolver + fix `SKILL.md:34` + add YAML/GraphQL/.proto notes |
| `behavioral-test-and-mutation-audit` | 48 / 759 | `audit_tests.py` (AST+Regex, **N**) | 2/1 | Good philosophy; unregistered; 48L body thin for flagship; no real mutation runner (just static hygiene!) | **DEEPEN** — add optional stdlib AST mutant-operator runner (`mutants_smoke.py` in temp copy for Python!) so claims move from *predicted* to *killed/survived* |
| `change-verification-gate` | 59 / 534 | `check_verification_evidence.py` (Regex, **N**) | 0/2 | README omits script; **AUD-05** (pure keyword regex passes fabricated reports!); **0 positive triggers**; thin refs (534W) | **IMPROVE-SCRIPT** — parse structured JSON evidence manifests (verify git SHA exists, commands match recorded exit codes, skipped-test counts match) + update README + add triggers |
| `cli-and-sdk-ergonomics` | 76 / 566 | `audit_cli_ergonomics.py` (AST+Regex, **N**) | 0/0 | Good rules; unregistered; **0 triggers**; thin refs (566W) | **RETAIN** — register as optional/auto-cli scanner; add triggers |
| `data-correctness-and-invariants` | 74 / 733 | `check_data_hazards.py` (AST+Regex, Y) | 0/0 | High value, catches real bugs (UTC vs IANA, UTF-8, CSV formulas); **0 triggers**; thin on RFC 5545 DST gap/fold ambiguities & grapheme truncation | **DEEPEN** — add triggers + DST ambiguous-hour / Unicode NFC-NFD / bidi-override checks |
| `dependency-and-build-hygiene` | 76 / 608 | `audit_manifest_deps.py` (Regex, Y) | 0/0 | Solid manifest checks; **0 triggers**; lacks lockfile integrity/provenance/typosquat/install-hook analysis (deferred to new Top-5 supply-chain skill) | **RETAIN** — add triggers; cross-link new supply-chain forensics skill |
| `e2e-and-browser-testing` | 77 / 818 | `audit_e2e.py` (Regex, Y) | 0/0 | Clean Playwright/Cypress anti-flake rules; **0 triggers**; shallow framework-agnostic refs | **RETAIN** — add triggers + trace-artifact debugging workflow |
| `env-config-and-monorepo-dx` | 76 / 565 | `check_env_and_cycles.py` (AST+Regex, Y) | 0/0 | Useful 266L script; **0 triggers**; cycle check is Python-only (misses TS/JS circular imports!) | **IMPROVE-SCRIPT** — add JS/TS import-graph cycle detector using `graphlib.TopologicalSorter` + triggers |
| `git-archaeology-and-conflict-resolution` | 76 / 567 | `scan_conflict_markers.py` (Regex, Y) | 0/0 | Focused scope; **0 triggers**; overlaps lightly with `root-cause-debugger` on bisect | **MERGE-CANDIDATE** — evaluate merging `git bisect` forensics into `root-cause-debugger` and keeping standalone conflict/merge-intent resolution only if trigger eval shows distinct value |
| `numerical-stability-and-scientific-computing` | 54 / 655 | `audit_numerical_hazards.py` (AST, Y) | 0/0 | **AUD-01 live bug** (exits `0` on `P1` → `audit_project.py` exit `2`); **AUD-05** (`float32` var-name check, unshifted-exp false pos); hardcoded `python3 scripts/`; `finding_count` schema; **0 triggers**; thin on conditioning/ODE/unit proofs | **IMPROVE-SCRIPT** — track `dtype` assignments via simple AST env, fix P1 exit + JSON key + `<PY> <skill-dir>/`, add triggers; deepen with companion scientific solver skill (see [03](03-innovation-backlog.md)) |
| `performance-and-concurrency-laws` | 74 / 585 | `audit_perf_hazards.py` (AST+Regex, Y) | 0/0 | Good blocking-call AST checks; **0 triggers**; overlaps `profiling-and-benchmark-rigor` & `streaming-etl-and-memory-bounds` | **IMPROVE-SCRIPT** — expand to JS/TS event-loop blocking + N+1 loop-await detection; add triggers |
| `profiling-and-benchmark-rigor` | 76 / 486 | `compare_benchmarks.py` (JSON, **N**) | 1/1 | Good stats comparator, **bottom-3 shallowest refs (486W)**; misses Welch's t / Mann-Whitney U / bootstrap CI for regression claims, CPU pinning/governor drift | **DEEPEN** — add non-parametric bootstrap CI + Cliff's delta in `compare_benchmarks.py` + profiling-methodology refs (Linux `perf`/macOS Instruments/py-spy/pprof) |
| `regex-safety-and-bounded-parsing` | 53 / 882 | `audit_regex_and_parsing.py` (AST+Regex, Y) | 1/0 | Largest non-network script (479L); **AUD-01 P0-only exit bug** (latent exit `2` on P1-only target!); hardcoded `python3 scripts/`; `finding_count` schema | **IMPROVE-SCRIPT** — fix P1 exit code + JSON key + `<PY> <skill-dir>/`; add actual bounded-execution ReDoS probe test helper (star-height / ambiguity analyzer) |
| `root-cause-debugger` | 40 / 989 | *(None)* | 1/2 | Flagship skill, yet **40L body + no helper + `hard-14` saturated 3/3 on all arms!** | **DEEPEN** — add structured hypothesis-discrimination ledger + hard non-saturating multi-file/flaky-CI/log-correlation fixtures |
| `skill-authoring` | 58 / 324 | *(None)* | 1/2 | **Shallowest refs in repo (324W)**; hardcoded `python3 scripts/`; completion gate omits `version:` placeholder mechanics (scored 3.5/4 in Gate-B ablation for that exact nit!) | **DEEPEN** — integrate `skill-creator`-style eval loop, fix placeholder rule, add init/eval scaffolding pointers |
| `spec-grilling-and-safe-refactor` | 40 / 1,109 | *(None)* | 0/0 | **40L body + 0 triggers**; high-value decision protocol, lacks AST caller-graph/seam helper | **DEEPEN** — add optional stdlib Python caller/re-export/string-registration finder + hard refactor-seam fixtures + triggers |
| `state-machines-and-transition-invariants` | 77 / 591 | `audit_state_machines.py` (Regex, Y) | 1/0 | Great concept (dead-end/unreachable graph checks), **but regex-only** (`ast=0`) — brittle on real enum/transition tables; pair target for new Top-5 interleaving model checker | **IMPROVE-SCRIPT** — upgrade to AST transition-table extractor + `graphlib`/BFS reachability & terminal-state checks |
| `technical-review-and-adr-craft` | 76 / 526 | `audit_adrs.py` (Regex, Y) | 0/0 | Thin refs (526W); **0 triggers**; **false-positive in `trigger-opencode-40.json`** (`neg-20` routed here!); PR review overlaps `change-verification-gate` | **MERGE-CANDIDATE** — tighten `Do not use` boundary against PR verification, consider splitting ADR template vs folding review pushback into `change-verification-gate` |
| `using-skillbook` | 95 / 346 | *(None)* | 0/5 | Essential router, **1,367 words** (largest `SKILL.md`!), hand-maintained table duplicates README; **adv-02** conflict (eval expects `null` for multi-domain while router claims multi-domain!) | **REFRAME-OR-SPLIT** — auto-generate routing table from `catalog.json`, slim body <60L, fix `adv-02` label vs description boundary |
| `zero-slop` | 84 / 944 | `check_craft.py` (Regex, **N**) | 0/1 | Still mixes 4 unrelated surfaces (prose + code comments + UI tropes + commits); **0 positive triggers**; mostly style heuristics frontier models handle when asked concisely | **REFRAME-OR-SPLIT** — move out of `core` into optional `editorial` pack (or split code-stub/swallowed-exception checks into `behavioral-test` / `change-verification-gate` and retire prose buzzword regexes) |

---

## Summary of High-Priority Existing-Skill Fixes

1. **Immediate bug fixes (Phase 0):** 6 `P0`-only exit bugs (`AUD-01`), `api-and-schema-evolution/SKILL.md:34` contradiction (`AUD-04`), 7 hardcoded `python3 scripts/` paths (`AUD-09`), README omission of `audit_resilient.py` & `check_verification_evidence.py`.
2. **Highest-ROI script upgrades (Phase 2):** `diff_wire_contracts.py` (`$ref` resolution), `audit_resilient.py` (AST/scoped checks), `audit_crypto_usage.py` (AST gaps), `audit_numerical_hazards.py` (`dtype` tracking), `lint_migrations.py` (transaction/dialect awareness), `audit_state_machines.py` (AST graph extraction), `check_verification_evidence.py` (structured JSON manifest verification).
3. **Context-budget trims:** Evaluate moving `ux-writing-and-microcopy`, `web-data-viz-and-dashboards`, `incident-postmortem-and-runbooks`, and `zero-slop` into optional packs; evaluate merging `git-archaeology-and-conflict-resolution` bisect overlap and `technical-review-and-adr-craft` PR review overlap.
