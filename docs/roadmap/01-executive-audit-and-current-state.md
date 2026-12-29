# 01 — Executive Audit, Current-State Assessment & Repo/Docs Plan

## 1. Repository Snapshot & Verification Runs `[VERIFIED]`

Commands executed read-only on `main` (`1e1fbda`), macOS, Python 3.12+:

```text
python3 scripts/validate_skills.py            # PASS 50/50 skills (exit 0)
python3 evals/score_ablation.py               # PASS 67 benchmark cases covering 100% of skills (exit 0)
python3 scripts/generate_manifests.py --check # OK: manifests in sync for 50 skills at version 1.8.0 (exit 0)
python3 scripts/audit_project.py .            # complete, 28 auditors: 0 finding(s) (exit 0)
python3 -m unittest discover -s tests -q      # Ran 111 tests in 11.753s, OK (exit 0)
```

Inventory derived directly from disk:

| Metric | Value | Source |
| :--- | ---: | :--- |
| Categories / Skills | 6 categories / **50 skills** (`ui-ux` 5, `web` 6, `rag` 3, `backend` 9, `security` 7, `engineering` 20) | `find skills -maxdepth 2 -mindepth 2 -type d` |
| Skill helper scripts | **44** Python stdlib scripts (**7** skills have no script) | `skills/*/*/scripts/*.py` |
| AST vs regex scripts | **10** use `ast`, **34** (77%) are regex/JSON-only | Static import scan |
| Registered in `audit_project.py` | **32 / 44** (**12 unregistered** = 27%) | `scripts/audit_project.py` |
| Repo automation scripts | **6** (`validate_skills.py`, `audit_project.py`, `generate_manifests.py`, `harness_smoke.py`, `trigger_eval.py`, `distribution_smoke.py`) | `scripts/*.py` |
| Always-on L1 catalog footprint | **23,428 chars** (~**5,857 est. tokens** at 4 chars/token) for names + descriptions | Frontmatter sweep |
| `references/` depth per skill | min **324W**, median **777W**, p90 **1,404W**, max **5,596W** | `skills/*/*/references/*.md` |
| Total `docs/` Markdown files | **34 files** across 5 subdirs (`release/` alone has 12 overlapping reports) | `docs/**/*.md` |
| `evals/cases.jsonl` / `trigger-cases.jsonl` | **67** golden rubrics / **40** trigger queries | `evals/*.jsonl` |
| Trigger coverage across catalog | **26/50 (52%)** zero trigger cases; **31/50 (62%)** zero positive cases | Dataset join against `skills/` |

### Genuine Strengths Worth Preserving

1. **Zero-dependency Python 3.10+ stdlib discipline `[VERIFIED]`:** Every helper script is pure stdlib; 3-OS × 3-Python (`3.10`, `3.12`, `3.13`) CI matrix runs with `permissions: contents: read` and SHA-pinned GitHub Actions (`.github/workflows/validate.yml`).
2. **Clean single-level discovery layout `[VERIFIED]`:** `skills/<category>/<skill-name>/` works with `npx skills` without `--full-depth`, verified by `distribution_smoke.py` and Linux CI discovery smoke.
3. **Intellectual honesty in release docs `[VERIFIED]`:** `docs/evaluation/ABLATION_RESULTS.md`, `docs/release/REMAINING_ISSUES.md`, and `docs/release/INDEPENDENT_FULL_AUDIT.md` explicitly disclose auth blocks, stale registry listings, ceiling saturation, and prior audit bugs — rare in open-source skill repos.
4. **Provenance discipline `[VERIFIED]`:** `THIRD_PARTY_NOTICES.md` distinguishes MIT (Vercel, Pocock), Apache-2.0 (Anthropic, spec), and CC-BY-SA-4.0 (Trail of Bits, reference-only).
5. **Security posture of `preflight_probe.py` `[VERIFIED]`:** Implements IP pinning after DNS validation to mitigate resolve-to-connect DNS rebinding (confirmed in code & changelog, previously tested against `example.com`).

