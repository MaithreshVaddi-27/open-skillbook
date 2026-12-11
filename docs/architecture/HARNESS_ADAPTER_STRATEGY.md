# Harness Adapter Strategy

Principle: **portable core, generated adapters.** Skill bodies (`SKILL.md` + refs + scripts)
use only Agent Skills spec concepts. Everything harness-specific lives in adapter files that
are **generated** from one catalog source and diff-checked in CI. Evidence levels and the
per-harness table live in `docs/audit/HARNESS_COMPATIBILITY.md` and are updated, not restated.

## 1. Core vs adapter boundary

| Concern | Core (portable, in skill dirs) | Adapter (generated, repo root / plugin dirs) |
|---|---|---|
| Identity/routing | `name`, `description`, `license`, `compatibility`, `metadata.author/version` | Marketplace display names (`agents/openai.yaml` `interface.*`) |
| Invocation control | Manual/explicit fallback instructions in body | Claude `disable-model-invocation`, OpenCode `opencode/autoinvoke` — generated per-skill only where a skill is manual-only by design (none today) |
| Tool pre-approval | **None** (`allowed-tools` omitted by default) | Claude `allowed-tools` only with per-skill security justification (policy doc) |
| Execution context | Relative paths from skill root; `<PY>`/`<skill-dir>` placeholders defined once in the Authoring Standard | Claude `${CLAUDE_SKILL_DIR}`, `context: fork`, `!` dynamic injection — **banned in core** (shell-exec + non-portable); adapter notes may mention them as host options, never as requirements |
| Discovery | Directory layout `skills/<category>/<skill>/SKILL.md` | `.claude-plugin/plugin.json` (exists), `.claude-plugin/marketplace.json` (new), `skills.sh.json` + discovery index (new), OpenCode HTTP catalog `index.json` (optional publish target) |
| Install targets | — | Installer-side paths only (`.claude/skills`, `.opencode/skills`, `.agents/skills`, `.factory/skills`, `~/.gemini/antigravity-cli/skills`, …): documented, never vendored into this repo |

## 2. What the harness docs (fetched Phase 2) obligate us to handle

- **Claude Code** extends the spec: `description`+`when_to_use` listing truncated at 1,536
  chars (our ~430-char descriptions are safe; `when_to_use` stays unused in core);
  `allowed-tools` pre-approves tools per skill; `disable-model-invocation` for manual-only
  skills; sandbox/permission checks govern `!` command injection (hence the core ban);
  reserved names (`synced`, `anthropic-skills*`, bundled collisions like `ship`) must be
  avoided by new skills (Authoring Standard §1). Plugin skills are namespaced via
  `.claude-plugin/plugin.json` — our existing manifest, now generated.
- **OpenCode**: ID derives from the **file path**, `name` is display-only (spaces allowed) —
  our `name == directory == ID` triple-identity is the intersection that works everywhere.
  `metadata.opencode/autoinvoke: false` hides from auto-listing (explicit load still works);
  per-skill `skill` permissions (`allow/ask/deny`) are host config, not skill content.
  HTTP catalogs (`index.json` + provider files, version-bumped per change) are an optional
  publish adapter if we ever serve skills over HTTP — same generation source.
- **Codex**: consumes Claude-format plugin marketplaces; ChatGPT workspace import needs
  `.claude-plugin/marketplace.json` plus per-skill `agents/openai.yaml` with
  `interface.display_name`/`short_description` (Trail of Bits evidence). Adapters generated
  only for skills Codex is claimed to support (D5/D10) — generating for all 49 by default is
  cheap and uniform; generate-all, claim-nothing are different decisions (marketplace
  inclusion vs README “supported” wording, evidence-gated).
- **Vercel CLI (`npx skills`)**: the distribution backbone today. Adds `skills-lock.json`
  (per-skill SHA-256 `computedHash`, commit pinning for git sources) on the *user* side —
  our job is documentation + a discovery index (`skills.sh.json`, Vercel-style release
  artifacts if adopted in Phase D). Supports 75+ agents; nothing to vendor.
- **VS Code / Copilot**: spec quickstart verifies `.agents/skills/` as the default scan dir —
  discovery path is standard-evidenced (live activation for *our* skills still untested).
- **FreeBuff**: `.agents/skills/` + explicit `/skill:<name>` per README — explicit-only
  activation is an **adapter constraint**: never design a skill whose value requires natural
  activation if FreeBuff is claimed. **FreeHand**: no authoritative path found in Phase 1;
  adapter status = blocked until a primary source appears. Do not invent a path.

## 3. Generation pipeline (target)

```text
skills/<category>/<skill>/SKILL.md  (+ classification block, Taxonomy §2)
        │
        ▼  scripts/generate_manifests.py  (stdlib, deterministic, sorted)
.claude-plugin/plugin.json        skill list + catalog version
.claude-plugin/marketplace.json   (Codex/ChatGPT, if D10)
skills.sh.json                    (Vercel discovery, if D10)
skills/<…>/agents/openai.yaml     (per-skill, only claimed harnesses)
README catalog table + using-skillbook routing table   (generated sections)
        │
        ▼  CI: regenerate → `git diff --exit-code` must be clean
```

Rules: generation is idempotent and byte-stable (sorted keys, LF); hand-edits to generated
files fail CI; new skill ⇒ one source change + regeneration commit. This kills today's
drift classes (per-skill version fields, README/router duplication) mechanically.

## 4. Claim policy

A harness is called **supported** in user docs only at Evidence level TESTED
(clean-project install → should-trigger + near-miss prompts → trace/file-read observed →
script fixture run), per the protocol in `docs/audit/HARNESS_COMPATIBILITY.md`.
Everything else is “installable (untested)” — wording the README already uses correctly.
Adapter inclusion ≠ support claim.
