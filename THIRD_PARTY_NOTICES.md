# Third-Party Notices & Provenance

Open Skillbook is MIT-licensed (see `LICENSE`). The following upstream works informed
this repository. No third-party code is bundled beyond the adaptations noted; verbatim
copies, where they exist, retain their notices in the files named.

## Influences and adaptations

- **Anthropic `skill-creator`** (github.com/anthropics/skills) — Apache License 2.0.
  The authoring workflow in `skills/engineering/skill-authoring/` (scope → draft →
  review every bundled file → validate & exercise → package) is adapted from it.
  Text was rewritten for this repository's standard; the Apache-2.0 terms apply to
  adapted material.
- **Matt Pocock `write-a-skill`** — MIT License. Description-design rules (imperative
  WHAT + WHEN, trigger phrases, ≤1,024 chars, no HOW-summary) adapted into
  `docs/architecture/SKILL_AUTHORING_STANDARD.md` and `skill-authoring`.
- **Agent Skills specification** (agentskills.io) — Apache License 2.0. This
  repository's format follows the spec; `scripts/validate_skills.py` is an original
  stricter checker, not a copy of `skills-ref`.
- **Vercel Labs `skills` CLI** (github.com/vercel-labs/skills) — MIT License. Used as
  the distribution/installer tool at install time; not bundled or vendored here.
- **`effective-agent-skills`** (local catalog synthesis) — concepts only
  (progressive disclosure, determinism-in-code); no text copied.

## Reference-only (no content copied)

- **Trail of Bits skills** (github.com/trailofbits/skills) — CC-BY-SA-4.0.
  **Linked/referenced only.** Share-alike terms prohibit copying its text or scripts
  into this MIT repository; none were copied.
- **Vercel Agent Skills** (react-best-practices, web-design-guidelines, etc.) — MIT.
  Referenced as the standard for framework-specific rules this catalog deliberately
  does not duplicate (`docs/architecture/PRIORITIZED_SKILL_CATALOG.md`).

## Provenance rule

New external material enters only through the intake procedure in
`docs/architecture/SECURITY_AND_PROVENANCE_POLICY.md` §3 (license identification,
full-file review, commit pinning, entry in this file) before it lands.