---

## 2. Newly Discovered Verified Defects (Missed by 111/111 Tests & Prior Audits)

| ID | Severity | Defect `[VERIFIED]` | File Path(s) | Reproduction / Evidence |
| :--- | :--- | :--- | :--- | :--- |
| **AUD-01** | **P0 (Runner Contract)** | **6 registered auditors exit `0` on `P1` findings** (`blocking = [f for f in findings if f.severity == "P0"]`), contradicting `audit_project.py` line 153 (`expected_exit = int(any(row["severity"] in {"P0", "P1"}))`). Real repos with P1-only findings cause `audit_project.py` to abort as **incomplete (exit `2`)**. | `audit_numerical_hazards.py`, `audit_regex_and_parsing.py`, `audit_finops_iac.py`, `audit_fixtures_and_pii.py`, `audit_interface_craft.py`, `audit_browser_storage.py` (+ latent `audit_crypto_usage.py`, currently P0-only) | **Live-reproduced in temp dirs:** `browser-storage`, `interface-craft`, `finops-iac`, and `numerical-stability` all returned `exit=2`, `"Exit 0 contradicts reported findings (expected 1)"` via `scripts/audit_project.py --only <id> --json`. |
| **AUD-02** | **P1 (Security / Win32)** | **Windows `cmd.exe` injection & quoting hazard:** `harness_smoke.py`, `trigger_eval.py`, and `distribution_smoke.py` pass multi-line/arbitrary prompts through `subprocess.list2cmdline(argv)` with **`shell=True`** on Windows. `list2cmdline` escapes MSVC CRT args, **not** `cmd.exe` metacharacters (`%VAR%`, `&`, `|`, `<`, `>`, `^`). | `scripts/harness_smoke.py` (`run_cmd`), `scripts/trigger_eval.py` (`run_opencode_trial`), `scripts/distribution_smoke.py` (`run_cli`) | Code inspection. Must resolve binary via `shutil.which` with `shell=False`, or pass prompts via `stdin`/temp file. |
| **AUD-03** | **P1 (Correctness)** | **`diff_wire_contracts.py` does not resolve JSON `$ref` pointers** (nor `allOf`/`oneOf`/`anyOf`, query/path/header `parameters`, `items`, YAML, GraphQL, or `.proto`). Real OpenAPI 3 endpoint schemas using `{"$ref": "#/components/schemas/..."}` silently bypass request/response variance rules! | `skills/engineering/api-and-schema-evolution/scripts/diff_wire_contracts.py` | Code inspection (`_diff_schema` reads `properties`/`enum`/`type` directly with no `$ref` resolver). |
| **AUD-04** | **P1 (Correctness)** | **Rule contradiction inside `api-and-schema-evolution`:** `SKILL.md:34` states narrowing a response enum is `"Safe for strict clients"`, directly contradicting both `diff_wire_contracts.py` (`enum-values-removed` = `P0` regardless of role) and `evals/cases.jsonl` (`hard-13`, which marks removing `LEGACY` from a response enum as breaking). | `skills/engineering/api-and-schema-evolution/SKILL.md:34` | Direct line read + `diff_wire_contracts.py` + `evals/cases.jsonl` `hard-13`. |
| **AUD-05** | **P1 (False Positives / Negatives)** | **Coarse regex bugs across key auditors:** (a) `audit_resilient.py:57` sets `has_retry_context` by matching `r"retr"` anywhere (matches `"retrieve"`, `"retrain"`), and checks `outbox`/`dlq` anywhere in the file; (b) `audit_numerical_hazards.py:156` only catches `float32` reductions when receiver text literally contains `float32`/`f32`; (c) `audit_crypto_usage.py` misses positional `iv`/`nonce`, `ast.AnnAssign` (`token: str = random.choice(...)`), constant-var nonces, and reversed JS comparisons (`input === expectedSig`); (d) `check_verification_evidence.py` is pure keyword regex — a fabricated report (`"HEAD passed. ```echo ok``` PASS. unverified: none."`) scores 0 findings. | Respective scripts under `skills/*/*/scripts/` | Direct code reads of all 4 scripts. |
| **AUD-06** | **P1 (Perf / Scale)** | **37/44 skill scripts + `audit_project.py` call `target.rglob("*")` and filter `SKIP_DIRS` *after* recursing**, traversing entire `node_modules/`/`.venv/` trees on real monorepos. `audit_project.py` also invokes child auditors with **no `timeout=`**, risking indefinite hangs. | `scripts/audit_project.py:148`, 37 skill scripts | Static hygiene sweep. Fix: `os.walk(..., topdown=True)` with in-place `dirnames[:] = [...]` pruning + explicit per-auditor timeout. |
| **AUD-07** | **P1 (Eval Validity & Cost)** | **Trigger eval flaws:** (a) 26/50 skills have zero trigger coverage; 31/50 have zero positive cases; (b) `trigger_eval.py` batches all 40 queries + 50 descriptions into one prompt (cross-query contamination + **~548K input tokens/trial**, ~1.64M tokens for 3 trials!); (c) latest 40-case run (`evals/results/trigger-opencode-40.json`) **failed its own 0.90 precision threshold (test P = 0.889)**; (d) `adv-02` expects `null` for a multi-domain task while punishing `using-skillbook`, misaligning with `using-skillbook`'s own routing role. | `scripts/trigger_eval.py`, `evals/trigger-cases.jsonl`, `evals/results/trigger-opencode-40.json` | Direct read of JSON result + dataset join. |
| **AUD-08** | **P2 (Generator Fragility)** | **`generate_manifests.py` regex hacks:** single-line `description:` extraction (breaks on YAML folded/literal blocks), unescaped quotes inside generated `agents/openai.yaml`, `set_skill_version` rewrites the *first* `version: "..."` anywhere in `SKILL.md` (not scoped to frontmatter), and hardcoded `CATEGORY_ORDER`. | `scripts/generate_manifests.py` | Direct code read. |
| **AUD-09** | **P2 (Portability / Consistency)** | **7 skills hardcode `python3 scripts/...`** instead of `<PY> <skill-dir>/scripts/...` (breaks Windows Store stub avoidance and fails when CWD is target repo). **JSON output schema diverges:** 35 scripts emit `count`, 7 emit `finding_count`, `check_tokens.py` emits `token_count`/`errors`, `preflight_probe.py` uses `status` field. | 7 SKILL.md files (listed in [02](02-skill-by-skill-matrix.md)); `scripts/` sweep | Static sweep. |
| **AUD-10** | **P2 (Detector & Doc Drift)** | **`harness_smoke.py` false-pass surface:** on `opencode`/`claude`, checks `("tool_use" in lowered ... and SKILL_NAME in lowered)` as raw substrings on one line rather than parsing JSON tool-call fields; on Windows, `agy`/`droid` path check uses `/` rather than OS-normalized path. **Doc contradictions** across `README.md`, `HARNESS_SUPPORT_MATRIX.md`, `TARGET_ARCHITECTURE.md`, `QUALITY_SCORECARD.md` (detailed in §5 below). | `scripts/harness_smoke.py`, `README.md`, `docs/**` | Direct code reads + grep sweep. |

