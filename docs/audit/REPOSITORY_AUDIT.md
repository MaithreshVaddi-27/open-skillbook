# Open Skillbook — Repository Audit

- **Repo:** `MaithreshVaddi-27/open-skillbook` (local checkout `Skills-Creation`)
- **Head audited:** `0c689c0` (v1.7.0) **plus uncommitted working tree**
- **Date:** 2026-12-11 · **Mode:** read-only audit; no skill rewritten, nothing committed/pushed
- **Companion docs:** `SKILL_QUALITY_MATRIX.md` · `HARNESS_COMPATIBILITY.md` · `OS_COMPATIBILITY.md` · `COMPETITOR_ANALYSIS.md` · `IMPROVEMENT_ROADMAP.md`

> **Snapshot warning (P0 for the maintainer, not a code defect):** the working tree has
> **35 modified files** vs HEAD (compaction of `spec-grilling-and-safe-refactor`,
> `root-cause-debugger`, `change-verification-gate`, `behavioral-test-and-mutation-audit`,
> `using-skillbook`, plus `evals/`, `scripts/audit_project.py`, tests). This audit rates the
> **working tree as found**. Remote CI success applies to HEAD, not to these uncommitted edits.
> Decide commit-as-is vs revert before any other change (see Roadmap D6).

## 1. Method and evidence

Every `SKILL.md`, reference, script, asset, eval case, test, manifest, and workflow was
inventoried; per-skill metrics were computed mechanically (lines/words, ref/script counts,
imports, network/subprocess use); representative skills were read in full
(`using-skillbook`, `ai-agent-and-llm-security`, `rag-and-retrieval-architect`,
`zero-slop`, `ui-ux-laws`, `website-launch-readiness`); the full local gate suite was run;
`npx skills add <local path> --list` was smoke-run in a temp dir; the Agent Skills spec and
competitor repos were fetched live. Local skill-creator candidates were inspected in
`~/.config/opencode/skills/` (see §7). Claims below are tied to files/commands, not impressions.

## 2. Inventory (working tree)

| Surface | Count | Notes |
|---|---|---|
| Skills | **52** | ui-ux 5 · web 7 · rag 3 · backend 9 · security 9 · engineering 19 |
| `SKILL.md` lines / words | 3,814 / ~42k | median 74 lines; outliers §5 |
| References | 159 files, 4,659 lines | ~90 lines/skill total (~30/ref) — thin, §4 |
| Helper scripts | **42**, 8,048 lines | all Python stdlib-only, all `--json` |
| Assets | 7 files in 4 skills | rag eval JSON, RFC 9457 JSON, DTCG/CSS tokens, 2 HTML starters |
| Tests | 14 files, **89 tests** | smoke + flag/clean pairs per auditor tier |
| Evals | 52 cases, 1/skill | catalog-checked only; no live runs, no negatives (§6) |
| CI | 1 workflow, 3 OS × Python 3.12 | SHA-pinned actions, `contents: read` |
| Manifests | `.claude-plugin/plugin.json` (v1.7.0, 52 paths) | sync enforced by validator |
| Tracked files | 289 | no tracked `.DS_Store`/`__pycache__` (litter is ignored on disk only) |

## 3. Verification executed (this machine, macOS, Python 3.12)

```text
python3 scripts/validate_skills.py     → PASS 52/52            (exit 0)
python3 evals/score_ablation.py        → PASS 52 cases, 100%   (exit 0)
python3 scripts/audit_project.py .     → 0 findings, 27 auditors (exit 0)
python3 -m unittest discover -s tests  → 89 tests OK in 12.0s
npx skills add <this repo> --list      → "Found 52 skills", opencode detected (exit 0)
```

Remote HEAD CI (`.github/workflows/validate.yml`: ubuntu/macos/windows, Python 3.12) is the
repo's own claim and matches the workflow file; it was **not** re-fetched per maintainer
instruction to prefer `git` over `gh` in this audit. Treat remote-green as HEAD-only evidence.

**What the green gates do not prove** (the repo mostly says this itself, correctly):
natural-language activation in any harness, runtime behavior vs. a live system, Windows/macOS
script behavior beyond CI's Python 3.12 pass, or that a static PASS means the audited target is safe.

## 4. Technical depth, correctness, specificity

**Strengths.** The median skill is a tight 73–75-line contract: trigger + `Do not use`
boundary, non-negotiable rules with concrete numbers (RRF `k=60`, pre-filter before
similarity, minor-unit money math, `Retry-After` on 429, OWASP/RFC 9457 references),
a 3–5 step workflow, script invocation with manual fallback, two worked examples, and honest
`Limitations`. Where a script exists (42/52) it encodes real checks (AST/regex/graph/stats),
not stubs — e.g. `audit_regex_and_parsing.py` (479 lines), `preflight_probe.py` (590),
`check_srm_and_flags.py` (SRM chi-square), `eval_retrieval.py` (Recall@K/MRR/nDCG + tenant-leak).

