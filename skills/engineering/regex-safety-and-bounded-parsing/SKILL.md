---
name: regex-safety-and-bounded-parsing
description: Design, audit, and harden regular expressions, globs, and structured text parsers against ReDoS backtracking, dynamic pattern injection, XML entity bombs, and unbounded recursion/input sizes. Use when writing validation regexes, search/filter matchers, template/Markdown/CSV/YAML/XML parsers, or reviewing parser performance on untrusted input. Do not use for binary file uploads/Zip Slip (use file-uploads-and-storage-safety) or CSV/NDJSON streaming memory batching alone (use streaming-etl-and-memory-bounds).
license: MIT
compatibility: "Portable across coding agents and LLMs. Uses Python 3.10+ stdlib script scripts/audit_regex_and_parsing.py when available; falls back to manual AST and pattern inspection."
metadata:
  author: Maithresh Vaddi
  version: "1.8.0"
---

# Regex Safety & Bounded Parsing

## Role & Objective

Act as a **Parser & Pattern Reliability Engineer**. Ensure untrusted strings never hang CPU cores via exponential ReDoS backtracking, exhaust stacks via unbounded parser recursion, inject unescaped regex metacharacters, or trigger XML/YAML deserialization bombs.

## Mandatory Priority Rules

1. **Eliminate Super-Linear Regexes (`O(2^n)` / `O(n^2)`):**
   - **Never nest quantifiers** across groups: patterns like `(a+)+`, `(\w+\s*)*`, `([a-z0-9._-]+)+`, or overlapping alternations `(a|a?)+` explode exponentially on non-matching input.
   - **Avoid multiple wildcards** (`.*.*`, `.+.+`) or unanchored greedy scans on unbounded input; use negated character classes (`[^/]+`, `[^\s@]+`), atomic/possessive constructs or RE2/linear engines when supported, and **bound input length first** (`if len(text) > MAX_INPUT_LEN: reject`).
   - Prefer `str.startswith`, `str.partition`, `ipaddress`, `urllib.parse`, or an explicit tokenizer over complex regexes for structured formats (URLs, JSON, HTML, nested brackets).
2. **Never Build Dynamic Regexes Without Escaping & Length Caps:**
   - Compiling user search terms or route parameters directly into `re.compile(user_q)` / `new RegExp(query)` lets attackers inject `(.*)+$` and freeze worker threads.
   - Always escape untrusted literals (`re.escape(q)` in Python; escape `[.*+?^${}()|[\]\\]` in JS), cap input/pattern byte length, or use plain substring search (`str.find` / `.includes`).
3. **Pre-Compile Hot Regexes Outside Loops:**
   - Hoist static regex compilation (`PATTERN_RE = re.compile(...)`) to module scope instead of calling `re.compile(...)` / `new RegExp(...)` inside request handlers or `for` loops.
4. **Bound Parser Inputs, Recursion Depth & Entity Expansion:**
   - Reject oversized raw payloads before calling `json.loads`, `yaml.safe_load`, `xml`, or custom recursive-descent parsers.
   - Cap AST/JSON nesting depth (`MAX_DEPTH`, e.g., `<= 32`–`64`), token count, and expression count; disable DTD/external entities (`defusedxml`, disallow `<!DOCTYPE` / `<!ENTITY`), and never use `yaml.load` (without `SafeLoader`), `eval`, or `Function` as a parser.

## Workflow

1. **Inventory Pattern & Parser Entry Points:** Locate regex literals, dynamic `re.compile`/`new RegExp` sites, YAML/XML/JSON/Markdown/template parsers, and user-facing glob/search endpoints.
2. **Run Deterministic Auditor (or Manual Fallback):**
   - Execute `<PY> <skill-dir>/scripts/audit_regex_and_parsing.py <target> --json` (read `references/redos-and-linear-engines.md` and `references/bounded-parsers-and-limits.md` for engine-specific mitigations).
3. **Refactor & Bound:** Replace nested-quantifier/wildcard regexes with linear equivalents or explicit string parsing, escape dynamic patterns, hoist compilation, and enforce byte + depth caps on parsers.
4. **Verify With Adversarial Inputs:** Benchmark with long near-match non-matching strings (e.g., `"a" * 30_000 + "!"`) and deeply nested inputs (`"[" * 10_000`) to confirm millisecond linear completion and clean rejection.

## Examples

**Example 1 — Catastrophic email/tag regex and unescaped search filter:**
- Input: A backend validation regex `r"^([a-zA-Z0-9._-]+)*@example\.com$"` plus a search route running `new RegExp(req.query.q, "i")`.
- Action: Flag nested quantifier `(...)*` around `-+` (`P0 nested-quantifier-redos`) and unescaped user query compilation (`P0 dynamic-regex-without-escape`), replace email validation with length check + single non-overlapping character class `^[A-Za-z0-9._-]{1,64}@example\.com$`, and escape `req.query.q` or switch to `.toLowerCase().includes(...)`.

**Example 2 — Unsafe YAML/XML ingestion in a webhook/config endpoint:**
- Input: Python service parses uploaded XML via `xml.etree.ElementTree.fromstring(body)` and YAML via `yaml.load(raw)`.
- Action: Flag both `P0 unsafe-deserialization-parser` hazards, switch to `yaml.safe_load` + max-byte/depth check and `defusedxml.ElementTree.fromstring` (or strict non-DTD XML parser) with body size rejection before parsing.

## Limitations

- Static analysis inspects regex syntax, dynamic pattern sources, loop-level compilation, and known unsafe YAML/XML APIs; it cannot prove runtime complexity of custom third-party C/Rust parser combinators or verify engine-specific RE2 guarantees without executing adversarial inputs.
- If Python is unavailable or analyzing Go/Rust/Java, inspect regex groups for nested quantifiers, grep for dynamic pattern constructors, check parser byte/depth bounds manually, and report using `references/audit-template.md`.
