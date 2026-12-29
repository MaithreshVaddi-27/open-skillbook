# Growth, Benchmarks & Engineering Architecture Guide

This guide covers three maintainer decisions without hype, spam, or unsupported claims:
1. **Evidence-based language & tooling decision** (Python stdlib vs `uv` vs Rust vs Go).
2. **Practical, zero-spam open-source adoption & growth strategy**.
3. **Next-wave specialist skill selection criteria** (strictly gated on non-circular A0 vs A2 evidence).

---

## 1. Engineering Decision: Python Stdlib vs `uv` vs Rust vs Go

### Measured Local Baseline (macOS, Python 3.13, 68 skills / 62 scripts)

| Command | Before | After | Bottleneck |
| :--- | :---: | :---: | :--- |
| `scripts/validate_skills.py` | `0.092s` | `~0.1s` | Disk reads (negligible) |
| `evals/score_ablation.py` | `0.043s` | `~0.04s` | JSONL parse (negligible) |
| `scripts/trigger_eval.py --runner lexical --check-coverage` | `0.066s` | `~0.07s` | TF-IDF over 68 descriptions |
| `scripts/generate_manifests.py --check` | `0.044s` | `~0.05s` | Small text/YAML generation |
| `scripts/render_harness_matrix.py --check` | `0.032s` | `~0.03s` | Small JSON reads |
| **`scripts/audit_project.py .`** (30 active auditors) | **`6.491s`** | **`2.211s`** (`~2.9x` faster) | **Sequential Python subprocess startup** |

### Verdict (No Broad Rewrite)

- **Keep individual skill helpers pure Python 3.10+ stdlib.** Zero-dependency single-file scripts copy cleanly via `npx skills add` across macOS, Linux, and Windows without compiling binaries, signing platform artifacts (`darwin-arm64`, `linux-x64`, `linux-arm64`, `windows-x64`), or maintaining release matrices.
- **Do NOT migrate to Rust or Go now.** Measured repo bottlenecks are subprocess scheduling (`audit_project.py` fixed in pure stdlib via bounded `ThreadPoolExecutor`, `6.491s → 2.211s`), NOT CPU-bound parsing. Rewriting 62 portable helpers in Rust would add major build/supply-chain complexity without solving the actual bottleneck.
- **Adopt `uv` strictly as an optional contributor workflow.** [`pyproject.toml`](../pyproject.toml) pins `requires-python = ">=3.10"`, declares `dependencies = []`, and exposes optional `dev` tools (`pyyaml`, `ruff`) via `uv run` — never required to install or run skills.
- **Future exception gate for Rust (or C/Go):** Consider an *optional Tier-2 native accelerator* behind a pure-stdlib Python fallback **only** if a compute-heavy engine (e.g., multi-GB PCAP forensics in `inspect_wire_capture.py` or `>1M`-state BFS exploration in `model_check_interleavings.py`) exceeds `10s` on realistic benchmark inputs and profiling confirms CPU saturation.

---

## 2. Positioning & Evidence Standard

**Positioning:** *Open Skillbook is a portable, zero-dependency catalog of specialist Agent Skills backed by deterministic Python stdlib verification engines — not a generic prompt-template pack.*

**Evidence discipline (what we claim vs what we do not):**
- **Proven:** Spec compliance (`68/68`), zero-finding self-audit (`0` findings), deterministic stdlib contracts (`exit 0/1/2`, symlink/CRLF/unicode safety), 3-OS × 3-Python CI, `npx skills@1.10.1` placement smoke, and `opencode`/`agy` project-scope smoke (`root-cause-debugger`).
- **Pilot / Directional only:** OpenCode `n=1` A0-vs-A2 execution pilot (`isolation-oncall-write-skew`: `A0=FAIL 96.1s`, `A2=PASS 80.1s`, exact McNemar `p=1.0`, `DIRECTIONAL_OR_INCONCLUSIVE`) and isolated trigger eval on 1 skill (`P=1.0, R=1.0`).
- **Unverified / Blocked:** Live activation in Claude Code/Codex (logged out in audit env), Droid (402 subscription), Cursor/Gemini CLI/Copilot (CLIs absent locally), and multi-model-family `n>=10` paired superiority claims. **Never cite superiority until `evals/results/` records statistically significant paired runs (`p < 0.05`, non-overlapping CIs, non-circular verifiers).**

