# RAG Architecture & Retrieval Audit Template

```markdown
# RAG & Retrieval Audit Report

- **Target:** `<files, pipeline, or eval fixture>`
- **Mode:** `Audit (Read-Only) | Design | Optimize`
- **Retrieval Stack:** `<Vector store, lexical engine, chunker, reranker>`
- **Evaluation Tool:** `<scripts/eval_retrieval.py | Custom Suite | Static Only>`

---

## Critical Security & Integrity Gates (`P0` / `P1`)

| Severity | Gate | Observed Evidence (`file:line` or metric) | Remediation |
| :---: | :--- | :--- | :--- |
| `P0/P1` | `<Tenant ACL Filter / Prompt Isolation / Sync Deletion>` | `<evidence>` | `<fix>` |

---

## Retrieval & Corpus Diagnostics

| Metric / Check | Observed Value | Status (`PASS | FAIL | UNVERIFIED`) | Notes |
| :--- | :--- | :---: | :--- |
| `Tenant Leak Count` | `<0 / count>` | `<status>` | `<pre-filter scope>` |
| `Recall@K` (`K=...`) | `<0.000>` | `<status>` | `<dataset size>` |
| `MRR` | `<0.000>` | `<status>` | `<ranking sharpness>` |
| `NDCG@K` | `<0.000>` | `<status>` | `<multi-doc ordering>` |
| `Chunk Hygiene (empty/dup/missing metadata)` | `<counts>` | `<status>` | `<ingestion impact>` |

---

## Prioritized Pipeline Improvements
1. **Indexing & Chunking:** `<exact changes>`
2. **Hybrid Search & Reranking:** `<exact changes>`
3. **Grounding, Refusal & Evals:** `<exact changes>`
```