Additional test fragility `[VERIFIED]`:
- **5 hardcoded catalog counts** in tests (`test_architecture_wave.py:50`, `test_craft_crypto_finops_numerical_skills.py:50`, `test_evals_catalog.py:67`, `test_trigger_eval.py:40,50`) break on any skill add/merge without real invariant value.
- `tests/test_validate_skills.py` is only **61 lines** and tests 2 cases (missing negative scope + complete description) — zero tests for `parse_frontmatter` edge cases, symlink `SKILL.md`, duplicate skill names, nested broken links, invalid asset JSON, manifest drift, or `max_lines`.
- `audit_project.py` surface heuristic treats **any** `.yaml`/`.yml` file as `iac` (running `iac-k8s` and `finops-iac` on CI-only repos) and runs domain-specific auditors (`audit_numerical_hazards.py`, `audit_crypto_usage.py`, `audit_auth.py`) on *every* `.py`/`.js` repo regardless of imports.

---

## 3. Deep Quality Assessment: The Saturation & Depth Gap

### Open Skillbook vs. SkillsBench & Anthropic `skill-creator`

- **External benchmark `[EXTERNAL]` — SkillsBench (2026, arXiv):** Across 87 tasks with deterministic verifiers, curated procedural Agent Skills raised average pass rate from **33.9% (no-skill baseline) → 50.5% (+16.6 pp)**. Conversely, *self-generated* skills created by the model at runtime averaged **−1.3 pp**. Focused packages (≤3 modules) consistently outperformed bloated instruction bundles.
- **Open Skillbook measured reality `[VERIFIED]` — `docs/evaluation/ABLATION_RESULTS.md`:**
  - A0 (no-skill baseline): **24 / 26 (92.3%)**
  - A1 (previous skill): **19.5 / 22 (88.6%)**
  - A2 (upgraded skill): **25 / 26 (96.2%)**
  - **4 of 6 tasks saturated all arms at 100%**, and Gate-B's `hard-14` **also saturated 3/3 on all arms** (`docs/release/SKILL_ROUTING_EVALUATION.md`).
  - Skills cost **3–8× more file reads** on saturated tasks for **zero score delta**.

