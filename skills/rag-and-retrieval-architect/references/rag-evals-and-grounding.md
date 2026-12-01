# RAG Evaluation, Grounding & Failure Triage

## 1. Separate Retrieval Quality From Generation Quality

Evaluating only final answers hides whether failures come from missing documents or LLM hallucination. Always track **two layers**:

| Layer | Metric | Formula / Meaning | Target Use |
| :--- | :--- | :--- | :--- |
| **Retrieval** | **`Recall@K`** | Fraction of ground-truth relevant docs found in top `K` | Catch missing chunk/embedding/hybrid coverage |
| **Retrieval** | **`HitRate@K`** | Fraction of queries with `>= 1` relevant doc in top `K` | Minimum gate for single-hop QA |
| **Retrieval** | **`MRR`** | Mean `1 / rank` of the first relevant result | Measures ranking sharpness at top positions |
| **Retrieval** | **`NDCG@K`** | Position-discounted ranking quality up to `K` | Measures multi-doc ordering & reranker lift |
| **Security** | **Tenant Leak Rate** | Retrieved docs where `doc.tenant_id != query.tenant_id` | Must be strictly **`0`** (`P0` gate) |
| **Generation** | **Faithfulness / Unsupported Claims** | Claims not entailed by retrieved context | Prevents confident hallucinations |
| **Generation** | **Abstention Accuracy** | Proper `"Not found in provided sources"` when context lacks answer | Prevents fabrication on out-of-scope queries |

---

## 2. Diagnostic Triage Table (Fix the Right Layer)

| Observed Symptom | Likely Root Cause | Surgical Fix |
| :--- | :--- | :--- |
| **Relevant doc never appears in top-50** | Exact term missed by dense-only, bad PDF text extraction, chunk split entity/answer, or stale index | Add `BM25` hybrid search, fix ingestion parser, widen parent chunk, verify `doc_id` sync. |
| **Relevant doc ranks #12–#40, drops at #5** | No reranker or weak `RRF` fusion; boilerplate/FAQ chunks outrank specific sections | Retrieve `30–50`, apply cross-encoder reranker, prepend section titles to chunks. |
| **Retriever found right chunk, LLM lied** | Context overload (20 messy chunks), weak grounding prompt, or model ignoring citations | Trim to top `5–8`, require `[chunk_id]` citations per claim, add abstain instruction. |
| **Empty/stale context triggers confident hallucination** | No relevance cutoff or fallback handling | Add minimum score cutoff + return explicit `"Insufficient verified evidence"` state. |
| **Prompt inside retrieved web/PDF hijacks output** | Untrusted retrieved text concatenated directly into system role | Place retrieved chunks inside explicit `<context data-trust="untrusted">` delimiters; reject tool/instruction overrides. |
