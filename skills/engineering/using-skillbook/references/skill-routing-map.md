# Multi-Skill Composition Map

Pair skills in dependency order so architecture decisions hold before writing tests or running final verification:

| Workflow Goal | Recommended Skill Sequence |
| :--- | :--- |
| **New Web UI / Landing / Dashboard** | `design-tokens-architect` -> `ui-ux-laws` + `responsive-and-i18n-layout` + `ux-writing-and-microcopy` -> (`web-data-viz-and-dashboards` / `web-motion-engineering` if used) -> `website-launch-readiness` |
| **New Backend API + DB Feature** | `api-contract-and-security-audit` -> `database-and-migration-safety` -> (`auth-session-and-rbac-architect` / `payments-ledger-and-billing-safety` / `resilient-backend-workflows`) -> `behavioral-test-and-mutation-audit` -> `change-verification-gate` |
| **New AI / RAG Feature** | `rag-and-retrieval-architect` + `ai-agent-and-llm-security` -> `observability-and-slo-engineering` -> `behavioral-test-and-mutation-audit` -> `change-verification-gate` |
| **Production Bug / Outage Triage** | `root-cause-debugger` -> (`database-and-migration-safety` / `performance-and-concurrency-laws` / `resilient-backend-workflows`) -> `behavioral-test-and-mutation-audit` -> `change-verification-gate` |
| **Pre-Release / Security & Repo Polish** | `cicd-and-container-hardening` + `zero-slop` + `change-verification-gate` |
