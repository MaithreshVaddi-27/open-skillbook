# Harness Support Matrix

Evidence levels — a harness is only as "supported" as its evidence:

- **Installer-verified** — `npx skills@1.10.1` accepted the `-a` flag and
  landed files in the documented layout, executed on macOS against temp
  dirs (`scripts/distribution_smoke.py`, 9/9 checks, this evaluation).
- **Vendor-doc** — the host's official documentation states the discovery
  path/behaviour, fetched and read during this evaluation.
- **Live-activated (project scope)** — `scripts/harness_smoke.py` proved discovery + match invocation + unrelated non-invocation inside the actual host (OpenCode tool event; Antigravity `agy` loaded-skill path reference). See archived [HARNESS_ACTIVATION_EVIDENCE.md](../archive/v1.8.0/HARNESS_ACTIVATION_EVIDENCE.md) and [CROSS_HARNESS_EVIDENCE.md](../archive/v1.8.0/CROSS_HARNESS_EVIDENCE.md).
- **BLOCKED / UNVERIFIED (live activation)** — hosts without auth/subscription (Claude Code, Droid) or absent CLIs (Codex, Cursor, Gemini CLI, GitHub Copilot, Freebuff) have **no** live activation proof. File placement ≠ activation.

Canonical layout reminder: installer writes one real copy under
`.agents/skills/<name>/` and symlinks (default) or copies (`--copy`) agent
directories to it. Hosts that natively scan `.agents/skills/` need no
agent-specific directory at all.

## Evidence-Gated 5-Stage Status (Generated from `evals/results/harness-*.json`)

<!-- GENERATED_HARNESS_MATRIX:START -->
| Harness | Documented | Installed | Discovered | Activated | Execution-Tested | Evidence |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `opencode` | PASS | PASS | PASS | PASS | PASS | `harness-opencode.json` (v2.6.7 @ `8bf6f25`) |
| `antigravity-cli` | PASS | PASS | PASS | PASS | UNVERIFIED | `harness-antigravity-cli.json` (1.6.5 @ `8bf6f25`) |
| `claude-code` | PASS | PASS | UNVERIFIED | BLOCKED | UNVERIFIED | `harness-claude-code.json` (2.1.352 @ `8bf6f25`) |
| `droid` | UNVERIFIED | UNVERIFIED | UNVERIFIED | UNVERIFIED | UNVERIFIED | no `evals/results/harness-droid.json` |
| `codex` | PASS | PASS | UNVERIFIED | BLOCKED | UNVERIFIED | `harness-codex.json` (0.180.0 @ `8bf6f25`) |
| `cursor` | UNVERIFIED | UNVERIFIED | UNVERIFIED | UNVERIFIED | UNVERIFIED | no `evals/results/harness-cursor.json` |
| `gemini-cli` | UNVERIFIED | UNVERIFIED | UNVERIFIED | UNVERIFIED | UNVERIFIED | no `evals/results/harness-gemini-cli.json` |
| `github-copilot` | UNVERIFIED | UNVERIFIED | UNVERIFIED | UNVERIFIED | UNVERIFIED | no `evals/results/harness-github-copilot.json` |
<!-- GENERATED_HARNESS_MATRIX:END -->

## Discovery Paths & Manual Verification Steps

