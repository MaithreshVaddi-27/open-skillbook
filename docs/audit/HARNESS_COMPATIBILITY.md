# Harness Compatibility Assessment

Scope: Claude Code, OpenCode, Droid, Antigravity CLI, FreeHand, FreeBuff, Codex,
Gemini CLI, Cursor, Copilot. **Evidence levels:** `TESTED` = executed here ·
`INSTALLER-ONLY` = `npx skills` discovery/hand-off verified, no live agent run ·
`DOCUMENTED` = path/format per README + Vercel CLI docs, unverified ·
`UNKNOWN` = no authoritative path found.

Compatibility has three layers — a skill can pass one and fail the next:
**discovery** (files land where the host scans) → **activation** (description triggers a load) →
**execution** (body + `<skill-dir>` resolution + script runtime work in that host).

## Local evidence base

- `npx skills add <this repo> --list` (temp dir): **52 skills found, “opencode — Agent detected”**. Discovery via the current Vercel CLI works for this repo's layout. (Smoke used `@latest`; see supply-chain note in `REPOSITORY_AUDIT.md` §9.)
- Binaries present on this machine: `claude`, `droid`, `agy`, `opencode`, `node`/`npx`.
  Absent: `codex`, `cursor`, `gemini`, `freebuff`. No live activation run was performed in
  any harness for this audit — by design (read-only audit; installing into global skill dirs
  would modify the maintainer's environment). The repo itself claims no more than this.

## Per-harness verdict

| Harness | Install path (per README / Vercel docs) | Discovery | Activation | Execution | Evidence |
|---|---|---|---|---|---|
| **Claude Code** | `.claude/skills/` proj · `~/.claude/skills/` global · plugin via `.claude-plugin/plugin.json` | Plugin manifest complete (52 paths, validator-synced) | Unverified live; descriptions are spec-shaped | `<skill-dir>` substitution is a Claude Code convention; scripts via `python3` assume shell | INSTALLER-ONLY |
| **OpenCode** | `.opencode/skills/` · `~/.config/opencode/skills/` (also scans `.claude/`, `.agents/`) | **Verified**: CLI detected opencode + found 52 | Unverified for *these* skills (this session runs the ECC catalog, not repo installs) | Relative-path + Python invocation portable; no OpenCode-specific syntax used | INSTALLER-ONLY (strongest) |
| **Codex** | `.agents/skills/` · `~/.codex/skills/`; also consumes Claude plugin marketplaces (`codex plugin marketplace add`) | Path documented; per Trail of Bits, Codex reads `.claude-plugin/marketplace.json` + optional `agents/openai.yaml` — **this repo ships neither** | Unverified; binary absent locally | Same Python execution assumptions | DOCUMENTED |
| **Cursor** | `.cursor/skills/` or `.agents/skills/` | Documented via `npx skills -a cursor` | Unverified; binary absent | — | DOCUMENTED |
| **Copilot** (VS Code) | `.agents/skills/` (workspace) | Documented only; no Copilot-specific metadata in repo | Unverified | — | DOCUMENTED |
| **Gemini CLI** | `.gemini/skills/` or `.agents/skills/` | Documented via `npx skills -a gemini-cli` | Unverified; binary absent | — | DOCUMENTED |
| **Droid (Factory)** | `.agents/skills/` · `~/.factory/skills/` | Documented; `droid` binary present but not smoke-run | Unverified | — | DOCUMENTED |
| **Antigravity CLI** | `.agents/skills/` · `~/.gemini/antigravity-cli/skills/` | Documented; `agy` binary present but not smoke-run | Unverified | — | DOCUMENTED |
| **FreeBuff** | `.agents/skills/` + explicit `/skill:<name>` (README) | Asserted in README; no installer flag exists | Explicit-invocation only per README — natural activation UNVERIFIED | — | DOCUMENTED (weak) |
| **FreeHand** | — | **No authoritative path/flag found** in repo or fetched docs | Unknown | Unknown | **UNKNOWN** |

## Findings

1. **Format is the compatibility strategy — and it is sound.** Core spec fields
   (`name`, `description`, `license`) are used exactly as agentskills.io specifies;
   bodies avoid proprietary tool names (validator even rejects `~/.claude/`-style paths).
   Any spec-compliant host that scans `.agents/skills/` will *discover* the catalog.
2. **`compatibility` placement deviates from spec.** Spec defines a top-level
   `compatibility` field (≤500 chars); all 52 skills nest it under
   `metadata.compatibility` (repo `CONTRIBUTING.md` mandates this). Hosts reading the
   spec field will silently miss environment requirements (Python 3.9+, optional
   Playwright/Lighthouse). Functionally low-impact (requirements are mild and repeated
   in bodies), but it is a deliberate fork from spec — decision **D3**.
3. **`allowed-tools` unused (correctly).** Experimental in spec; omitting it avoids
   false least-privilege claims across hosts with different permission models.
4. **Execution assumptions are the real portability risk**, not discovery:
   `<skill-dir>`/`<PY>` placeholders require host/agent resolution; example commands mix
   bash and PowerShell (`py -3`); scripts assume a Python interpreter on PATH and a shell
   the agent may or may not have non-interactively. Skills mostly document manual fallbacks
   — good — but hosts without shell access degrade every scripted skill to prose-only.
5. **No Codex/ChatGPT marketplace metadata.** Trail of Bits ships
   `.claude-plugin/marketplace.json` + per-skill `agents/openai.yaml`; Vercel publishes a
   discovery index per release. This repo ships only the Claude plugin manifest. If Codex
   is a target (D5), add marketplace metadata — cheap, no content change.
6. **README honesty is exemplary** (“These are setup paths, not live compatibility
   results”) and `website-launch-readiness` repeats it in its own Limitations. Keep that
   discipline; add a dated evidence table (this file) to the README instead of prose claims.

## Recommended acceptance test (per harness, before claiming support)

Clean project → install **one** skill (`npx skills add … -a <harness>`) → run a
should-trigger prompt and a near-miss prompt → record host trace / skill-file read →
run the skill's script on a fixture → log host+model+versions. Any harness failing
activation gets DOCUMENTED-only status in the README table. (Roadmap P0/P1, decision D5.)