**Weaknesses.**

1. **References are thin.** ~30 lines/ref mostly restate the `SKILL.md` rules as tables.
   Depth lives in the skill body and script, not the references. For a user auditing
   e.g. RAG chunking, 109 ref lines is a checklist, not a treatise — acceptable for routing,
   weak as a standalone reference work. No reference carries source citations/dates, so
   correctness rests on author knowledge (WCAG 2.2 AA, DTCG 2025.10, OWASP API Top 10 are
   broadly accurate as sampled) and will rot silently. **Risk: hallucination by staleness**
   — specific constants (chunk tokens, thresholds, Doherty ≤400 ms) are presented without
   provenance or “tune on your data” beyond a few skills.
2. **Template uniformity.** 40+ skills share the identical 74-line shape. Predictable and
   scannable, but it caps depth: hard domains (crypto, launch readiness) get the same budget
   as narrow ones (git conflicts). The two escapees prove the tension (§5).
3. **Descriptions sometimes summarize HOW**, not just WHAT+WHEN (e.g. mechanism lists in
   `ai-agent-and-llm-security`, `database-and-migration-safety`). Per `effective-agent-skills`
   guidance this can let an agent “follow the summary” instead of loading the body. Median
   description is a healthy ~430 chars with explicit negative scope — routing quality is the
   repo's best feature; keep mechanism lists shorter.
4. **Static ≠ proven.** Scripts flag patterns; several skills correctly say so, but the README
   catalog column header “Verification & Tooling” oversells regex linters as verification.
   No skill states a false-positive/false-negative rate; none was measured.

## 5. Token efficiency and usability

- **Discovery cost:** 52 descriptions × ~430 chars ≈ **5.5–6k tokens always-loaded** when the
  full catalog is installed. Fine today; doubles if the catalog doubles. Role presets in the
  README (which correctly always include `using-skillbook`) mitigate this — keep presets curated.
- **Activation cost:** median ~800 words ≈ 1k tokens — good. Outliers:
  `website-launch-readiness` 156 lines/1,949 words (at the validator's 160-line cap — the cap
  is being used as a target, not a ceiling), `ui-ux-laws` 127 lines/1,428w,
  `using-skillbook` 95 lines/1,341w. These three should shrink (Roadmap P1): move the
  25-domain table and law tables fully into references, keep only routing + gates in `SKILL.md`.
- **Progressive disclosure is real:** refs are one level deep from `SKILL.md`, scripts run
  without loading source. This matches the spec (<500 lines recommended; repo self-imposes 160).
- **Usability gaps:** no `allowed-tools` anywhere (spec-experimental — correctly omitted, but
  hosts that support it get no least-privilege hint); `<skill-dir>`/`<PY>` placeholders assume
  the agent resolves them — true in tested hosts, unstated fallback in some skills;
  `using-skillbook` duplicates the README routing table (drift risk, partly test-guarded).

## 6. Verification quality (evals & tests)

- **Tests (strong for structure, weak for behavior):** every script is exercised at least
  flag+clean; validator, plugin sync, router coverage, portability/line budgets, SSRF block,
  secret redaction, RFC 9457 asset, WCAG token pairs are real tests. 89/89 pass locally.
  But tests are largely *self-referential* (validator passes validator-shaped skills;
  auditor flags auditor-shaped fixtures). No golden corpus from real-world repos.
- **Umbrella runner gap:** `audit_project.py` wires 27 of 42 scripts. The other 11
  (`preflight_probe`, `eval_retrieval`, `check_eval_suite`, `audit_tool_schemas`,
  `check_tokens`, `audit_tests`, `compare_benchmarks`, `diff_wire_contracts`,
  `audit_cli_ergonomics`, `check_craft`, `audit_postmortem`) need specific inputs
  (eval JSON, token files, benchmark pairs) so blanket-running them is wrong — but the
  runner never says which were skipped-by-design vs. unavailable. Document the two classes.
- **Evals (honest but inert):** 52 cases, one per skill, with `baseline_failure_mode` and
  `must_satisfy` rubrics — good raw material. **Zero negative/should-not-trigger cases**,
  zero fixtures, zero recorded model runs. `score_ablation.py` validates catalog shape and
  can score paired JSONL *if* someone produces it. Until a live run exists, activation
  quality is entirely unmeasured. This is the repo's largest verification hole.

## 7. Skill-creator: reuse, do not reinvent

