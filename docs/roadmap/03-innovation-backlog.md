# 03 — Innovation Backlog: 18 Differentiated Specialist Skill Proposals

## Design Bar (Why These Beat Generic Skills)

Per **SkillsBench (2026)** `[EXTERNAL]` (+16.6 pp from curated procedural skills; −1.3 pp from self-generated skills) and Open Skillbook's own saturation data (`ABLATION_RESULTS.md`: 92.3% A0 baseline `[VERIFIED]`), **every proposal below must pass three gates:**

1. **Low-Baseline Gate:** Frontier LLMs reliably fail, hallucinate numbers, miss subtle invariants, or emit fragile fixes *without* the skill (`expected A0 baseline < 50%` `[HYPOTHESIS]`).
2. **Deterministic-Engine Gate:** Ships a pure Python 3.10+ stdlib solver, parser, verifier, or model checker — **not** just a checklist or prompt persona.
3. **Zero-Duplication Gate:** Does not repackage existing Open Skillbook skills, Vercel React rules, Anthropic document skills, or Trail of Bits CC-BY-SA text.

Scoring rubric (`/15`, 0–3 each): **Val** = cost of failure prevented · **Freq** = frequency · **Depth** = non-obviousness/low-A0 · **Uniq** = ecosystem scarcity · **Meas** = deterministic verifiability.

---

## Ranked Backlog (18 Proposals Across 8 Domains)

| Rank | Proposed Skill | Domain | Score (V/F/D/U/M = /15) | Priority | Target A0 → A2 Δ `[HYPOTHESIS]` |
| :---: | :--- | :--- | :---: | :---: | :---: |
| **1** | `isolation-and-interleaving-model-checker` | Distributed Systems / Concurrency | 3/3/3/3/3 = **15** | **Top 5 — P0** | ~25% → ~85% |
| **2** | `binary-protocol-and-pcap-forensics` | Reverse Engineering / Protocols | 3/2/3/3/3 = **14** | **Top 5 — P0** | ~20% → ~80% |
| **3** | `differential-security-and-supply-chain-forensics` | Security Research / Adversarial | 3/3/3/2/3 = **14** | **Top 5 — P0** | ~35% → ~80% |
| **4** | `eval-statistics-and-bias-calibration` | AI/LLM Evals / Experimental Rigor | 3/3/3/2/3 = **14** | **Top 5 — P0** | ~30% → ~85% |
| **5** | `differential-fuzzing-and-metamorphic-testing` | SWE / Adversarial Correctness | 3/2/3/3/3 = **14** | **Top 5 — P0** | ~25% → ~75% |
| 6 | `protocol-state-confusion-and-auth-proofs` | Security / Crypto Protocols | 3/2/3/3/2 = **13** | P1 | ~30% → ~75% |
| 7 | `lockfree-memory-ordering-and-deadlock-proofs` | Systems / Low-Level Concurrency | 3/2/3/3/2 = **13** | P1 | ~25% → ~70% |
| 8 | `ml-training-dynamics-and-silent-divergence` | AI/ML Internals / Debugging | 3/2/3/3/2 = **13** | P1 | ~30% → ~75% |
| 9 | `scientific-solver-verification-and-uq` | Scientific Computing / Numerics | 3/1/3/3/3 = **13** | P1 | ~20% → ~80% |
| 10 | `multi-agent-orchestration-and-failure-modes` | AI Agent Orchestration | 3/3/2/2/3 = **13** | P1 | ~35% → ~75% |
| 11 | `sql-planner-dialect-and-cost-forensics` | Databases / Performance | 3/3/2/2/3 = **13** | P1 | ~40% → ~80% |
| 12 | `k8s-rbac-graph-and-cloud-blast-radius` | Security / Cloud Infra | 3/2/2/3/3 = **13** | P1 | ~35% → ~85% |
| 13 | `unicode-bidi-normalization-and-parser-differentials` | Security / Parsing / i18n | 2/2/3/3/3 = **13** | P1 | ~25% → ~85% |
| 14 | `build-hermeticity-and-reproducibility-forensics` | Dev Tooling / Supply Chain | 2/2/3/3/3 = **13** | P2 | ~30% → ~75% |
| 15 | `distributed-trace-causal-critical-path` | Incident Investigation / Perf | 3/2/2/2/3 = **12** | P2 | ~40% → ~80% |
| 16 | `legacy-binary-and-abi-compat-audit` | Reverse Engineering / Legacy | 3/1/3/3/2 = **12** | P2 | ~25% → ~70% |
| 17 | `recurrence-calendar-and-temporal-algebra` | Underserved / Temporal Domain | 2/2/3/2/3 = **12** | P2 | ~30% → ~85% |
| 18 | `financial-model-and-amortization-auditor` | Underserved / FinTech / Spreadsheets | 3/1/3/2/3 = **12** | P2 | ~35% → ~85% |