| Harness | `-a` flag | Project discovery | Global discovery | Evidence | In-host smoke still needed |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Claude Code | `claude-code` | `.claude/skills/<name>/SKILL.md` (symlinked folders supported) | `~/.claude/skills/` | Installer-verified + vendor-doc; live smoke **BLOCKED** (logged out in audit env) | Log in and run `harness_smoke.py --host claude` |
| OpenCode | `opencode` | `.opencode/skills/` native; `.claude/skills/`, `.agents/skills/` compat | `~/.config/opencode/skills/` native; `~/.claude/skills/`, `~/.agents/skills/` compat | Installer-verified + vendor-doc + **PASS (project scope)** via `skill` tool event (`root-cause-debugger` only) | Multi-skill + execution-verifier runs |
| Codex CLI | `codex` | `.agents/skills/` (walked CWD → repo root) | `~/.agents/skills/` (vendor-doc; **not** `~/.codex/skills/`) | Installer-verified + vendor-doc (symlinked folders followed; duplicate names both listed) | `$skill` mention + implicit match on description |
| Cursor | `cursor` | `.agents/skills/` | `~/.cursor/skills/` | Installer-verified; vendor doc page redirected off-site during evaluation → discovery path from installer table only | Confirm `.agents/skills/` scan in current Cursor build |
| Droid (Factory) | `droid` | `.factory/skills/` native; `.agents/skills/**` compat | `~/.factory/skills/` native; `~/.factory/skills/` compat | Installer-verified + vendor-doc; live smoke **BLOCKED** (402 no active subscription) | Set `FACTORY_API_KEY` / subscription and run `harness_smoke.py --host droid` |
| Gemini CLI | `gemini-cli` | `.gemini/skills/` or `.agents/skills/` (alias wins in-tier) | `~/.gemini/skills/` or `~/.agents/skills/` | Installer-verified + vendor-doc (`/skills list`, `/skills reload`, consent prompt). Note: vendor now steers unpaid users to Antigravity CLI | `/skills list` shows skill; activation prompts for consent |
| GitHub Copilot | `github-copilot` | `.agents/skills/` or `.github/skills/` | `~/.copilot/skills/` | Installer-verified + vendor-doc (Copilot CLI/app/VS Code surfaces) | Skill appears in Copilot CLI `/skills` (VS Code paths may differ — verify in your surface) |
| Antigravity CLI | `antigravity-cli` | `.agents/skills/` | **Conflict:** vendor doc lists `~/.gemini/antigravity-cli/skills/` (+ `~/.gemini/antigravity/skills/`, `~/.gemini/skills/`); installer table lists `~/.gemini/config/skills/` | Installer-verified + vendor-doc + **PASS (project scope, path ref)** (`root-cause-debugger` only); **global path UNVERIFIED due to conflict** — prefer project installs | Resolve global dir (`R4`) + tool-event / execution-verifier smoke |
| Freebuff | *(none verified)* | Hypothesised `.agents/skills/` only — **no vendor evidence gathered** | — | **UNVERIFIED entirely.** No installer flag found; do not treat README mentions elsewhere as support | Manual copy to `.agents/skills/`, then confirm the host lists/invokes it |
| FreeHand | *(none verified)* | Unknown — no vendor documentation located in this evaluation | — | **UNVERIFIED entirely** | Same manual-confirm procedure; report findings before claiming support |
| Other agents | `'*'` / picker | Installer-detected agents only | — | Installer rejects unknown `-a` values loudly (exit 1 + valid list) | Per-agent smoke as above |

## Feature compatibility (from installer/vendor docs)

Our 68 skills deliberately avoid host-specific frontmatter: no
`allowed-tools`, no `context: fork`, no hooks. They use only spec fields
(`name`, `description`, `license`, `compatibility`, `metadata.version`) plus
plain markdown bodies and optional stdlib Python scripts — the portable
intersection. Consequences:

- Skills relying on Claude-only `context: fork` subagent execution **do not
  exist** in this catalog; nothing degrades silently elsewhere.
- `agents/openai.yaml` (generated per skill) is consumed by Codex/ChatGPT
  hosts for display metadata and `allow_implicit_invocation`; other hosts
  ignore the folder. It is generated, never hand-edited (drift-checked in CI).
- Script helpers run under the *user's* Python; hosts without Python still
  load the skill body and use its documented manual fallback.

## Plugin distribution

- **Claude Code plugin:** `.claude-plugin/plugin.json` (generated, version
  synced by `scripts/generate_manifests.py --check`). Evidence: manifest
  validity checked in CI; live marketplace install **UNVERIFIED**.
- **Codex plugins:** vendor-doc says reusable distribution should be
  packaged as a plugin; this repo currently distributes via `npx skills`
  folder installs. No Codex plugin package is published — do not claim one.
- **skills.sh / `npx skills` registry:** discovery smoke (`add . --list` →
  "Found 68 skills") runs in CI on Linux and was executed live on macOS against `8bf6f25` (**68 skills**). Live activation evidence JSONs are stored under `evals/results/harness-*.json` and validated by `scripts/render_harness_matrix.py --check`. Live listing exists at
  `skills.sh/MaithreshVaddi-27/open-skillbook` but was **stale** at last check
  (52 skills incl. 3 retired, missing `skill-authoring`; see `R10`).

## How to upgrade a harness from UNVERIFIED

1. Install one skill in a disposable project for that host (project scope).
2. Restart/reload the host per its docs; confirm the skill is listed.
3. Send a prompt matching the skill's description; confirm invocation.
4. Send an unrelated prompt; confirm it does **not** invoke.
5. Record host version + date against this row (PR welcome).
