# Architecture Decision Records (ADR) Lifecycle

## 1. When to Write an ADR (and When NOT To)

- **Write an ADR when:** choosing database/queue/auth engines, defining cross-service contracts or tenancy models, adopting a major framework, or making a deliberate tradeoff engineers 6 months later will otherwise think is `"legacy technical debt"`.
- **Do NOT write an ADR for:** routine refactors, naming conventions, local library helpers, or temporary bugfixes.

---

## 2. Concise ADR Anatomy (`docs/adr/NNNN-kebab-title.md`)

Keep ADRs scannable (`<= 80–120` lines):
1. **Header:** `# ADR-NNNN: <Title>`, `**Date:** YYYY-MM-DD`, `**Status:** Proposed | Accepted | Deprecated | Superseded by ADR-MMMM`.
2. **Context:** 3–5 concrete sentences stating business/technical forces and constraints.
3. **Decision:** Clear active-voice statement of what was chosen.
4. **Alternatives Considered & Rejected:** At least 2 concrete alternatives with exact technical reason rejected.
5. **Consequences & Revisit Trigger:** Positive + negative trade-offs accepted, AND the measurable condition (`throughput > X`, `team count > Y`) that should reopen this decision.
