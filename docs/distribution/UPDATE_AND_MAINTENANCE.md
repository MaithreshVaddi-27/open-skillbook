# Update and Maintenance

How installed copies stay current, how duplicates are detected, and how to
remove everything cleanly. One canonical source
(`skills/<category>/<skill-name>/` in this repo); installs are disposable
projections of it.

## Update

Registry/GitHub installs:

```bash
npx skills update                 # everything installed (project or global per flags)
npx skills update -p -y           # project scope
npx skills update -g -y           # global scope
npx skills update <skill-name>    # one skill
npx skills upgrade -g -y          # `upgrade` is an alias for `update`
```

New skills added upstream in a later release are **not** pulled by `update`
alone for skills you never installed — re-run `add` with `--skill '*'` (or
pick interactively) to adopt additions.

**Known limitation (measured, macOS):** `npx skills update <name>` against a
*local-path* install (source = a filesystem path, as in this evaluation's
temp-dir tests) stalls after printing `Updating <name>…` — observed >120 s
with no completion. For local-path installs, update by re-running `add`
(same flags); it overwrites and refreshes the lock hash. Registry installs
were not tested for this hang. Do not kill-and-retry blindly: check
`skills-lock.json`'s hash afterwards to confirm the refresh landed.

For `--copy` installs, `update` or re-`add` both rewrite files (there is no
link to propagate through). For symlink installs, updating the canonical
`.agents/skills/<name>/` copy updates every linked agent directory at once.

## Version consistency

Three version surfaces, one source of truth:

| Surface | Value | Checked by |
| :--- | :--- | :--- |
| `.claude-plugin/plugin.json` `version` | catalog version (`1.9.0`) | `scripts/generate_manifests.py --check` in CI + tests |
| Every `SKILL.md` frontmatter `metadata.version` | same catalog version | same generator (drift = CI failure) |
| `catalog.json` `version`, `pyproject.toml` `version` | same catalog version | kept in sync at release time (`docs/CATALOG.md` regenerated) |
| `skills-lock.json` (user installs) `computedHash` per skill | content hash of installed copy | installer; compare after update/re-add |

If `--check` fails, run `python3 scripts/generate_manifests.py` (`py -3` on Windows) and commit
the regenerated `plugin.json`, `docs/CATALOG.md`, per-skill `agents/openai.yaml`, and version
stamps together. Never hand-edit generated files.

## Duplicate detection

The installer has no cross-source duplicate registry; hosts resolve
duplicates by precedence, and the lockfile is the record of what *this*
installer placed:

| Situation | Behaviour |
| :--- | :--- |
| Re-`add` same skill, same scope | Overwrites in place; lock hash refreshed (verified: duplicate add exits 0) |
| Same skill project + global | Both exist; project wins in OpenCode/Codex/Droid/Claude precedence. Remove the scope you don't want |
| Same name from another source (e.g. a manually copied skill with the same directory name) | Host-dependent: Codex lists both; OpenCode later sources override earlier; Droid keeps one effective + shows others overridden; Claude Code resolves by location priority. Use the host's skill manager (`/skills`) to see the winner |
| Manual (offline) copies | Invisible to the installer/lock — duplicates with installer copies are resolved only by host precedence. Prefer one method per skill |

To audit duplicates: `npx skills list` (project) and `npx skills list -g`,
then compare directory names against the host's own skill list.

## Remove

```bash
npx skills remove <name> -y            # project scope
npx skills remove <name> -g -y         # global scope
npx skills remove --all -y             # every tracked install, both scopes' links
npx skills remove -a claude-code <name> -y   # one agent's link only
```

Remove deletes the canonical copy and its agent links and empties the
skill's lock entry (verified end-to-end in the smoke test). Manual-copy
installs are removed by deleting their folders.

## Maintainer checklist (this repo)

1. `python3 scripts/generate_manifests.py` (`py -3` on Windows) after any skill/version change.
2. `python3 scripts/validate_skills.py && python3 evals/score_ablation.py && python3 scripts/trigger_eval.py --runner lexical --check-coverage && python3 evals/runners/run_ablation.py --mode verify-only && python3 evals/runners/run_ablation.py --mode reference && python3 scripts/generate_manifests.py --check && python3 scripts/render_harness_matrix.py --check && python3 scripts/audit_project.py . && python3 skills/security/cicd-and-container-hardening/scripts/audit_pipeline_and_docker.py . && python3 -m unittest discover -s tests -q`
3. `python3 scripts/distribution_smoke.py` locally (macOS) — plus CI's
   Linux/Windows cells once the tree is pushed.
4. Bump catalog version in lockstep: generator stamps all skills + plugin
   manifest from one value; update `CHANGELOG.md` in the same change.
5. Adding a harness claim requires installer evidence + the in-host smoke
   in [HARNESS_SUPPORT_MATRIX.md](HARNESS_SUPPORT_MATRIX.md) — update that
   row's evidence level in the same PR, never ahead of the test.
