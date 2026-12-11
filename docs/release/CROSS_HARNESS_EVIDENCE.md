# Cross-Harness Evidence — Independent Full Audit

Verdicts use four levels only: **PASS** (live activation evidence),
**FAIL** (evidence of breakage), **BLOCKED** (present but unauthenticated),
**UNVERIFIED** (absent CLI or no evidence). Installer-level placement
(`npx skills` writes the right files) is proven separately from in-host
model invocation and never conflated with it.

Procedure: `python3 scripts/harness_smoke.py --host <h>` installs
`root-cause-debugger` (copy) into a throwaway project at the host's native
project path, runs matching + unrelated prompts headless. Detectors:
structured tool-event (opencode/claude); installed-path reference
(agy/droid — tightened this cycle, D-02).

## Results (macOS, this cycle + prior live runs where detector-compatible)

| Host | CLI present | Project path | Discovery | Invocation (match) | No-invoke (unrelated) | Verdict |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| OpenCode v2.5.1 | yes | `.opencode/skills/` | listed | skill tool event (prior cycle, strict detector) | yes (prior cycle) | **PASS** (prior live run; detector unchanged for this host) |
| Antigravity `agy` 1.5.28 | yes | `.agents/skills/` | found in empty project | loaded-skill **path** reference + workflow language (prior cycle; satisfies tightened D-02 detector) | yes (prior cycle) | **PASS** (prior live run; weaker than tool-event proof) |
| Claude Code 2.1.332 | yes | `.claude/skills/` | init listed skills, run aborted | — | — | **BLOCKED** — `Not logged in · Please run /login` re-verified this cycle. Set credentials + rerun smoke to close |
| Droid 1.31.0 | yes | `.factory/skills/` | — | — | — | **BLOCKED (billing)** — re-probed this cycle: `402 No active subscription found / Payment Required` (was auth-failed prior cycle). Smoke detector fixed to classify as BLOCKED (D-07); smoke not run against a billing-blocked host |
| Codex CLI | **absent** | `.agents/skills/` (vendor doc) | — | — | — | **UNVERIFIED** — per-skill `agents/openai.yaml` adapters exist (50/50) but no marketplace plugin package; folder-install only |
| Cursor | **absent** | `.agents/skills/` | — | — | — | **UNVERIFIED** |
| Gemini CLI | **absent** | `.gemini/skills/` / `.agents/skills/` | — | — | — | **UNVERIFIED** (vendor steers unpaid users to Antigravity CLI) |
| GitHub Copilot | **absent** | `.agents/skills/` / `.github/skills/` | — | — | — | **UNVERIFIED** |
| Freehand 0.1.4 | **yes (new)** | global `~/.freehand/skills/`; project `.agents/skills/` probe negative | global list includes `root-cause-debugger` from global path; temp-project copy NOT listed (`freehand skills`, no model call, this cycle) | not run (would spend model tokens) | — | **UNVERIFIED (activation)**; CLI present + credentials configured (`freehand doctor` OK, auth mode 0o600). Prior "CLI absent" claim superseded. Model call this cycle BLOCKED-infra: connection refused `127.0.0.1:20128` (local gateway down) |
| Freebuff | **absent** | unknown | — | — | — | **UNVERIFIED** — no CLI, no vendor evidence |

No FAIL verdicts: nothing tested is shown broken. BLOCKED ≠ FAIL — auth
state, not catalog defects.

## Installer-level evidence (separate from activation)

`npx skills@1.10.1` via `scripts/distribution_smoke.py`: 9/9 PASS locally
this cycle (~7.7 s) and green on Ubuntu/macOS/Windows in CI runs
48745676054 / 48753435527 / 48754459857. Flags accepted: `claude-code`,
`opencode`, `codex`, `cursor`, `droid`, `gemini-cli`, `github-copilot`,
`antigravity-cli`; canonical `.agents/skills/` layout; invalid agent
rejected loudly. This proves placement, not per-host invocation.

## R4 — Antigravity global path (OPEN, upstream)

Vendor doc: `~/.gemini/antigravity-cli/skills/` (+ alternates). Installer
table: `~/.gemini/config/skills/`. Prior probes inconclusive (fake-HOME
auth loss; real-HOME 240–300 s timeouts; planted files cleaned up and
verified). No new probe this cycle (cost without new information). Safe
guidance: project installs (`.agents/skills/` live-verified). Retest on a
clean machine or when `agy` gains a skills-list subcommand. No
upstream-compatible repo-side resolution exists today.

## R5 — `skills update` hang (OPEN, upstream; reproduced this cycle)

Fresh copy-install succeeded, then
`GIT_TERMINAL_PROMPT=0 npx skills@1.10.1 update root-cause-debugger -y`
(stdin closed) stalled at `Updating root-cause-debugger…` past a 20 s
bound. Workaround verified working: re-run `add`, check lockfile hash
(`docs/distribution/UPDATE_AND_MAINTENANCE.md`). Registry installs untested
for this hang.

## Registry / plugin publishing (R10/R11)

- skills.sh listing **exists** (fetched this cycle):
  `skills.sh/MaithreshVaddi-27/open-skillbook` — 52 skills, 59 installs.
  **Stale:** includes retired `web-motion-engineering`,
  `api-contract-and-security-audit`, `cloud-finops-and-cost-guardrails`;
  missing current `skill-authoring`. GitHub-source installs unaffected.
  Close condition: re-fetch shows 50 incl. `skill-authoring`, retired gone. Re-fetched this cycle: unchanged (52 incl. retired, missing `skill-authoring`, 59 installs).
- Claude plugin manifest valid + installer-proven; marketplace install
  untested. Codex: adapters present, plugin package absent — do not market
  a Codex plugin until packaged and smoked.