Local candidates inspected under `~/.config/opencode/skills/`:

| Candidate | Verdict |
|---|---|
| `skill-creator` | **Best available authoring base** — bundled `init_skill.py`/`package_skill.py`/`quick_validate.py`, detailed guide retained. AAS-catalog copy has corrected safeguards (dated 2026-10-23). Use this procedure for any new skill. |
| `write-a-skill` (Matt Pocock, MIT) | Best *description* discipline (what+when, ≤1024, trigger phrases) + runnable validators (`skill_description_validator.py`, structure checker, review-checklist runner). Adopt its checklist. |
| `effective-agent-skills` | Best *rubric* (progressive disclosure, determinism→code, no HOW in descriptions, security checklist). Already reflected in §4–5 of this audit. |
| `writing-skills` / `skill-writer` / `yao-meta-skill` | Overlapping meta-skills; no capability this repo lacks beyond the three above. Do not install duplicates. |
| `microsoft-skill-creator` / `skill-creator-ms` | Azure/Foundry-specific (Learn MCP). Only relevant if a Microsoft-stack skill is added (Roadmap D4). |
| `skill-check` / `skill-inspector` | Validators/auditors; `skills-ref` (spec) + repo validator already cover structural checks. Inspector useful for *third-party* skill intake, not needed in-repo. |

**Gap:** this repo has **no skill-authoring skill of its own** — `using-skillbook` routes to
domain skills but nothing teaches an agent how to create the 53rd skill to this repo's
standard. That is a genuine missing capability (Roadmap P1), best built by adapting
`skill-creator` + `write-a-skill` rules (license check required before copying text/scripts).

Local harness/MCP inventory (for reuse, not blind installs): OpenCode config exposes 24 MCP
servers (agentmemory, codegraph, context7, playwright, scrapling, rea, …) and CLIs
`claude`, `droid`, `agy`, `opencode`, `gh`, `node` present; `codex`, `cursor`, `gemini`
absent. None of this repo's skills *require* any MCP server — a portability strength.
Reusable locally: Context7 (`docs-lookup`) for citation freshness, Playwright MCP for the
missing live-activation harness, `skillspector` MCP for third-party intake. Do not add them
as dependencies; reference them as optional tools only.

## 8. Duplication, overlap, and unnecessary complexity

No duplicated *code* (each auditor is distinct). Overlap is at **trigger/routing** level:

| Cluster | Skills | Disposition |
|---|---|---|
| API contracts | `api-contract-and-security-audit` vs `api-and-schema-evolution` | **MERGE** (matrix): security-audit lens + evolution-diff lens on the same specs; one skill, two modes. Host = `api-and-schema-evolution` (has the diff script). |
| IaC cost | `cloud-finops-and-cost-guardrails` vs `iac-and-kubernetes-hardening` | **MERGE**: FinOps is a cost pass over the same tf/yaml the IaC auditor already scans (umbrella runs both). Host = `iac-and-kubernetes-hardening`. |
| Motion | `web-motion-engineering` vs `interface-craft-and-hig` (+ `ui-ux-laws`) | **MERGE** motion into `interface-craft-and-hig` (already owns tactile/spring motion); keep View Transitions/reduced-motion refs. |
| Perf trio | `performance-and-concurrency-laws` / `profiling-and-benchmark-rigor` / `web-performance-and-cwv` | Keep separate (code patterns vs measurement vs browser CWV) — add explicit “start here” disambiguation to each description. |
| Workflow quartet | `spec-grilling` / `root-cause-debugger` / `behavioral-test` / `change-verification-gate` | Keep separate (decide → diagnose → test-design → readiness). `using-skillbook` already distinguishes; descriptions should cross-reference the boundary. |
| UI cluster | `ui-ux-laws` / `aria-*` / `responsive-*` / `ux-writing` | Keep; `ui-ux-laws` is the generalist and the overlap source — shrink + defer to specialists (matrix). |
| Agent/AI | `agent-context-and-tool-design` / `ai-agent-and-llm-security` / `llm-eval-*` | Keep (design vs security vs eval). Add security cross-check pointer from tool-design. |

**Mega-skills:** `website-launch-readiness` (25 domains, 7 refs, 590-line probe) and
`zero-slop` (prose+code+UI+commits) violate one-skill-one-concern. Launch-readiness earns its
breadth as a *gate* but must shed activation weight; `zero-slop` should split by surface or
fold prose into `ux-writing-and-microcopy` (Roadmap, decision D2).

**Unnecessary complexity elsewhere is low:** stdlib-only scripts, one validator, one umbrella
runner, no build step, no package.json. The complexity that exists (42 bespoke linters) is
the product's value — but each linter is regex/AST heuristics with unmeasured precision;
maintainability cost is real (8,048 lines to keep honest with language evolution).

