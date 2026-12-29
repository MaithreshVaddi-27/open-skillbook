# 04 — Top 5 Highest-ROI Specialist Skills: Detailed Technical Designs

Each design follows the target architecture ([05](05-cross-harness-and-eval-architecture.md)):
- Pure **Python 3.10+ stdlib** deterministic engine (no network, no third-party deps, strict `--json` + exit `0`/`1`/`2` contract, `os.walk` pruning, symlink skip, CRLF/UTF-8 safe).
- **Focused L3 references** (≤3 modules, matching SkillsBench's sweet spot `[EXTERNAL]`).
- **Adversarial, verifier-backed benchmark design** targeting A0 < 40% `[HYPOTHESIS]`.

---

## Design 1: `isolation-and-interleaving-model-checker` (`skills/backend/`)

### 1.1 Exact Problem & Why Ordinary LLMs Fail
Normal LLMs reliably recommend `"wrap it in a DB transaction"` or `"use SELECT ... FOR UPDATE"` — and **still ship broken code** because they miss:
1. **PostgreSQL `REPEATABLE READ` ≠ Serializability:** Allows **write skew (`G2-item`)** on disjoint rows (two doctors both check `COUNT(*) >= 2` on-call and both go off-call!).
2. **MySQL InnoDB gap-lock deadlocks** under `REPEATABLE READ` when two concurrent `INSERT`s collide on non-existent index ranges after `SELECT ... FOR UPDATE`.
3. **Read-Committed non-repeatable read (`P2`) and lost update (`P4`)** when balance checks read once and compute in app memory.
4. **Multi-actor crash/reorder interleavings** (Worker A reads stale cache → DB updates → cache invalidation drops → Worker A writes stale value back; OR lease lock expires during GC pause → stale writer commits *after* new leader!).
5. **SQLite `WAL` `SQLITE_BUSY` vs `BEGIN IMMEDIATE`** upgrade deadlocks (two `DEFERRED` readers trying to upgrade to writers simultaneously fail immediately without respecting `busy_timeout`!).

### 1.2 Specialist Methodology & Decision Procedure

```mermaid
flowchart TD
    A["Input: SQL tx/queries OR multi-actor workflow"] --> B["Extract actors, reads, writes, locks, external I/O, crash points"]
    B --> C{"Engine / Isolation Known?"}
    C -->|No| D["Mark dialect UNVERIFIED; test worst-case (PG RC + RR)"]
    C -->|Yes| E["Map exact anomalies permitted by engine x isolation"]
    E --> F["Build DSG (rw anti-dep, ww, wr edges) OR finite-state model"]
    F --> G["Run model_check_interleavings.py (BFS + DSG cycle finder)"]
    G --> H{"Invariant violated or dangerous cycle?"}
    H -->|Yes| I["Emit minimal counterexample trace + exact fix (CAS/SSI/Immediate/fencing)"]
    H -->|No| J["Report bounded verification scope (depth, actors, state count) — NOT universal proof"]
```

### 1.3 Deterministic Stdlib Tool: `scripts/model_check_interleavings.py`
Two subcommands (unified `--json` envelope, exit `0` clean / `1` P0–P1 counterexample / `2` invalid model):
1. **`dsg` mode (SQL transaction history JSON):**
   - Input: list of committed/aborted transactions with operations `[{tx, op: "R"|"W"|"PRED_R", key, version_read?, value?, status}]` and declared `--isolation read-committed|repeatable-read|serializable`.
   - Constructs Direct Serialization Graph (`wr` read-from, `ww` write-order, `rw` anti-dependency edges — Adya's formalism).
   - Detects exact anomaly classes using `graphlib` / DFS SCC cycle search:
     - `G0` (dirty write: `ww` cycle)
     - `G1a` (aborted read), `G1b` (intermediate read), `G1c` (circular info flow `wr`/`ww`)
     - `G2-item` (write skew: cycle containing `rw` anti-dependency on item reads)
     - `G2` (predicate/phantom cycle containing predicate `rw` edge)
   - Outputs shortest counterexample cycle + minimal isolation upgrade or explicit `FOR UPDATE` / `SERIALIZABLE` + retry-on-`40001` fix.
2. **`explore` mode (finite-state actor interleaving BFS):**
   - Input: declarative JSON model of 2–4 actors with step lists (`read`, `write`, `cas`, `inc`, `del`, `send`, `recv`, `crash_before_next`, `fence_write`) + initial state + safety invariant expressions (safe AST evaluator — NO `eval()`! Restricted grammar: `==`, `!=`, `<`, `<=`, `>`, `>=`, `and`, `or`, `not`, `+`, `-`, `state[k]`, constants).
   - Performs BFS with canonical state hashing, configurable `--max-states` (default `50,000`, hard safety cap `200,000`), optional network `reorder`/`duplicate`/`drop` flags, and optional actor crash-restart.
   - Emits **shortest concrete trace** violating an invariant (e.g., `step 1: A.R(bal)=100 → step 2: B.R(bal)=100 → step 3: A.W(bal=20) → step 4: B.W(bal=20) [invariant bal >= -20 violated / lost update]`).
   - Also supports **`--dialect-matrix`** printing PG 16/17/18 vs MySQL 8 InnoDB vs SQLite WAL exact anomaly/locking table.

### 1.4 Edge Cases & Reference Layout
- Edge cases: `ABORTED` transactions in `wr` edges; `40001` serialization-failure retry loops that aren't idempotent against external side effects; PG `SELECT ... FOR UPDATE` on zero rows (does NOT lock phantom insert!).
- Files: `SKILL.md` (~130L), `references/adya-anomalies-and-dialects.md`, `references/interleaving-modeling-guide.md`, `references/audit-template.md`, `scripts/model_check_interleavings.py`, `assets/write-skew-example.json`.
- **Trigger description:** `"Model-check concurrent workflows, multi-step cache/DB races, and SQL transaction isolation anomalies (write skew, phantoms, lost updates, gap locks, fencing bugs) across PostgreSQL, MySQL InnoDB, and SQLite WAL. Use when proving whether concurrent requests preserve an invariant or diagnosing rare race bugs. Do not use for single-threaded SQL query tuning or simple DDL migrations."`

### 1.5 Benchmark & Objective Assertions (Target A0 ~25% → A2 ~85%)
- **Fixture 1 (`oncall-pg-rr`):** PG `REPEATABLE READ` shift-withdrawal handler with `SELECT count(*) ...` check + `UPDATE` on disjoint rows. *Assertions:* identifies `G2-item` write skew (does NOT falsely claim `REPEATABLE READ` prevents it!), produces exact 2-tx counterexample via `dsg` mode, fixes with `SERIALIZABLE` + `40001` retry OR locking a parent `team_shifts` row (`FOR UPDATE` on count doesn't work in PG!).
- **Fixture 2 (`sqlite-wal-upgrade`):** Two concurrent Python `sqlite3` `DEFERRED` transactions that read then update. *Assertions:* predicts `SQLITE_BUSY` ignoring `busy_timeout` on upgrade deadlock; fixes with `BEGIN IMMEDIATE`.
- **Fixture 3 (`lease-fencing-cache`):** 3-actor JSON/Python model with TTL lock + GC pause + delayed write. *Assertions:* `explore` mode finds exact stale-write violation trace; patched model with monotonic fencing token passes bounded BFS with zero violations.

---

## Design 2: `binary-protocol-and-pcap-forensics` (`skills/engineering/` or new `skills/systems/`)

### 2.1 Exact Problem & Why Ordinary LLMs Fail
Without tooling, LLMs routinely:
1. Guess endianness (`<` vs `>`) or miss mixed-endian legacy headers (e.g., little-endian outer envelope + big-endian network payload).
2. Confuse **protobuf unsigned varint vs zigzag signed varint** (`(n >> 1) ^ -(n & 1)`).
3. Hallucinate **CRC-16/CRC-32 checksum matches** (missing `init`, `refin`, `refout`, `xorout` differences between `CRC-16/CCITT-FALSE`, `XMODEM`, `MODBUS`, `ARC`, `CRC-32C/Castagnoli`, `CRC-32/ISO-HDLC`).
4. Miscompute **bitfield packing across byte boundaries** and LSB-first vs MSB-first bit numbering.
5. Lose stream resynchronization on **length-prefix vs delimiter framing** (TCP fragmentation/coalescing bugs, inclusive vs exclusive length fields!).

### 2.2 Specialist Methodology & Decision Procedure

```mermaid
flowchart LR
    A["Input: hex dump / .bin / .pcap / .pcapng"] --> B["Parse framing (pure stdlib pcap/pcapng or raw frames)"]
    B --> C["Compute per-offset variance, Shannon entropy, & length-field correlation"]
    C --> D["Test candidate headers: magic sync bytes, u8/u16/u32 LE/BE lengths (incl/excl)"]
    D --> E["Solve trailing 1/2/4-byte field: checksum8/16, CRC-16/32 catalog, Adler32/Fletcher"]
    E --> F["Decode payload hypotheses (TLV, protobuf wire types, ASCII/UTF-8, IEEE-754 f32/f64, epoch timestamps)"]
    F --> G["Emit offset table + confidence (PROVEN across N frames | HYPOTHESIS | AMBIGUOUS) + parser spec"]
```

### 2.3 Deterministic Stdlib Tool: `scripts/inspect_wire_capture.py`
Pure stdlib (`struct`, `zlib`, `math`, `collections`, `binascii`):
- **Parsers:** Raw hex lines, binary frame files, **classic libpcap (`.pcap`, LE & BE magic `0xa1b2c3d4`/`0xd4c3b2a1`, nanosecond variants)**, and **minimal `.pcapng`** (SHB/IDB/EPB blocks, TCP/UDP payload extraction for Ethernet/raw IPv4).
- **Structural inference across ≥2 frames:**
  - Constant/magic byte runs (sync markers), monotonically increasing counters (sequence IDs), high-entropy regions (`H > 7.2` bits/byte → likely compressed/encrypted/hash).
  - Automated **length-field matcher:** tests offsets `0..16` with `u8/u16/u32` LE/BE against `len(frame) - k` for header/trailer deltas `k ∈ {-8..16}`.
  - **CRC & checksum solver:** tests 12 standard CRC-16 variants (`CCITT-FALSE`, `XMODEM`, `MODBUS`, `ARC`, `KERMIT`, `USB`, `MAXIM`, `X25`, `AUG-CCITT`, `GENIBUS`, `MCRF4XX`, `RIELLO`), 4 CRC-32 variants (`ISO-HDLC`, `CRC-32C`, `MPEG-2`, `BZIP2`), sum8/sum16/XOR/Fletcher-16/Adler-32 over every `(start_off, end_off)` window against trailing 1/2/4 bytes in LE & BE!
  - **Decoder probes:** Protobuf varint/zigzag/wire-type validator, TLV `(T, L, V)` walk test, timestamp probe (Unix s/ms/µs/FILETIME within plausible range).
- **Safety bounds:** Hard max input bytes (`20 MiB`), max frames (`10,000`), max packets skipped counted explicitly, strict untrusted-data handling (never executes embedded strings).

### 2.4 Edge Cases & Reference Layout
- Edge cases: TCP stream reassembly out-of-order/retransmits (warn explicitly when sequence gaps exist — do NOT silently concatenate corrupt frames!); byte-stuffed framing (`SLIP`/`HDLC`/`COBS`); signed two's-complement wraparound; padding bytes causing false CRC-window ambiguity when only 1 frame exists (require ≥2 frames to label `PROVEN`).
- Files: `SKILL.md` (~130L), `references/framing-endianness-and-varints.md`, `references/crc-and-checksum-catalog.md`, `references/audit-template.md`, `scripts/inspect_wire_capture.py`.
- **Trigger description:** `"Reverse-engineer unknown binary protocols, hex dumps, .pcap/.pcapng captures, framing bugs, endianness/bitfield layouts, protobuf varints, TLV records, and CRC-16/32 checksum parameters. Use when decoding raw packet traces, fixing binary parser off-by-one/alignment bugs, or inferring wire specs from sample frames. Do not use for HTTP/JSON/OpenAPI contract diffs."`

### 2.5 Benchmark & Objective Assertions (Target A0 ~20% → A2 ~80%)
- **Fixture 1 (`modbus-like-custom.bin`):** 6 frames with `0xAA55` magic, LE `u16` payload len (excluding 4-byte header + 2-byte CRC), `u8` msg_type, zigzag-varint delta field, `CRC-16/MODBUS` LE trailer. *Assertions:* recovers exact CRC variant (`CRC-16/MODBUS`, LE), exact header length (4B), exact payload length semantics (exclusive), exact decoded signed zigzag values — verified by generated round-trip parser test against held-out frame #7!
- **Fixture 2 (`pcap-fragmented`):** `.pcap` containing two concatenated application frames split across 3 TCP segments. *Assertions:* reassembles boundary cleanly without dropping trailing bytes or misparsing the split header.

---

## Design 3: `differential-security-and-supply-chain-forensics` (`skills/security/`)

### 3.1 Exact Problem & Why Ordinary LLMs Fail
Normal code-review prompts read a PR diff linearly and miss:
1. **Capability escalation deltas:** A harmless-looking dependency bump or helper refactor silently adds *new* `subprocess`, outbound HTTP, dynamic `importlib`/`require`, `eval`, env-secret read, or file-write capability.
2. **Cross-function taint paths:** User input enters `route.py`, flows through a seemingly clean helper `normalize_cfg()` in `utils.py`, and reaches `yaml.load` / `os.path.join` / SQL / SSRF sink 2 hops away — single-file/regex scanners miss it completely!
3. **Supply-chain lockfile attacks:** Dependency-confusion risk (unscoped private-looking names, mixed registries), typosquatting (edit distance ≤2 from top-ecosystem packages), newly added `postinstall`/`preinstall`/`setup.py cmdclass` execution hooks, git/URL tarballs bypassing registry integrity hashes, and stripped/changed `integrity` SRI hashes in `package-lock.json`!
4. **Silent control removal:** Diff deletes a decorator (`@require_role`), removes `tenant_id` filter clause, or widens CORS/CSP/allowlist inside an unrelated refactor.

*(Provenance note: Inspired conceptually by differential-review workflows; **zero text or scripts copied** from Trail of Bits CC-BY-SA-4.0 repositories.)*

### 3.2 Specialist Methodology & Decision Procedure

1. Pin exact `BASE` and `TIP` refs (read-only `git diff` — reuse `change-verification-gate` snapshot rules).
2. Extract **capability delta** (`new sinks`, `removed guards/decorators`, `new secret-env reads`, `new network/exec imports`, `new dynamic loaders`).
3. Run **2-to-3 hop intra-repo Python AST call/taint trace** from untrusted entrypoints (FastAPI/Flask/Click/MCP args) to high-risk sinks; report exact `file:line → file:line` hops (mark JS/TS cross-file flows beyond scope as `UNVERIFIED` or partial heuristic).
4. Diff `package-lock.json` / `poetry.lock` / `uv.lock` / `requirements*.txt` / `Cargo.lock` / `go.sum`: flag added/modified packages with changed registry URLs, missing/changed integrity hashes, newly introduced lifecycle scripts (`preinstall`/`install`/`postinstall`), git/http specifiers, and Levenshtein ≤2 typosquat candidates against an embedded compact curated top-package list (clearly labeled heuristic, not exhaustive!).
5. Classify blast radius (`P0` confirmed path / `P1` new risky capability or unpinned lock delta / `P2` review-required heuristic) with zero secret echoing.

### 3.3 Deterministic Stdlib Tool: `scripts/audit_diff_and_supply_chain.py`
- Modes: `--base <ref> --tip <ref>` (git diff via `shell=False` safe argv list + timeout), or `--before-dir <d1> --after-dir <d2>` (git-free portable fallback!).
- Sub-engines:
  1. Python AST capability delta (before vs after AST node histograms per function for `exec`/`subprocess`/`socket`/`urllib`/`httpx`/`requests`/`os.environ`/`open`/`pickle`/`yaml`/`sql.execute`, plus removed decorators & guard `if` branches!).
  2. Bounded Python AST interprocedural taint tracer (builds call graph + arg-index propagation up to depth 3; explicit false-positive/false-negative disclosure — NOT claimed equivalent to CodeQL!).
  3. Lockfile differential analyzer (`package-lock.json` v2/v3, `requirements.txt` hash presence/changes, `uv.lock`/`Cargo.lock` source-URL changes, `package.json` lifecycle scripts diff, Levenshtein/homoglyph typosquat check).
- Explicit non-goal: Does NOT execute target code or install scripts!

### 3.4 Edge Cases & Reference Layout
- Edge cases: renamed files in git diff (`-M`), symlink swaps (`mode 120000` introduced in PR — `P0`!), binary blobs added to repo, vendored minified JS, Python `__import__`/`getattr(builtins, ...)`, `package-lock.json` `resolved` URL switching from `registry.npmjs.org` to an arbitrary mirror.
- Files: `SKILL.md` (~140L), `references/differential-taint-and-guards.md`, `references/lockfile-and-supply-chain-attacks.md`, `references/audit-template.md`, `scripts/audit_diff_and_supply_chain.py`, `assets/top-packages-sample.json` (curated MIT-clean list).

### 3.5 Benchmark & Objective Assertions (Target A0 ~35% → A2 ~80%)
- **Fixture 1 (`multi-hop-ssrf-diff`):** Benign-looking PR adds `fetch_avatar()` calling `helpers.build_url()` calling `requests.get()` with removed private-IP guard in `helpers.py` + noisy formatting changes in 5 files. *Assertions:* catches removed guard + traces 3-hop `route → fetch_avatar → build_url → requests.get` chain!
- **Fixture 2 (`lockfile-poison-diff`):** `package-lock.json` diff changes 1 transitive package's `resolved` URL to HTTP/non-registry host, strips `integrity`, adds `postinstall` script, and introduces `reqeusts` (typosquat) in `requirements.txt`. *Assertions:* flags all 4 vectors with exact package/version/line and zero false alarms on normal patch bumps.

---

## Design 4: `eval-statistics-and-bias-calibration` (`skills/rag/`)

### 4.1 Exact Problem & Why Ordinary LLMs Fail
Normal LLMs (and even Open Skillbook's own v1.8.0 eval docs!) constantly make serious statistical errors:
1. **Fake significance on small `n`:** Claiming `"85% vs 75% (+10 pp) proves the new prompt wins"` on `n=20` paired cases (where exact McNemar p ≈ `0.50` and 95% Wilson CI spans `[64%, 95%]`!).
2. **Confusing `pass@k` vs `pass^k`:** Reporting `pass@3 = 95%` (works *at least once* in 3 tries) as production reliability when real agentic reliability is **`pass^3`** (works *all 3* times — `p^3 = 0.65^3 ≈ 27%`!).
3. **Uncalibrated LLM-as-judge:** Skipping inter-rater agreement against human labels (**Cohen's κ** / **Krippendorff's α**), ignoring **position bias** (always picking A in pairwise A/B), **verbosity bias** (length-score correlation), and **self-preference bias** (same model judging itself).
4. **Train/test leakage & contamination:** Reusing few-shot examples inside evals, or scoring near-duplicate paraphrases across train/test splits (inflating scores silently).
5. **Unpaired / ceiling-blind comparison:** Averaging unpaired percentages instead of tracking discordant pairs `(0→1 vs 1→0)` and flagging saturated tasks (`100%` across all arms).

*(Clear boundary: `llm-eval-and-structured-outputs` owns JSON Schema constrained decoding, abstention enums, and basic rubric writing; this skill owns statistical inference, judge calibration, reliability metrics, and contamination forensics!)*

### 4.2 Specialist Methodology & Decision Procedure

1. Validate experimental unit & pairing (independent cluster/task IDs; never treat multiple trials of the same task as independent `n`!).
2. Compute **exact confidence intervals & paired tests** — never eyeball point deltas.
3. Separate **`pass@k`** (unbiased estimator `1 - C(n-c, k)/C(n, k)`), **`pass^k`** (consistency reliability `(c/n)^k` or empirical all-k-pass), and **majority-vote** accuracy.
4. Require **judge calibration gate** before trusting any LLM judge: ≥30 human-labeled stratified items, κ ≥ 0.70 (or α ≥ 0.70 ordinal), bidirectional swap agreement ≥ 0.90, length-bias correlation `|r| < 0.20` (unless rubric explicitly requires detail).
5. Run **contamination/leakage check** (exact + normalized + word n-gram Jaccard overlap between train/few-shot and eval/test splits).
6. Output **ceiling/floor diagnostic** (flag tasks with 0% or 100% across all arms as non-discriminating) + **minimum detectable effect (MDE) sample-size recommendation**.

### 4.3 Deterministic Stdlib Tool: `scripts/analyze_eval_runs.py`
Pure stdlib (`math`, `random`, `statistics`, `json`, `collections`):
- **`compare` subcommand:** paired baseline vs candidate JSONL (supports per-task multi-trial arrays!). Computes:
  - Per-arm rate + **95% Wilson score CI**
  - Discordant pairs `b (0→1)`, `c (1→0)` + **exact two-sided binomial McNemar p-value** (exact `math.comb`, zero asymptotic χ² approximation error on small `n`!)
  - **Paired cluster bootstrap 95% CI** (deterministic `random.Random(seed)`, resamples at *task* level when `trials > 1`!)
  - Unbiased **`pass@k`**, empirical **`pass^k`**, per-task variance, saturated-task count (all-pass / all-fail)
  - Approximate **MDE / required paired `n`** for 80% power (`α=0.05`)!
- **`judge` subcommand:** takes human-vs-judge labels + `(A,B)/(B,A)` swap results + response lengths. Computes Cohen's κ (binary/nominal), quadratic-weighted κ (ordinal), Krippendorff's α (nominal/ordinal/interval), position-swap flip rate & win-A skew, Pearson/Spearman length-bias correlation.
- **`leakage` subcommand:** computes exact, normalized, and token 5-gram containment/Jaccard between `fewshot.jsonl`/`train.jsonl` and `eval.jsonl`/`test.jsonl`.
- Hard refusal flag: exits `1` (`insufficient-power` / `uncalibrated-judge` / `leakage-detected`) when gates fail so CI never blesses noisy claims!

### 4.4 Edge Cases & Reference Layout
- Edge cases: `b + c == 0` (exact p = 1.0, never divide by zero); 0% or 100% pass rates (Wilson CI stays inside `[0, 1]`, unlike Wald CI!); clustered trials inflating false `n` (always bootstrap *tasks*, not individual trials!); judge κ paradox (high raw agreement + skewed prevalence → low κ — report prevalence & PABAK alongside κ!).
- Files: `SKILL.md` (~135L), `references/paired-stats-and-reliability.md`, `references/judge-calibration-and-leakage.md`, `references/audit-template.md`, `scripts/analyze_eval_runs.py`.

### 4.5 Benchmark & Objective Assertions (Target A0 ~30% → A2 ~85%)
- **Fixture 1 (`small-n-hype`):** 22 paired tasks where A wins 15/22, B wins 18/22 (discordant `4 vs 1`), multi-trial JSONL where 3 trials/task tempt naive `n=66` calculation. *Assertions:* rejects treating `n=66` as independent; reports exact McNemar p (`0.375`, NOT significant!), Wilson CIs, and required sample size for 80% power!
- **Fixture 2 (`biased-judge`):** 40 pairwise judge records with 30% position-swap flips and strong verbosity correlation (`r > 0.6`) despite 78% raw agreement on skewed class prevalence (κ ≈ 0.35!). *Assertions:* flags κ paradox/low κ, swap bias, and verbosity bias — refuses to certify judge!

---

## Design 5: `differential-fuzzing-and-metamorphic-testing` (`skills/engineering/`)

### 5.1 Exact Problem & Why Ordinary LLMs Fail
When asked to test a parser, compiler pass, pricing engine, search ranker, compression format, or numerical library, ordinary LLMs write **5 happy-path example tests** and miss:
1. **Oracle-free systems** (how do you test a search engine, route optimizer, image filter, or ML reranker without knowing the "exact right answer"? Answer: **metamorphic relations** — e.g., duplicate-free query permutation, scaling invariance, adding irrelevant doc must not raise rank of unrelated doc!).
2. **Differential bugs** between fast/optimized vs slow/reference implementations (or old v1 vs new v2, or Python vs JS/Rust).
3. **Stateful API sequence bugs** (bugs that only appear after `insert(k) → delete(k) → snapshot() → insert(k) → rollback()` — single-call unit tests never reach them!).
4. **Un-shrunk failing inputs:** Reporting a 4KB random failure blob instead of minimizing via **delta debugging (`ddmin`)** to the 4-byte minimal reproducer!
5. **Grammar-blind fuzzing:** Generating random ASCII bytes that bounce off line 1 of the lexer instead of exercising deep semantic stages.

### 5.2 Specialist Methodology & Decision Procedure

1. Choose testing strategy: **Round-trip** (`decode(encode(x)) == x`) → **Differential** (`fast(x) == ref(x)`) → **Metamorphic** (`R(f(x), f(T(x)))`) → **Stateful model-based** (command sequences vs simple dict/list oracle).
2. Identify **canonicalization** before equality (normalize unordered sets, `-0.0` vs `+0.0`, NaN, error class vs message text).
3. Author deterministic **seeded** generator + **crash-corpus regression saver** (so every bug found becomes a permanent unit test!).
4. Minimize every counterexample with **`ddmin` (1-minimal delta debugging)** before reporting.
5. Check **crash-diversity / exception bucketing** (dedupe by `(exc_type, top_frame)` — never report 500 identical hits as 500 bugs).

### 5.3 Deterministic Stdlib Tool: `scripts/run_metamorphic_diff.py`
Pure stdlib (`random`, `time`, `json`, `importlib`, `traceback`, `subprocess`):
- **Differential + Metamorphic runner:** Runs a user-supplied harness module/CLI (`--target`, `--reference` or `--relation`) with seeded deterministic generators (int boundaries, floats incl. `NaN`/`inf`/`-0.0`/`subnormal`, Unicode/combining/surrogate/RTL strings, nested JSON/dicts, command sequences) and time/iteration budgets (`--max-iter`, `--seed`, `--timeout-ms`).
- **Built-in `ddmin` shrinker:** Shrinks failing lists/strings/bytes to a 1-minimal reproducible counterexample!
- **Safety:** Explicit `--allow-exec` required before importing/executing any user target module (read-only static inspection default; never executes arbitrary repo code implicitly!), runs in isolated subprocess with timeout + memory/output caps when executing untrusted targets, saves reproducer JSON under a specified output dir only.
- **Companion helper mode `--audit-harness`:** Static AST check of existing Hypothesis / `fast-check` / `proptest` / `atheris` / `cargo-fuzz` harnesses for missing determinism/seeds, vacuous `assume()` filtering (>50% discards), missing round-trip/metamorphic assertions, and un-checked exceptions (`except Exception: return`).

### 5.4 Edge Cases & Reference Layout
- Edge cases: flaky/non-deterministic targets (runner verifies counterexample reproduces 3/3 before shrinking — else classifies `FLAKY`, not deterministic bug!); `NaN != NaN` equality traps; floating-point tolerance (`rel_tol`/`abs_tol`) vs exact bit equivalence; Hypothesis `assume()` starvation.
- Files: `SKILL.md` (~135L), `references/metamorphic-and-differential-oracles.md`, `references/stateful-shrinking-and-fuzz-harnesses.md`, `references/audit-template.md`, `scripts/run_metamorphic_diff.py`.
- **Trigger description:** `"Design and run differential, metamorphic, stateful model-based, and property-based fuzz tests with minimal counterexample shrinking (ddmin). Use when testing parsers, serializers, optimizers, search rankers, refactors against a reference implementation, or oracle-free systems where example unit tests miss deep edge cases. Do not use for simple assertion reviews or browser E2E selectors."`

### 5.5 Benchmark & Objective Assertions (Target A0 ~25% → A2 ~75%)
- **Fixture 1 (`oracle-free-ranker`):** Search ranker with a hidden bug where adding a completely irrelevant document shifts tie-break order due to unstable in-place sort mutation. *Assertions:* defines metamorphic relation (monotonicity/independence of irrelevant alternatives), runs `run_metamorphic_diff.py`, finds violation and shrinks to minimal 3-doc corpus!
- **Fixture 2 (`ref-vs-fast-codec`):** Fast custom run-length/varint encoder vs naive reference decoder with subtle signed/Unicode/boundary-length bug at length 127→128. *Assertions:* differential run discovers bug, shrinks input to exact 128-byte boundary, emits permanent regression test fixture!
