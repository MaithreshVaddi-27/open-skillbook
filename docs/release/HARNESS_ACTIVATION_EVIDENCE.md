# Harness Activation Evidence

Reproducible procedure: `scripts/harness_smoke.py` installs
`root-cause-debugger` (copy) into a throwaway project at each host's native
project skill path, then runs headless with (1) a discovery+matching-task
prompt and (2) an unrelated prompt. Invocation requires a structured
skill-tool event (OpenCode/Claude) or explicit loaded-skill reference
(Antigravity/Droid text). Raw JSON evidence was captured per run during
this evaluation; rerun the script to reproduce.

## Results (macOS, 2026-12-11)

| Host | Project path tested | Discovery | Invocation on match | No invocation on unrelated | Verdict |
| :--- | :--- | :--- | :--- | :--- | :--- |
| OpenCode (present) | `.opencode/skills/` | ✅ listed | ✅ `skill` tool event for `root-cause-debugger` | ✅ (haiku prompt, no skill event) | **PASS — live-verified** |
| Antigravity CLI `agy` (present) | `.agents/skills/` | ✅ found in empty project | ✅ response references `.agents/skills/root-cause-debugger` and follows its workflow language | ✅ haiku only | **PASS — live-verified** (detection via loaded-skill reference in JSON response, weaker than tool-event proof) |
| Claude Code (present, not logged in) | `.claude/skills/` | ⚠️ init event listed skills, but run aborted | — | — | **UNVERIFIED — auth unavailable** (`Not logged in · Please run /login`; exit 2 from smoke script). Vendor-doc path + symlink support stand; activation unproven here |
| Droid (present, no credentials) | `.factory/skills/` | — | — | — | **UNVERIFIED — auth unavailable** (`Authentication failed… FACTORY_API_KEY`; exit 2) |
| Codex CLI | `.agents/skills/` (vendor-doc) | — | — | — | **UNVERIFIED — CLI absent** on this machine |
| Cursor | `.agents/skills/` (installer table) | — | — | — | **UNVERIFIED — CLI absent**; vendor doc redirected off-site during docs phase |
| Gemini CLI | `.agents/skills/` alias (vendor-doc) | — | — | — | **UNVERIFIED — CLI absent** (and vendor now steers unpaid users to Antigravity CLI) |
| GitHub Copilot | `.agents/skills/` / `.github/skills/` (vendor-doc) | — | — | — | **UNVERIFIED — CLI absent** |
| Freebuff / FreeHand | unknown | — | — | — | **UNVERIFIED — no CLI, no vendor evidence gathered** |

## R4 — Antigravity global-path conflict (investigation result)

Vendor doc lists `~/.gemini/antigravity-cli/skills/` (plus
`~/.gemini/antigravity/skills/`, `~/.gemini/skills/`); the `npx skills`
installer table lists `~/.gemini/config/skills/`. Probes this evaluation:

- Faked-HOME installs into each candidate dir: **inconclusive** — `agy`
  under a fake HOME loses its authentication (auth lives in the real HOME),
  all runs `authentication required`.
- Real-HOME installs of a unique skill (`skill-authoring`, planted and
  cleaned up after): **inconclusive** — matching/list prompts timed out at
  240–300 s against the machine's very large pre-existing global skill
  catalog. No evidence either way; nothing was left behind (cleanup verified).
- **Project path `.agents/skills/` is live-verified** (table above).

Guidance stands: prefer project installs for Antigravity; treat global-dir
choice as unresolved upstream ambiguity, retest when the catalog is small
or the CLI gains a skills-list subcommand (none exists today).

## R5 — `skills update` hang on local-path installs (reproduced)

Fresh copy-install into a temp project, then
`GIT_TERMINAL_PROMPT=0 npx skills@1.10.1 update root-cause-debugger -y`
with stdin closed: stalls at `Updating root-cause-debugger…` past 45 s
(also observed >120 s previously). Not a credential prompt. Root cause is
inside the upstream CLI's handling of `sourceType: local` updates;
repository-owned files cannot fix it. Workaround (documented in
`docs/distribution/UPDATE_AND_MAINTENANCE.md`): re-run `add` to refresh,
verify via lockfile hash. Registry installs were not tested for this hang.

## Installer-level evidence (unchanged, still valid)

`scripts/distribution_smoke.py` 9/9 on macOS + CI-green on
Ubuntu/macOS/Windows (run 48746076460): flags `claude-code`, `opencode`,
`codex`, `cursor`, `droid`, `gemini-cli`, `github-copilot`,
`antigravity-cli` accepted; canonical `.agents/skills/` layout; invalid
agent rejected loudly. Installer placement is proven; per-host model
invocation is proven only where this table says PASS.