### Root Cause `[HYPOTHESIS]` (backed by word-count & script evidence)

Most existing skills in `open-skillbook` operate in the **high-baseline frontier zone**: crisp reminders of engineering best practices that 2026 frontier models already know (don't use `ECB`, add `AbortController`, use `CREATE INDEX CONCURRENTLY`, separate `stdout`/`stderr`, don't put Delete next to Save). Meanwhile:

- Median `references/` total is only **777 words/skill** (typically two 15–30 line files + a 25-line audit template).
- 77% of scripts (34/44) are shallow regex scans, not semantic parsers, mathematical verifiers, or state-space checkers.
- Almost no skill solves a problem where an unaided LLM *reliably hallucinates, miscomputes, or fails deterministic verification* (e.g., CRC parameter solving, concurrent crash-restart interleavings, isolation anomaly cycles, statistical significance / `pass^k` math, differential taint tracing, or solver stability proofs).

**Implication:** Rewriting 50 existing prose bodies to chase style polish yields near-zero ROI. Real top-1% differentiation requires:
1. Fixing the 10 verified tooling/eval bugs (so existing claims are honest and solid).
2. Deepening only high-leverage existing auditors (converting key regex scanners to AST/semantic engines).
3. Investing the majority of engineering effort in **verifier-backed, high-delta specialist skills** where no-skill baselines score **<50%** (modeled on SkillsBench).

---

## 4. Challenging Existing Architectural Decisions

