# Structured Outputs, Constrained Decoding & Parser Safety

## 1. Schema Design Rules Across Providers

Constrained decoding engines (finite-state grammar compilers) fail silently or degrade accuracy when given overly permissive or deeply nested JSON Schemas:
- **Close Every Object:** Set `additionalProperties: false` and list fields explicitly under `required` (use `["string", "null"]` rather than omitting keys if a provider requires all properties listed).
- **Avoid Dynamic Key Dictionaries (`Record<string, T>`):** Replace arbitrary-key maps with explicit lists of `{ "key": "...", "value": "..." }` objects so grammar compilation stays bounded.
- **Avoid Deep Recursion & Heavy `anyOf` / `oneOf`:** Flatten nested hierarchies to 2–3 levels where practical and keep unions crisp.
- **Provide an Escape Hatch (`unknown` / `abstain` / `null`):** If a required `enum` lacks `"unknown"` or `"not_mentioned"`, constrained decoding forces the model to hallucinate one of the valid categories even when the document says nothing about it.
- **Order Fields for Reasoning:** Put brief `evidence_quote` or `reasoning` fields *before* the final `decision`/`label` property in the schema when accuracy matters—autoregressive models condition later JSON keys on earlier emitted tokens!

---

## 2. Runtime Parse, Refusal & Repair Contract

Never assume a response is valid JSON just because a schema was supplied:
1. **Check Stop Reason First:** Inspect `finish_reason` / `stop_reason` (`length` / `max_tokens` means truncated JSON; `content_filter` / `refusal` means empty or refusal message). Do not feed truncated strings into a silent regex repairer when business actions depend on full completeness.
2. **Enforce Domain Invariants Post-Parse:**
   - Verify returned `account_id` / `product_id` / `citation_id` actually exist in the authoritative context or DB.
   - Recompute derived sums/totals in server code rather than trusting model math.
3. **Limit Schema Retries:** Allow at most `1` bounded repair retry feeding back the exact validation error; on second failure, fail closed to a deterministic fallback/escalation state rather than retrying in an unbounded loop.
