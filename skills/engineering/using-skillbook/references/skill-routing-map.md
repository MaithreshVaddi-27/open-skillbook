# Multi-Skill Composition Map

Pair skills in dependency order so architecture decisions hold before writing tests or running final verification:

| Workflow Goal | Recommended Skill Sequence |
| :--- | :--- |
| **Ambiguous Spec / Legacy Monolith Split** | `spec-grilling-and-safe-refactor` -> (`database-and-migration-safety` / `feature-flags-and-experimentation` if cutover) -> `behavioral-test-and-mutation-audit` -> `change-verification-gate` |
| **New Web UI / Landing / Dashboard** | `design-tokens-architect` -> `ui-ux-laws` + `aria-widgets-and-keyboard-a11y` + `responsive-and-i18n-layout` + `ux-writing-and-microcopy` -> `frontend-state-and-data-fetching` + `web-performance-and-cwv` -> (`web-data-viz-and-dashboards` / `web-motion-engineering` if used) -> `e2e-and-browser-testing` -> `website-launch-readiness` |
| **New Backend API + DB + Uploads / Streams** | `api-contract-and-security-audit` -> `database-and-migration-safety` -> (`auth-session-and-rbac-architect` / `file-uploads-and-storage-safety` / `realtime-streaming-and-ws` / `payments-ledger-and-billing-safety` / `resilient-backend-workflows`) -> `behavioral-test-and-mutation-audit` -> `change-verification-gate` |
| **New AI / RAG Feature** | `rag-and-retrieval-architect` + `agent-context-and-tool-design` + `llm-eval-and-structured-outputs` + `ai-agent-and-llm-security` -> (`realtime-streaming-and-ws` for SSE streams) -> `observability-and-slo-engineering` -> `behavioral-test-and-mutation-audit` -> `change-verification-gate` |
| **New CLI / Developer Tool** | `cli-and-sdk-ergonomics` -> `data-correctness-and-invariants` -> `behavioral-test-and-mutation-audit` -> `change-verification-gate` |
| **Production Bug / Outage Triage** | (`incident-postmortem-and-runbooks` if active SEV) -> `root-cause-debugger` -> (`database-and-migration-safety` / `performance-and-concurrency-laws` / `resilient-backend-workflows`) -> `behavioral-test-and-mutation-audit` -> `change-verification-gate` |
| **Pre-Release / Infra, Security & Repo Polish** | `cicd-and-container-hardening` + `iac-and-kubernetes-hardening` + `zero-slop` + `change-verification-gate` |