*(Top 5 full technical designs live in [04-top-5-technical-designs.md](04-top-5-technical-designs.md). Below are concise specs for #6–#18 and summary cards for #1–#5.)*

---

## Summary Cards: Proposals #1–#5 (See [04](04-top-5-technical-designs.md) for Full Designs)

1. **`isolation-and-interleaving-model-checker`** — Solves write skew (`G2-item`), read skew (`G1c`), phantom reads, lost updates, InnoDB gap-lock deadlocks, and 3-actor crash/reorder races. Ships stdlib **DSG cycle detector + finite-state BFS interleaving checker**. Zero overlap with `resilient-backend-workflows` (design patterns) or `state-machines` (single-actor graph).
2. **`binary-protocol-and-pcap-forensics`** — Solves endianness/signedness/bitfield slicing bugs, protobuf zigzag vs unsigned varints, TLV framing, length-prefix desync, and CRC-16/32 parameter guessing from raw hex/`.pcap`/`.pcapng`. Ships pure-stdlib **packet/hex/entropy/CRC solver**.
3. **`differential-security-and-supply-chain-forensics`** — Solves PR-diff capability escalation (new egress, subprocess, dynamic import, removed auth check), cross-function Python/JS taint paths, lockfile integrity/typosquatting/install-hook attacks. Ships stdlib **diff capability analyzer + lockfile forensic checker** (reference-only vs ToB CC-BY-SA).
4. **`eval-statistics-and-bias-calibration`** — Solves underpowered A/B evals, fake `+5%` claims inside noise, `pass@k` vs `pass^k` confusion, judge position/verbosity/self-preference bias, uncalibrated rubrics, and n-gram contamination. Ships stdlib **exact McNemar, Wilson CI, bootstrap paired CI, Cohen's κ / Krippendorff's α, contamination checker**. Clearly separated from `llm-eval-and-structured-outputs` (which owns constrained decoding/schemas).
5. **`differential-fuzzing-and-metamorphic-testing`** — Solves oracle-free testing (search, compilers, parsers, serializers, rankers, ML pipelines), stateful model-based property testing, reference-implementation differential harnesses, and minimal counterexample shrinking. Ships stdlib **metamorphic runner + differential harness template + crash-corpus minimizer**.

---

## Detailed Backlog: Proposals #6–#18

### 6. `protocol-state-confusion-and-auth-proofs` (Security / Protocols)
- **Failure / Why LLMs fail:** LLMs know single-control rules (`use PKCE`, `pin alg`), yet fail multi-message *protocol state confusion*: OAuth2 authorization-server mix-up (missing `iss` verification, RFC 9207), cross-protocol replay (WebAuthn challenge reuse, missing origin/RP-ID hash check), TLS/Noise handshake downgrade/key-confirmation omission, SAML XML signature wrapping (XSW1–XSW8), and JWT `kid`/`jku`/`x5u` key-confusion chains.
- **Methodology & Edge Cases:** Build protocol actor FSM (Client/AS/RS/Attacker Dolev-Yao trace); check message freshness, sender binding, audience/issuer binding, signature-scope coverage (signed bytes == parsed bytes), and downgrade resilience.
- **Stdlib Tool:** `scripts/check_protocol_trace.py` — validates a JSON protocol-step model for missing `(nonce, sender, receiver, purpose, session_id)` bindings, replayable messages, and XML canonicalization parser-differential red flags.
- **Overlap:** Extends beyond `auth-session-and-rbac-architect` (web session/RBAC CRUD checks) into formal multi-party protocol traces.
- **Expected Δ:** ~30% → ~75% on injected XSW/mix-up/replay traces `[HYPOTHESIS]`.

### 7. `lockfree-memory-ordering-and-deadlock-proofs` (Systems / Low-Level Concurrency)
- **Failure / Why LLMs fail:** In C/C++/Rust/Go/Java, LLMs routinely downgrade `SeqCst`/`AcqRel` to `Relaxed` claiming "it's atomic", overlook ABA bugs in lock-free stacks/queues, miss release-sequence breaks, confuse Go's channel send-vs-close happens-before rules, or miss lock-inversion cycles across 3+ mutexes (`A→B→C→A`).
- **Methodology & Edge Cases:** Construct happens-before DAG (`po`, `sw`, `sb`, `hb`), classify every shared access (release/acquire pair, RMW, fence, non-atomic data race), verify ABA epochs/tagged pointers, and detect mutex-acquisition cycles + Go select/defer lock leaks.
- **Stdlib Tool:** `scripts/check_lock_graph.py` — extracts lock-order edges from JSON trace or Python/Rust/Go/C++ heuristic AST/scopes, runs Tarjan SCC cycle detection (`deadlock-cycle`) + detects `Relaxed` paired with non-atomic payload writes (`missing-release-acquire`).
- **Overlap:** Distinct from `performance-and-concurrency-laws` (high-level `async`/`await` blocking & fan-out).
- **Expected Δ:** ~25% → ~70% on litmus-test ordering & 3-lock inversion bugs `[HYPOTHESIS]`.

### 8. `ml-training-dynamics-and-silent-divergence` (AI/ML Internals)
- **Failure / Why LLMs fail:** Training runs "succeed" with decreasing loss while silently producing garbage due to shifted-label off-by-one masks, causal-mask inversion, `bf16` optimizer-state accumulation underflow, forgotten `model.train()`/`eval()` dropout/BatchNorm sync, DDP uneven-batch/gradient-scaling bugs (`loss.mean()` × `world_size` errors), train/val target leakage, or wrong RoPE/tokenizer pad-side interaction.
- **Methodology & Edge Cases:** 1-batch overfit probe, gradient-norm/activation-variance per-layer audit, finite-diff gradient check on custom backward, label-shift/padding-mask invariance verification, mixed-precision master-weight check, DDP effective-batch equivalence check.
- **Stdlib Tool:** `scripts/audit_training_logs.py` — analyzes CSV/JSONL training metrics for NaN onset, loss-spike ratio, gradient-norm clipping saturation, train/val divergence slope, and lr-warmup instability; plus static Python AST checks for PyTorch common silent-bug patterns (zero PyTorch import needed).
- **Overlap:** None — `numerical-stability` covers generic IEEE-754 formulas, not ML training loops or distributed grad sync.
- **Expected Δ:** ~30% → ~75% on injected PyTorch/HF silent-bug fixtures `[HYPOTHESIS]`.

### 9. `scientific-solver-verification-and-uq` (Scientific Computing)
- **Failure / Why LLMs fail:** LLMs pick Forward Euler for stiff ODEs (`y' = -1000y`), violate Courant-Friedrichs-Lewy (CFL) limits on PDEs, omit grid-refinement convergence order checks (Richardson extrapolation / Method of Manufactured Solutions), use non-symplectic integrators for long-horizon Hamiltonian systems (energy blows up), and confuse aleatoric vs epistemic uncertainty or unit dimensions (`Buckingham Π`).
- **Methodology & Edge Cases:** Stiffness ratio (`|λ_max|/|λ_min|`) → explicit vs implicit/BDF/Radau; CFL/Fourier number bounds; observed convergence order `p = log2((e_h - e_{h/2}) / (e_{h/2} - e_{h/4}))` vs theoretical order; conservation-law drift tracking; dimensional homogeneity matrix check.
- **Stdlib Tool:** `scripts/verify_convergence.py` — computes observed convergence order, Grid Convergence Index (GCI), CFL/diffusion stability numbers, stiffness ratios, and checks dimensional-exponent linear consistency (`[M, L, T, ...]`) via exact rational matrix arithmetic (`fractions.Fraction`).
- **Overlap:** Complements `numerical-stability-and-scientific-computing` (scalar formulas/RNG) with PDE/ODE solver verification and dimensional physics.
- **Expected Δ:** ~20% → ~80% on convergence-order/CFL/dimensional bugs `[HYPOTHESIS]`.

### 10. `multi-agent-orchestration-and-failure-modes` (AI Agent Orchestration)
- **Failure / Why LLMs fail:** Multi-agent graphs fail in ways single-agent design misses: supervisor-worker ping-pong cycles, **retry amplification** (`3^4 = 81×` token blowup across 4 nested layers!), silent shared-workspace write races between parallel subagents, non-idempotent checkpoint replay duplicating external tool calls, and fan-in truncation losing critical minority errors.
- **Methodology & Edge Cases:** DAG/cycle termination proof (strictly decreasing Lyapunov bound / hop TTL), end-to-end retry-budget multiplication (`∏ r_i ≤ B`), file/resource write-ownership partitioning, saga compensation for partial parallel failure, structured handoff schema with error-preservation invariants.
- **Stdlib Tool:** `scripts/audit_agent_graph.py` — ingests agent workflow JSON/YAML/Python graph specs, computes cycle SCCs, worst-case retry/fan-out token amplification factor, overlapping mutable resource scopes across parallel branches, and missing timeout/termination bounds.
- **Overlap:** Distinct from `agent-context-and-tool-design` (single-agent tool schema & compaction).
- **Expected Δ:** ~35% → ~75% on multi-agent graph failure fixtures `[HYPOTHESIS]`.

### 11. `sql-planner-dialect-and-cost-forensics` (Databases / Performance)
- **Failure / Why LLMs fail:** Given an actual `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)` plan, LLMs gloss over row-estimate miscalibration (`rows=1` vs `actual=400,000`), misread nested-loop multiplication, ignore `buffers shared read` vs `hit` / temp-file `Sort Method: external merge`, suggest composite indexes in the wrong column order (equality before range, selectivity vs covering `INCLUDE`), or propose Postgres syntax (`FILTER`, `DISTINCT ON`, `CONCURRENTLY`) on MySQL/SQLite.
- **Methodology & Edge Cases:** Parse real JSON plan trees; locate worst `max(actual_rows / est_rows, est_rows / actual_rows)` misestimation node, highest exclusive self-time node, temp-disk spills, and heap-fetch-heavy Index-Only Scans (stale visibility map / autovacuum lag); apply ESR (Equality → Sort → Range) index derivation + dialect-verified rewrites.
- **Stdlib Tool:** `scripts/analyze_explain_plan.py` — parses PostgreSQL `EXPLAIN (FORMAT JSON)` and SQLite `EXPLAIN QUERY PLAN` output, calculates per-node exclusive time, cardinality error factor, disk spills, and recommends concrete ESR index candidates. (Pure stdlib `json` + `sqlite3` dry-run on synthetic schemas when authorized!)
- **Overlap:** Distinct from `database-and-migration-safety` (DDL lock hazards & expand-contract migrations).
- **Expected Δ:** ~40% → ~80% on real 100-line JSON query plans `[HYPOTHESIS]`.

### 12. `k8s-rbac-graph-and-cloud-blast-radius` (Security / Cloud Infra)
- **Failure / Why LLMs fail:** Static line-by-line YAML audits miss **multi-hop privilege escalation** in Kubernetes RBAC (`impersonate`, `bind`, `escalate`, `pods/exec`, `secrets` read + `serviceaccount` token creation, `daemonset` create → host mount!) and AWS IAM (`iam:PassRole` + `lambda:CreateFunction`, `sts:AssumeRole` trust-policy wildcards, `iam:PutRolePolicy`).
- **Methodology & Edge Cases:** Build directed authorization reachability graph `(principal → verb/action → resource → yielded identity)`; run BFS/Dijkstra from unprivileged/CI identities to `cluster-admin` / `AdministratorAccess` targets; compute minimal edge-cut remediation.
- **Stdlib Tool:** `scripts/trace_rbac_escalation.py` — parses K8s RBAC manifests (via stdlib YAML subset/JSON) and AWS IAM policy JSON, outputs shortest escalation chains with exact resource/binding citations.
- **Overlap:** Distinct from `iac-and-kubernetes-hardening` (single-resource lint: `privileged: true`, `:latest`, `gp2`).
- **Expected Δ:** ~35% → ~85% on 2- and 3-hop IAM/RBAC escalation graphs `[HYPOTHESIS]`.

### 13. `unicode-bidi-normalization-and-parser-differentials` (Security / Parsing / i18n)
- **Failure / Why LLMs fail:** LLMs ignore **Trojan Source** bidi override controls (`U+202A`–`U+202E`, `U+2066`–`U+2069`), NFKC/NFKD homoglyph & case-folding collisions (Turkish `İ`/`ı`, German `ß`/`SS`, Kelvin `K`), **validator-vs-consumer parser differentials** (duplicate JSON keys first-wins vs last-wins, HTTP CL.TE/TE.CL framing ambiguity, URL `\` vs `/` vs userinfo `@` mismatches, UTF-8 overlong/surrogate handling).
- **Methodology & Edge Cases:** Canonicalize before validation (validate the *exact* bytes/AST the sink consumes — never validate pre-normalized input); enforce RFC 8259 duplicate-key rejection; scan for invisible/bidi/confusable codepoints (`unicodedata` stdlib!).
- **Stdlib Tool:** `scripts/audit_unicode_and_json_diffs.py` — pure-stdlib `unicodedata` + custom JSON duplicate-key/comment/trailing-comma detector + URL parser differential tester (checking Python `urllib` quirks & userinfo/backslash confusion).
- **Overlap:** Extends far beyond `regex-safety-and-bounded-parsing` (ReDoS/YAML safe_load/XML bombs) into encoding & dual-parser exploits.
- **Expected Δ:** ~25% → ~85% on Trojan Source, case-fold auth bypass, and duplicate-key JSON fixtures `[HYPOTHESIS]`.

### 14. `build-hermeticity-and-reproducibility-forensics` (Dev Tooling)
- **Failure / Why LLMs fail:** Builds drift silently because of embedded timestamps (`__DATE__`, zip mtimes, gzip header MTIME), unsorted filesystem/dict ordering, leaked `HOME`/`PATH`/`LC_ALL`/`TZ` env vars, network fetches during build, floating base digests, or host CPU-flag detection (`-march=native`).
- **Methodology & Edge Cases:** Rebuild-twice-and-diff protocol (varying `TZ`, `LC_ALL`, build dir path, timestamp via `SOURCE_DATE_EPOCH`, parallel `-j1` vs `-jN`); classify every byte diff (tar/zip/ar/ELF/wheel/JS bundle); apply deterministic fixes (`SOURCE_DATE_EPOCH`, sorted manifests, `--prefix-map`, offline lock caches).
- **Stdlib Tool:** `scripts/diff_build_artifacts.py` — compares two builds (dirs, `.tar`, `.zip`, `.whl`), strips known container metadata headers to isolate semantic vs timestamp/order drift, checks `SOURCE_DATE_EPOCH` compliance & non-hermetic env usage.
- **Overlap:** Distinct from `dependency-and-build-hygiene` (semver ranges/dev-vs-prod deps).
- **Expected Δ:** ~30% → ~75% on non-reproducible wheel/tar/Dockerfile fixtures `[HYPOTHESIS]`.

### 15. `distributed-trace-causal-critical-path` (Incident Investigation / Perf)
- **Failure / Why LLMs fail:** Given OpenTelemetry/Jaeger trace exports, LLMs sum child span durations (double-counting parallel spans!), blame the *longest* span even when it ran off the critical path, ignore queueing delay between parent-start and child-start (`self-gap`), miss clock-skew negative durations across hosts, or misdiagnose retry amplification as downstream slowness.
- **Methodology & Edge Cases:** Reconstruct critical path (backward from root end-time following last-finishing blocking span, accounting for async/fire-and-forget links); detect clock skew (`child.start < parent.start`); decompose total latency into `self_work + sync_wait + queue_gap + retry_overhead`; compare baseline vs incident trace cohorts.
- **Stdlib Tool:** `scripts/analyze_otel_traces.py` — parses OTel/Jaeger JSON traces, detects clock skew, computes exact critical-path attribution & exclusive self-time per service/operation, flags fan-out N+1 waterfalls and retry storms.
- **Overlap:** Distinct from `observability-and-slo-engineering` (instrumentation setup, redaction, cardinality).
- **Expected Δ:** ~40% → ~80% on multi-service parallel+retry JSON traces `[HYPOTHESIS]`.

### 16. `legacy-binary-and-abi-compat-audit` (Reverse Engineering / Legacy)
- **Failure / Why LLMs fail:** LLMs break C/C++/Rust/FFI/shared-library upgrades by reordering struct fields (silent ABI break), changing `enum` underlying width, altering calling conventions or C++ name mangling/vtable slots, mismatching `malloc`/`free` allocators across DLL boundaries, or misreading ELF/Mach-O/PE symbol-versioning & `RPATH`/`RUNPATH`/`LC_RPATH`.
- **Methodology & Edge Cases:** Parse ELF/Mach-O headers or ABI dumps (`nm`/`readelf`/`otool` output when present, pure-stdlib ELF64/Mach-O header reader fallback!), compute struct field offsets/padding under LP64 vs LLP64 (Windows 64-bit `long` = 32-bit!), check symbol visibility & `SONAME`/version scripts.
- **Stdlib Tool:** `scripts/audit_abi_layout.py` — pure-stdlib C-struct LP64 vs LLP64 offset/padding/ABI-diff calculator + ELF64/PE basic header & import/export diff parser (graceful fallback to `nm`/`readelf` text when present).
- **Overlap:** Distinct from `api-and-schema-evolution` (JSON/OpenAPI/Protobuf HTTP wire contracts).
- **Expected Δ:** ~25% → ~70% on LP64/LLP64 struct diff & vtable/symbol-removal tasks `[HYPOTHESIS]`.

### 17. `recurrence-calendar-and-temporal-algebra` (Underserved Domain)
- **Failure / Why LLMs fail:** LLMs consistently bungle RFC 5545 `RRULE` edge cases: monthly billing on Jan 31 (Feb 28/29 clamp vs skip vs Mar 3 drift!), DST **spring-forward nonexistent wall times** (`02:30` local), DST **fall-back ambiguous repeated wall times** (`01:30` fold=0 vs fold=1), leap-second/proleptic-Gregorian transitions, business-day holiday roll (`Modified Following` vs `Following`), and overlapping interval-set algebra (gaps, double-bookings, half-open `[start, end)` vs closed bugs).
- **Methodology & Edge Cases:** Always use half-open `[start, end)` intervals; explicit DST fold/gap resolution policy (`shift-forward`, `skip`, `run-once-first`, `run-once-second`); exact month-end anchor preservation (`original_day=31`, never `+= 1 month` iteratively!); `zoneinfo` stdlib verification across full multi-year DST boundaries.
- **Stdlib Tool:** `scripts/verify_temporal_rules.py` — uses Python 3.10+ stdlib `zoneinfo` + `datetime` to simulate recurrence rules over 4-year leap+DST spans, flagging silent drift, nonexistent/ambiguous timestamps, and interval overlap/gap violations.
- **Overlap:** Goes dramatically deeper than `data-correctness-and-invariants` (which has 1 rule: "store `(wall_time, IANA)`").
- **Expected Δ:** ~30% → ~85% on DST fold/gap & Jan-31 billing fixtures `[HYPOTHESIS]`.

### 18. `financial-model-and-amortization-auditor` (Underserved Domain — FinTech / Exact Math)
- **Failure / Why LLMs fail:** In loan/lease/bond/subscription math, LLMs confuse nominal APR vs effective APY, `ACT/360` vs `ACT/365F` vs `30E/360` day-count conventions, XIRR non-convergence/multiple-IRR sign flips, penny-allocation remainders (`$100 / 3` — Hamilton/largest-remainder vs banker's rounding), amortization balloon rounding drift on the final payment, and tax-inclusive vs tax-exclusive VAT breakdown.
- **Methodology & Edge Cases:** Exact `decimal.Decimal` arithmetic with explicit rounding mode (`ROUND_HALF_EVEN` vs `ROUND_HALF_UP`) + residual-reconciliation assertion (`sum(parts) == total` exactly); exact day-count implementations; bisection+Newton XIRR solver with sign-change warning (Descartes' rule); conservation-of-value audit across cashflow rows.
- **Stdlib Tool:** `scripts/audit_financial_math.py` — pure-stdlib `Decimal` amortization/day-count/XIRR/largest-remainder-allocator verifier checking reconciliation residuals, schedule sign flips, and formula parity against supplied JSON/CSV schedules.
- **Overlap:** Distinct from `payments-ledger-and-billing-safety` (Stripe webhook idempotency, server-authoritative pricing, integer cents).
- **Expected Δ:** ~35% → ~85% on multi-convention day-count & penny-reconciliation schedules `[HYPOTHESIS]`.

---

## Explicitly Rejected Generic Ideas (Deliberately Excluded)

| Rejected Idea | Reason Rejected |
| :--- | :--- |
| "Principal Architect / Staff Engineer" persona skill | Zero procedural depth; pure prompting wrapper; frontier models already adopt tone without measurable delta. |
| "SOLID / Clean Code / Design Patterns" checklist | Classic training-data saturation (A0 ≈ 95%+); increases context waste with negative ROI. |
| "React / Next.js Best Practices" clone | Already deeply covered by MIT `vercel-labs/agent-skills` (70 rules); Uniqueness = 0 — link, don't copy. |
| "PDF / DOCX / PPTX / XLSX Generator" clone | Covered by Apache-2.0 `anthropics/skills`; outside engineering-verifier niche. |
| "Prompt Engineering Tips" / "Chain-of-Thought" skill | Generic prompting repackaging; degrades or adds zero delta on modern reasoning models. |
| "General Code Reviewer" / "PR Summarizer" | Overlaps `change-verification-gate` & `technical-review-and-adr-craft`; no deterministic edge. |
| "Git Commands Cheat Sheet" / "Docker 101" | Documentation repackaging; zero edge-case moat. |
| "AI Safety Policy / Ethics Checklist" | Unmeasurable prose checklist; not an executable specialist verifier. |
| "REST API Design 101" | Covered by `api-and-schema-evolution` + high A0 baseline. |
| "Microservices vs Monolith" guide | Opinion/essay prose with no deterministic oracle. |