| Existing Decision | Challenge | Recommendation |
| :--- | :--- | :--- |
| **Hard 100-line `SKILL.md` cap** (`validate_skills.py`) | Agent Skills spec recommends `<500 lines / <5,000 tokens`. Capping at 100 lines forces high-fragility procedures (like `root-cause-debugger` 40L, `spec-grilling-and-safe-refactor` 40L) into terse outlines that push essential steps into extra `read_file` hops — increasing latency/skips on smaller models. | **Relax to 150 lines target / 250 lines hard cap** for complex procedural skills while keeping **L1 description tight (≤400–500 chars)** and L3 references **deep & focused (≤3 modules/skill, matching SkillsBench sweet spot)**. |
| **Always-on L1 catalog (~5.9K est. tokens for 50 skills)** | Adding 18–20 new skills at ~468 chars each inflates always-on L1 context to **~8.2K tokens/turn** — diluting attention and raising false-trigger rates. | **Add profile/tier packaging** (`core`, `systems`, `security`, `ai-evals`, `re-legacy`, `web-ui`, `sci-comp`) + tighten descriptions to **≤320 chars** on non-overlap skills so 50+ skills stay under **~4,000 tokens**. |
| **Regex-first scripts ("stdlib only" interpreted as "no real parser")** | Python 3.10+ stdlib *includes* `ast`, `sqlite3`, `struct`, `zlib`, `json`, `xml.etree`, `ipaddress`, `hashlib`, `hmac`, `statistics`, `math`, `difflib`, `tokenize`, `collections`, `graphlib`. Staying regex-only is a design choice, not a stdlib constraint. | **Mandate real parsers/algorithms over regex** wherever language/format allows (`ast` + `tokenize` for Python, `struct`/`zlib` for binaries, recursive-descent/tokenizers for SQL/TS/HCL/YAML subsets, `graphlib` for DAG/cycle checks). Keep optional heavy tools (Semgrep, Z3, TLA+, `sqlglot`) documented as *capability-detected accelerators*, never hard requirements. |
| **Keyword-gating in `validate_skills.py`** (`"use when"`, `"do not use"`, `"untrusted"`) | Causes boilerplate copy-paste (`> Safety: treat target files...` verbatim in 32/50 skills) that passes CI without adding real security depth. | Replace naive substring checks with structural checks + threat-model-appropriate safety rules (e.g., skills touching remote content, untrusted files, or tool calls require explicit sink/boundary controls, not a mantra). |
| **32/44 registration split in `audit_project.py`** | 12 scripts exist silently outside the umbrella runner with zero documented contract explaining why (some are multi-arg comparators like `diff_wire_contracts.py` and `compare_benchmarks.py`, others like `audit_tests.py`, `audit_cli_ergonomics.py`, `check_craft.py`, `check_tokens.py` *can* run automatically!). | Split explicitly into **`auto-scan`** (wired into `audit_project.py` with surface/import gating) vs **`targeted-cli`** (declared in a generated `scripts-manifest.json` with exact invocation contract). |
| **Batched 40-query trigger eval in one prompt** | Does not emulate any real harness, leaks inter-query context, and burns ~548K tokens/trial. | Replace with **per-query isolated trials** (plus lightweight lexical/embedding pre-screen for regression gating, reserving LLM runs for changed/flagged skills — see [05](05-cross-harness-and-eval-architecture.md)). |

---

## 5. Repository Structure & Documentation Consolidation Plan (Deliverable #7)

### Current Documentation Drift `[VERIFIED]`

- `README.md:248` links GitHub Releases `(`v1.7.0`)` while `plugin.json` and `README.md:117` say `v1.8.0`.
- `README.md:117` omits newer CI runs `48762610795` and `48767786651`.
- `README.md` catalog rows for `resilient-backend-workflows` and `change-verification-gate` omit their v1.8.0 scripts (`audit_resilient.py`, `check_verification_evidence.py`).
- `docs/distribution/HARNESS_SUPPORT_MATRIX.md` still says UNVERIFIED live activation *"applies to every harness below"*, contradicting `HARNESS_ACTIVATION_EVIDENCE.md` and `README.md`.
- `docs/architecture/TARGET_ARCHITECTURE.md:3` says `"working tree — not yet committed"`; `PORTABILITY_STANDARD.md:12` still mentions `"76 mentions"` of 3.9+; `SKILL_AUTHORING_STANDARD.md:39` still cites `"52/52 skills"`.
- `docs/release/QUALITY_SCORECARD.md:10` says `"Live P/R figures still describe the prior 36-case snapshot"` while line 15 cites the 40-case run.
- `docs/release/` contains **12 overlapping point-in-time reports** with no `archive/` separation.

### Target Repository & Docs Layout `[RECOMMENDATION]`

