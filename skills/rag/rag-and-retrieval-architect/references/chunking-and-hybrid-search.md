# Chunking, Metadata & Hybrid Retrieval Playbook

## 1. Structure-Aware Chunking (Never Blind Fixed-Size Cuts)

| Document Type | Recommended Unit & Overlap | Critical Preservation Rule |
| :--- | :--- | :--- |
| **Markdown / Docs** | Split by `H1`/`H2`/`H3` first, then paragraphs (`300–600` tokens, `10–15%` overlap) | Prepend section breadcrumb (`"Auth > OAuth PKCE"`) to every child chunk. |
| **Source Code** | AST / function / class boundaries (`20–80` lines) | Keep file path, symbol signature, and docstring attached. |
| **Tables / Pricing / Specs** | Keep intact as a single structured chunk or Markdown/JSON record | Never split table headers from rows. |
| **PDFs / Scans** | Page/layout-block aware extraction before chunking | Preserve page number + table structure; fall back to OCR/vision only when text layer is missing/garbled. |

---

## 2. Mandatory Chunk Metadata Contract

Every stored vector/document chunk should carry filterable metadata:

```json
{
  "doc_id": "runbook-auth-04",
  "chunk_id": "runbook-auth-04#003",
  "tenant_id": "acme",
  "acl_principals": ["role:support", "team:eng"],
  "source_uri": "docs/runbooks/auth.md#token-rotation",
  "updated_at": "2026-11-01T00:00:00Z",
  "embedding_version": "embed-v2"
}
```

- **Deletion & Sync Rule:** Store `content_hash` + `doc_id` so updating or deleting a source document removes *all* stale child chunks before/during upsert.
- **Embedding Version Isolation:** Never mix vectors from different embedding models or dimensions in one index namespace; migrate via a new collection/partition + alias swap.

---

## 3. Hybrid Search, RRF & Reranking Pipeline

1. **Pre-Filter First:** Apply `tenant_id` / `acl_principals` / freshness (`updated_at`) filters inside the DB query engine.
2. **Dual Candidate Generation:**
   - **Lexical (`BM25` / Postgres `tsvector` / FTS):** Captures exact IDs, SKUs, acronyms, error codes, and names.
   - **Dense Vector (`HNSW` / `IVFFlat`):** Captures semantic paraphrases and conceptual matches.
3. **Reciprocal Rank Fusion (`RRF`):** Combine ranked lists cleanly without fragile score calibration:
   - `rrf_score(d) = sum(1 / (60 + rank_i(d)))` across lexical and dense lists.
4. **Reranking & Context Budget:**
   - Fetch `25–50` candidates -> Cross-encoder or lightweight reranker -> keep top `5–8` distinct parent sections (`<=` target token budget).
   - Deduplicate near-identical chunks from the same `doc_id` unless adjacent context is needed.