## 9. Security, licensing, supply chain

**Repo scripts (low risk, well handled):**
- No script executes target code or uses a shell: the only `subprocess` execution is
  `scripts/audit_project.py` with `[sys.executable, script, arg]` list form, no `shell=True`.
  `shell=True`/`eval` hits in other scripts are *detector patterns*, not execution.
- `preflight_probe.py` is the sole network client: HTTPS-only, SSRF validation
  (private/loopback/link-local blocked, tested), redirect allowlist, bounded reads,
  secret redaction. **Residual:** DNS is resolved for validation and again at connect
  (`socket.create_connection`) — a rebinding/TOCTOU window remains; document it or pin the
  validated IP with Host/SNI preserved. P2.
- 26/45 Python files skip symlinks; the rest should too (uniform `is_symlink` skip) — P2 hardening.
- One script writes files (`check_data_hazards.py` — verify its write scope stays inside the
  target tree; all other auditors are read-only by design). No `pickle`, no unsafe `yaml.load`
  execution (detector only), no POSIX-only modules, explicit `encoding="utf-8"` in 44/45 files.

**Skill-content risks:**
- Skills are *instructions to an agent with tools*. Installing this repo grants its text
  influence over the host agent — same trust as any skill pack. Mitigations present: several
  skills teach “treat scanned content as untrusted”, human-confirmation for irreversible
  actions, secret exclusion. Missing: a top-level “trust & review” note in the README
  telling users to read scripts before `--all -g` installs and to pin versions
  (`skills-lock.json` / commit SHA via the Vercel CLI, which this repo doesn't mention).
- **Supply chain:** README uses **unpinned `npx skills`** — the installer itself is fetched
  `latest` at install time. Recommend pinned/semver guidance + Node ≥22.20 floor (Vercel CLI
  requirement, currently undocumented here — only “Requires Node.js (npx)”). CI actions are
  SHA-pinned (good); the repo has no other runtime deps. `SECURITY.md` exists, is scoped to
  scripts/workflows/skill guidance, and commits to 72h ack — adequate for a solo MIT repo.
- **Prompt injection:** no MCP servers defined, no `allowed-tools` grants, no auto-approve
  instructions found. The auditor skills' own instruction to distrust target content is the
  main defense and is inconsistently present (strong in `ai-agent-and-llm-security`,
  `website-launch-readiness`, `zero-slop`; absent in several engineering skills) — P2 sweep.

**Licensing:** MIT throughout (repo `LICENSE`, per-skill `license: MIT`, plugin manifest).
Clean. **Warning for any future borrowing:** Anthropic skills are Apache-2.0 (notice required),
Trail of Bits skills are CC-BY-SA-4.0 (**share-alike — do not copy into this MIT repo**),
Vercel/Matt Pocock are MIT. The local `skill-creator` adaptation must be license-checked
before reuse (Roadmap P1).

## 10. Missing workflows / capabilities (summary; detail in Roadmap)

1. **Skill-authoring skill** for this repo's own standard (§7).
2. **Live activation eval harness** — discovery vs activation vs execution per harness (§6).
3. **Negative eval cases** (should-not-trigger) — currently zero.
4. **Auditors for the 10 script-less skills** where deterministic checks exist
   (`resilient-backend-workflows` first; `change-verification-gate` snapshot matcher second).
5. **Framework/vendor depth** if in scope (React/Next rules, Postgres-deep, MCP-server
   building, document skills) — competitors live here; decision D4.
6. **Release machinery:** per-skill version fields drift (48× `1.0.0`, 4× `1.1.0` vs plugin
   `1.7.0`), no discovery index, no `skills.sh.json`, no Codex `marketplace.json`/`openai.yaml`.

## 11. Bottom line

A genuinely strong, unusually disciplined skill pack: spec-compliant shape, honest
limitations, tested deterministic helpers, and routing-first design. Its ceiling today is
not writing quality — it is **unmeasured activation** and **thin, uncited references**.
Fix measurement (evals + harness smoke) before adding skills 53–60.

### Decisions needing maintainer input (detail in `IMPROVEMENT_ROADMAP.md`)

- **D1** Approve the 3 merges in §8? · **D2** `zero-slop` split vs deprecate; launch-readiness shrink?
- **D3** Move `compatibility` to spec top-level field (drop nested `metadata.compatibility`)?
- **D4** Grow scope (authoring + framework/vendor skills) or stay generic-engineering?
- **D5** Which harnesses must pass live smoke pre-release?
- **D6** Commit the 35-file working tree as-is, or revert/rework before roadmap work?