---

## 3. Open-Source Adoption & Zero-Spam Growth Plan

### Repository Metadata & Discovery
- **Recommended GitHub Topics:** `agent-skills`, `agentskills`, `ai-agents`, `claude-code`, `codex`, `opencode`, `gemini-cli`, `cursor`, `llm-evaluation`, `static-analysis`, `security-engineering`, `distributed-systems`.
- **Single-source discovery:** Share [`docs/CATALOG.md`](CATALOG.md) (role packs + script modes + depth metrics) so engineers install the 12-skill `core` pack or 12-skill `security` pack instead of inflating context with all 68 skills.
- **Registry hygiene:** Trigger re-indexing on `skills.sh/MaithreshVaddi-27/open-skillbook` so stale v1.7 listings (52 skills incl. 3 retired) are replaced by the current 68-skill catalog.

### Reusable Technical Demos (Zero-Hype Showcases)
Each demo is reproducible locally with zero API keys:
1. **Write-skew model checker:** Run `model_check_interleavings.py` on a real `REPEATABLE READ` on-call shift fixture → prints the exact interleaving counterexample violating `min_one_oncall`.
2. **Differential lockfile & PR guard audit:** Run `audit_diff_and_supply_chain.py` on an intentionally tampered lockfile + removed auth guard PR diff.
3. **Hermetic wheel/tar forensics:** Run `diff_build_artifacts.py diff` on two builds with mismatched entry order, timestamps, and duplicate ZIP entries — zero extraction to disk.
4. **Statistical eval honesty check:** Run `analyze_eval_runs.py` on a noisy `n=20` `+5%` claim → shows exact McNemar `p` and Wilson CI crossing zero.

### Community & Release Cadence
- Publish concise technical write-ups demonstrating **one real failure class + deterministic reproducer** (e.g., *Why LLMs Miss PostgreSQL Write Skew*, *Duplicate ZIP Entries & Non-Hermetic Wheels*, *Why `n=20` A/B Eval Claims Are Noise*) to relevant engineering forums (Hacker News Show HN when backed by live multi-trial eval data, `r/programming`, `r/netsec`, `r/LocalLLaMA`, CNCF/OWASP discussions). Avoid cross-posting spam or star-farming.
- Tag releases with `CHANGELOG.md` notes summarizing **measured defect fixes, eval-delta tables, and breaking contract changes**.
- Keep `CONTRIBUTING.md` + `skill-authoring` focused on rejecting generic prompt wrappers.

---

## 4. Prioritized Next-Wave Specialist Candidates (Do NOT Build Before Eval Gate)

Pause raw catalog-count expansion until existing **non-circular, multi-file benchmarks** prove `A2 > A0` with statistical significance across `>=2` model families. Once gated, prioritize underserved high-failure domains:

| Priority | Candidate Specialist | Why Ordinary LLMs Fail | Deterministic Stdlib Engine Idea |
| :---: | :--- | :--- | :--- |
| **1** | `regex-and-fsm-equivalence-checker` | Subtle language drift when refactoring regexes/parsers or splitting character classes | Thompson/DFA equivalence + counterexample generator over ASCII subset |
| **2** | `dns-tls-cert-chain-and-ct-forensics` | Misreads cross-signed chains, SNI vs SAN wildcards, expiry/EKU traps, CAA/DMARC precedence | X.509/DER subset + hostname/SAN matcher + SPF/DMARC recursion-limit counter |
| **3** | `floating-point-rounding-and-simd-reassoc` | Confuses `-ffast-math` / FMA contraction / ULP error bounds / Kahan vs pairwise sum | Exact `Fraction` / high-prec `Decimal` reference comparator reporting max ULP drift |
| **4** | `cache-coherence-and-stale-read-prover` | Lease/TTL races, negative-cache poisoning, thundering herd, dual-write DB+Redis divergence | Bounded state-space interleaving checker specialized for DB+cache+queue triples |
| **5** | `openapi-and-graphql-cost-dos-auditor` | Misses exponential GraphQL alias/fragment amplification, circular fragments, unbounded pagination | GraphQL/OpenAPI AST query-depth, alias-multiplicity & complexity-bound solver |
