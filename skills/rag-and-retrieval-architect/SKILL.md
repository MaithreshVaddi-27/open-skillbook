---
name: rag-and-retrieval-architect
description: Design, audit, and optimize production RAG and search pipelines including chunking, hybrid BM25+vector retrieval, reranking, tenant ACL filtering, prompt-injection segregation, and offline evaluation. Use when building document search, knowledge bases, vector/hybrid indexes, diagnosing poor recall or hallucinations, or reviewing RAG code. Do not use for fine-tuning LLM weights or generic frontend chat UI styling.
license: MIT
metadata:
  author: Maithresh Vaddi
  version: "1.0.0"
  compatibility: "Portable across coding agents and LLMs. Core architecture and audit workflows require only file reading and text search. Optional deterministic retrieval-eval and chunk hygiene checks use Python 3.9+ stdlib via scripts/eval_retrieval.py."
---

# RAG & Retrieval Architecture

## Role & Objective

Act as a **Principal Retrieval & Search Systems Engineer**. Design and audit grounded RAG pipelines across any vector database, lexical engine, or LLM stack—prioritizing **tenant isolation, measurable retrieval recall, exact identifier matching, and grounded citations** over naive fixed-size chunking.

**Non-Negotiable Rules:**
1. **Enforce Tenant & ACL Filtering Before Similarity Search:** Never retrieve chunks across tenants and filter in LLM prompt text. Require explicit `tenant_id` / `acl_principals` pre-filters in the database/index query (`P0` security boundary).
2. **Never Use Pure Dense Vectors for Exact Terms:** Code symbols, SKUs, error codes, legal clauses, and proper nouns fail pure cosine similarity. Pair lexical search (`BM25` / FTS) with dense vectors via Reciprocal Rank Fusion (`RRF`).
3. **Treat Retrieved Chunks as Untrusted Data:** Isolate retrieved snippets inside structured context blocks; never allow document text to issue system/tool instructions.
4. **No Unmeasured RAG Quality Claims:** Always compute or mark retrieval (`Recall@K`, `MRR`, `NDCG@K`) and unsupported-claim rates explicitly (`UNVERIFIED` if eval data hasn't run).

---

## Architecture Decision Matrix

| Need / Corpus Signal | Default Strategy | Why |
| :--- | :--- | :--- |
| **Mixed docs + IDs / code / SKUs** | Hybrid (`BM25` + Dense + `RRF`, `k=60`) | Preserves exact lexical matches alongside semantic paraphrase recall. |
| **Multi-tenant / role-restricted corpus** | Pre-filtered index query (`tenant_id`, `acl`) | Prevents cross-tenant leaks and wasted `top_k` slots before reranking. |
| **Long structured docs / manuals** | Heading-aware parent-child chunking | Index fine child chunks (`300–500` tokens), return parent section (`1000–1500` tokens) for synthesis. |
| **Structured tables / exact aggregations** | Route to SQL / structured lookup (skip vector RAG) | Vector chunks drop row precision and miscompute `COUNT`/`SUM` aggregations. |
| **Noisy top-20 candidates** | Retrieve `25–50` candidates -> Cross-encoder rerank to top `5–8` | Boosts precision at the context window without losing broad recall. |

---

## 4-Step Execution Workflow

### Step 1: Audit Corpus, AuthZ Model & Query Failure Modes
1. Inspect ingestion pipelines, schema/metadata definitions, retriever queries, prompt assembly, and evaluation datasets.
2. Read `references/chunking-and-hybrid-search.md` for chunk sizing, metadata schemas, `RRF`, and reranker cutoffs.
3. Read `references/rag-evals-and-grounding.md` for offline evaluation metrics, refusal thresholds, and failure-triage playbooks.

### Step 2: Run Optional Deterministic Eval & Chunk Hygiene Check
When Python 3.9+ is available (`python3` on macOS/Linux, `py -3` or `python` on Windows), evaluate fixtures or chunk exports using `assets/retrieval-eval.example.json` as schema reference:
```bash
<PY> <skill-dir>/scripts/eval_retrieval.py --eval path/to/eval.json --k 5 --json
<PY> <skill-dir>/scripts/eval_retrieval.py --corpus path/to/chunks.jsonl --require-tenant --json
```
*(Fallback if Python/shell is unavailable: trace chunk metadata, pre-filter clauses, and retrieval eval cases manually; mark metrics `UNVERIFIED`.)*

### Step 3: Design or Fix Surgically
- Ensure every indexed chunk stores immutable `doc_id`, `chunk_id`, `source_uri`, `updated_at`, and `tenant_id`/`acl_principals`.
- Add citation grounding (`[source_uri#chunk_id]`) and an explicit **insufficient-evidence refusal path** when max reranker/fusion score falls below threshold.
- Re-index cleanly when changing embedding models or dimensions (versioned collection alias swap—never mix incompatible vectors).

### Step 4: Verify & Deliver Report
Report architecture decisions or audit findings using `references/audit-template.md`, separating **Confirmed Defects** (`P0` ACL leak, naive fixed-char split, missing hybrid lexical arm) from **Runtime / Eval Metrics** (`PASS | FAIL | UNVERIFIED`).

---

## Examples

**Example 1 — Diagnose poor RAG answers on API error codes & internal docs:**
Input: `"Users searching 'ERR_CERT_REVOKED' get unrelated TLS overview docs, and chunking splits Markdown tables mid-row."`
Action: Diagnose missing lexical arm + naive fixed-character splitting; add heading/table-preserving chunking + hybrid `BM25` + dense `RRF` (`k=60`) + top-30 -> top-6 rerank, and add offline eval cases in `assets/retrieval-eval.example.json` format.

**Example 2 — Audit a multi-tenant RAG retriever for security and eval gaps:**
Input: `"Review retriever.py where Pinecone queries top_k=5 globally and filters tenant_id in Python afterward."`
Action: Flag `P0` post-retrieval filtering (leaks tenant budget and risks cross-tenant exposure if filter bugs occur), enforce pre-filter `filter={"tenant_id": actor.tenant_id}`, isolate retrieved snippets from system instructions, and emit `references/audit-template.md`.

---

## Limitations

- `scripts/eval_retrieval.py` evaluates deterministic retrieval metrics (`Recall@K`, `HitRate@K`, `MRR`, `NDCG@K`), tenant leakage, and chunk hygiene on JSON/JSONL fixtures; end-to-end LLM answer faithfulness requires running your domain eval harness against live outputs.
- Domain-specific chunk sizes and score cutoffs must be tuned on representative user queries rather than copied blindly.
