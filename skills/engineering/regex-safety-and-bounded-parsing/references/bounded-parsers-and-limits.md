# Bounded Parsers, Depth Caps & Deserialization Safety

## Required Input & Complexity Limits

Every parser reading untrusted or semi-trusted input (JSON, YAML, XML, CSV, Markdown, expression evaluators, GraphQL, CSS) needs hard ceilings **before** allocating parse trees:

1. **Raw Byte / Character Limit Before Parsing:**
   - Check `Content-Length` + streaming byte count **before** reading into memory or calling `json.loads` / `yaml.safe_load`.
   - Reject payloads exceeding API route limits (e.g., `64 KB`–`1 MB` for JSON/config payloads; see `streaming-etl-and-memory-bounds` for multi-GB streams).
2. **Nesting Depth Cap (`MAX_DEPTH`):**
   - Deep inputs like `"[" * 50000` trigger `RecursionError` / stack overflow or extreme GC pressure.
   - Standardize a max nesting depth (`32`–`64` for API configs/filters) in custom parsers and graph/tree walkers (iterative explicit stack with `len(stack) <= MAX_DEPTH`, not unbounded call-stack recursion).
3. **Node / Token / Expansion Count Cap:**
   - Anchor/alias bombs (YAML `&a ["lol", *a, ...]`) can expand KB payloads into GB of heap even with `yaml.safe_load`! Bound parsed object size/node count or disallow anchors on untrusted YAML.
   - Restrict glob patterns (`**/*` fan-out) by depth and total matched file limit.

## Language-Specific Parser Footguns

- **YAML (Python):**
  - Unsafe: `yaml.load(raw)` or `yaml.UnsafeLoader` executes arbitrary Python objects (`!!python/object/apply:...`).
  - Safe: `yaml.safe_load(raw)` + payload size check + reject excessive alias expansion/nesting depth (or prefer JSON/TOML for untrusted configs).
- **XML (Python / JS / Java):**
  - Unsafe: stdlib `xml.etree.ElementTree.fromstring`, `xml.dom.minidom.parseString`, `xml.sax`, or `lxml.etree` default parsers risk Billion Laughs DoS or XXE.
  - Safe: use `defusedxml` in Python, disable DTDs (`disallow-doctype-decl`), external general/parameter entities, and XInclude in Java/Go/Node.
- **Expression / Template Evaluators:**
  - Never pass user strings to `eval()`, `exec()`, `new Function()`, or un-sandboxed template compilation; build a narrow AST whitelist over explicit operators with depth + AST-node budgets.

## Adversarial Verification Snippets

Test fixed regexes and parsers with hostile edge cases in unit tests:
- **ReDoS proof:** run regex against `"a" * 20_000 + "!"` and assert elapsed wall time `< 25 ms`.
- **Nesting proof:** feed `"{" * 500 + "}" * 500` or deeply nested expression AST and verify clean typed validation error (`400 Bad Request`), never a crash/stack overflow.
