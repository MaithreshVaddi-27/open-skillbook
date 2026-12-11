# Skill Audit / New-Skill Proposal Template

Use for reviewing a skill change or proposing a new skill. Attach evidence (commands run,
exit codes); mark anything not run as `UNVERIFIED`.

## Scope

- Skill name / category / change type (new · improve · rewrite · merge · deprecate):
- Decision this skill owns:
- Nearest neighbors + overlap owner:

## Priority score (new skills / major investment)

| Dimension (0–3) | Score | Evidence |
| :--- | :--- | :--- |
| Practical value | | |
| Frequency of use | | |
| Engineering depth (agent gets it wrong unaided) | | |
| Uniqueness vs competitors/local catalog | | |
| Measurability (deterministic check or eval) | | |
| **Total (/15)** | | Build ≥12 · candidate 9–11 · do-not-build ≤8 (Uniqueness 0 ⇒ reference only) |

## Standard checklist

- [ ] Frontmatter: spec keys only; `name` == directory == ID; description ≤600 chars, WHAT+WHEN+`Do not use`, no HOW summary; top-level `compatibility` ≤500; `metadata.version` generated (catalog version)
- [ ] Body: ≤100 lines; Role, Non-Negotiable Rules/gotchas, Workflow with defaults, load-when References index, ≥2 Examples incl. 1 near-miss, Limitations, untrusted-content clause
- [ ] Progressive disclosure: references one level deep, one topic each; assets only where they carry weight
- [ ] Scripts (if any): stdlib-only, `--json`, exit 0/1/2, deterministic, symlink-safe, temp-fixture flag+clean tests, manual fallback documented in body
- [ ] Validation: `validate_skills.py` PASS · `skills-ref validate` PASS or `UNVERIFIED` with reason · umbrella/self-audit unaffected
- [ ] Evals: +1 positive case, +1 near-miss negative in `evals/trigger-cases.jsonl`
- [ ] Catalog sync: manifests regenerated (drift-clean) · README/router rows · `CHANGELOG.md` entry · aliases for merges

## Findings

| Severity | Location | Issue | Required action |
| :--- | :--- | :--- | :--- |

## Verdict

`PASS` / `CONDITIONAL` / `FAIL` — one line: what the skill owns, what evidence supports it, what remains unverified.
