# Bounded Streams, Backpressure & HTTP Transfer Caps

## 1. Zero-Materialization File & Stream Rules

- **Never Call `.read()` or `list(iterator)` on User/ETL Inputs:** Both force the entire file into RAM simultaneously. Iterate line/record streams lazily (`for row in csv.DictReader(text_stream):`) so Python/Node only holds the current chunk.
- **Keep Exports Streaming From DB to Socket:**
  - In Python: use keyset cursor pagination (`WHERE id > :last_id ORDER BY id LIMIT 500`) inside a generator returned to `StreamingResponse(..., media_type="application/x-ndjson")`. Avoid holding a single multi-hour DB transaction open for massive exports if keyset chunks work cleanly.
  - In Node.js: always use `stream.pipeline(dbStream, transform, res, cb)` rather than raw `.pipe()` (raw `.pipe()` silently leaks streams on socket close/error without propagating backpressure cleanup!).

---

## 2. Outbound Streaming HTTP Safety

| Defect | Risk | Required Pattern |
| :--- | :--- | :--- |
| `requests.get(url)` without `stream=True` | Downloads entire unknown body into `response._content` RAM | `with requests.get(url, stream=True, timeout=(5, 30)) as r:` |
| Trusting `Content-Length` header alone | Compressed chunked streams omit or spoof `Content-Length` | Count `total += len(chunk)` inside `r.iter_content(65536)` and raise/abort cleanly above `MAX_BYTES`. |
| Buffering raw binary upload in RAM before parsing | 5 concurrent 200MB uploads OOM a 1GB container | Spool cleanly to bounded temp file (`SpooledTemporaryFile` / chunked disk stream with max bytes) or process streaming chunks. |
