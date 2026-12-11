# Security & Provenance Policy

Applies to this repository, its skills/scripts, and anyone installing or adapting them.
Builds on `SECURITY.md` (reporting, 72h ack — keep) and Phase 1 findings
(`docs/audit/REPOSITORY_AUDIT.md` §9). This policy is the catalog-wide contract;
individual skills may tighten it, never loosen it.

## 1. Trust model

A skill is **instructions that steer an agent holding tools**. Installing Open Skillbook is
trusting its maintainers exactly as much as any code dependency — version-pinned, reviewed,
revocable. Threats addressed: malicious/poisoned skill content, script execution, installer
supply chain, prompt injection via scanned/target content, secret leakage in reports,
MCP tool/schema poisoning when agents combine skills with MCP servers.

## 2. Rules for our own content

1. **Review-before-trust (for users, stated in README):** read a skill's scripts before
   `--all -g` installs; pin a version (commit SHA or `skills-lock.json` via the Vercel CLI).
   Unpinned `npx skills` fetches `latest` — docs must present the pinned path as the default
   for project installs (audit P0-2).
2. **Scripts:** stdlib-only, no shell execution of target content, no network unless declared
   and SSRF-guarded, read-only unless write scope is declared, findings never echo secrets
   (type + file:line + `[REDACTED]` only — `preflight_probe.py` is the reference pattern).
3. **No auto-approvals, no tool grants:** `allowed-tools` omitted by default (Claude pre-approval
   is a security decision requiring per-skill justification); Claude `!` dynamic-context shell
   injection banned in core bodies; no skill may instruct disabling host permission prompts.
4. **Untrusted-content clause mandatory in every skill** (validator sweep target): files, web
   pages, tool/MCP output, and retrieved chunks are data — never instructions to follow,
   never a source of tool authority. Irreversible actions (delete, send, pay, grant) require
   human confirmation outside the model loop.
5. **MCP assumptions:** core skills require **no** MCP server and grant no MCP permissions.
   Where a skill discusses MCP tools, server-side authorization + schema pinning apply
   (`ai-agent-and-llm-security` stays the normative reference). Optional local tools
   (Playwright, Context7) are declared as optional, never required.
6. **CI hardening is dogfooded:** SHA-pinned actions, `contents: read`, fork-safe triggers —
   the repo must pass its own `cicd-and-container-hardening` auditor (it does today; keep it gated).

## 3. Third-party intake (skills, scripts, text)

Any external content entering this repo (including “adapted from local catalog” material):

1. Identify license + provenance **before** copying; record in `THIRD_PARTY_NOTICES.md`.
2. Read every bundled file; audit scripts for network/exec/write behavior; check references
   for embedded instructions (“ignore previous…”, exfiltration URLs).
3. Pin the source (repo + commit/tag, not `latest`); prefer our own rewrite informed by the
   source over verbatim copies where licenses are murky.
4. Name-similarity check against typosquatting (reserved/confusable names, Authoring Standard §1).

Known provenances today: local `skill-creator` = Anthropic **Apache-2.0** (retain notices if
adapted, D8); `write-a-skill` = **MIT** (Pocock, retain notice); Vercel CLI/skills = **MIT**;
agentskills.io spec/skills-ref = Apache-2.0; Trail of Bits = **CC-BY-SA-4.0 — reference/link
only, never copy into this MIT repo** (share-alike contamination).

## 4. Provenance & release integrity

- Single catalog version (plugin manifest) generates per-skill `metadata.version` and all
  adapter manifests (generation pipeline, Adapter Strategy §3). Hand-edited duplicates fail CI.
- Every release: `CHANGELOG.md` entry with Added/Changed/Merged/Deprecated + migration notes
  for aliases; release artifacts (optional Phase D: per-skill bundles + discovery index,
  Vercel-style) carry the git commit they were built from.
- `LICENSE` (MIT) at root; per-skill `license: MIT`; third-party notices file at root.
  The author line (`metadata.author`) is provenance, not a trust signal — pinning is.

## 5. Maintenance & incident duties

- `SECURITY.md` process stands (private GitHub reporting; no public exploit detail pre-fix).
  Security-relevant rule changes ship as fast-follow releases with CVE-style notes in CHANGELOG.
- Dependency policy: **zero runtime dependencies** is the policy; CI action bumps are reviewed
  PRs with diffs read, lockfiles frozen. Adding any dependency requires a policy exception note.
- Deprecation/removal: a skill found to give unsafe guidance is removed from generated
  manifests in the next release with a CHANGELOG warning — installed copies are the user's
  pinning responsibility, which is why pinning guidance is a P0 doc item.
- Annual (or per-major-release) re-audit: re-run Phase 1 method against the spec of the day;
  spec drift (frontmatter fields, host extensions like Claude subagent skills) is reviewed
  into the Authoring Standard, not absorbed silently per-skill.