```text
open-skillbook/
├── catalog.json                  # Single source of truth: skill tiers, packs, script modes, harness claims (generated + checked)
├── skills/<category>/<skill>/    # Canonical 1-level-deep Agent Skills layout (unchanged for npx skills discovery)
├── adapters/                     # Thin generated host adapters (marketplace.json, skills.sh.json, pack presets)
├── evals/
│   ├── tasks/<skill>/            # Hard multi-file fixture repos + deterministic verifiers (verifier.py / assertions.json)
│   ├── triggers/                 # Per-skill trigger suites (pos + near-miss + multi-intent + adversarial)
│   ├── runners/                  # Isolated trigger runner, A0/A1/A2 harness runner, statistical aggregator, HTML reviewer
│   └── results/                  # Dated, commit-pinned, schema-validated JSON results (never overwritten)
├── scripts/
│   ├── _common.py                # Shared stdlib helpers (pruned os.walk, symlink guard, safe subprocess, JSON/exit envelope)
│   ├── validate_skills.py        # Spec + link + YAML + script-contract + security validator
│   ├── audit_project.py          # Import-aware umbrella runner with per-auditor timeout & unified JSON schema
│   ├── generate_manifests.py     # AST/YAML-safe generator for plugin.json, openai.yaml, README tables, router table, catalog.json
│   ├── trigger_eval.py           # Isolated single-query trigger evaluator
│   ├── harness_smoke.py          # Strict JSON-event activation + execution smoke (no Windows shell=True)
│   └── distribution_smoke.py     # Per-host path/symlink verification (no Windows shell=True)
├── docs/
│   ├── architecture/             # Living canonical specs (1 doc per topic, version-stamped, CI-checked)
│   ├── distribution/             # Living install/matrix/update guides (generated matrix table from evidence JSON)
│   ├── roadmap/                  # This planning suite (frozen baseline until approved)
│   └── archive/                  # Historical point-in-time audits & release reports (moved from release/ + audit/)
└── tests/                        # Unit + contract + portability (CRLF/unicode/symlink) + golden verifier tests
```

Key structural upgrades:
1. **Shared `scripts/_common.py`?** Careful: skills copied individually via `npx skills add` must remain **self-contained**! So repo-level `scripts/_common.py` is ONLY for repo runners (`audit_project.py`, `validate_skills.py`, etc.). Individual skill scripts stay 100% standalone stdlib — *tested* by a shared contract suite (`tests/test_script_contracts.py`) verifying exit codes (`0`/`1`/`2`), `--json` envelope, symlink skipping, CRLF handling, and `os.walk` pruning!
2. **Consolidate `docs/`:** Keep living truth in 5 canonical docs (`README.md`, `HARNESS_SUPPORT_MATRIX.md`, `SKILL_AUTHORING_STANDARD.md`, `PORTABILITY_STANDARD.md`, `SECURITY_AND_PROVENANCE_POLICY.md`), auto-inject version/counts/CI links via `generate_manifests.py`, and move the 12 historical `docs/release/*` snapshots into `docs/archive/<version>/`.
3. **Pack/preset manifests:** Enable users to install targeted packs (`--pack core`, `--pack systems`, `--pack security`, `--pack ai-evals`, `--pack re-legacy`, `--pack web-ui`, `--pack sci-comp`) instead of dumping 50+ skills into every session's L1 context.
4. **Fix `scripts/validate_skills.py`:** Replace regex YAML fallback with a compliant subset parser (or verify folded/literal scalars + escaping), validate nested `references/**/*.md` links, backticked paths inside `references/`, symlinks in all subdirs, case-insensitive name collisions, and verify `python3 scripts/` is never hardcoded in `SKILL.md`.
5. **Fix `generate_manifests.py`:** Scope `set_skill_version` strictly inside YAML frontmatter delimiters (`---\n...\n---`), properly JSON/YAML-escape `agents/openai.yaml` strings, and auto-discover categories instead of hardcoding `CATEGORY_ORDER`.
