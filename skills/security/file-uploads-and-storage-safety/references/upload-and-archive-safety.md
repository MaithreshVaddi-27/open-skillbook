# Upload Validation, Archive Containment & Presigned Storage

## 1. Ingestion Priority Rules

1. **Stream With Hard Byte Caps Before Buffering:** Reject oversized `Content-Length` early and still count actual streamed bytes (chunked transfers can omit/lie about `Content-Length`). Never call `.read()` / `Buffer.concat()` into RAM without an upper bound.
2. **Generate Fresh Server Keys:** Store objects under `<tenant_id>/<purpose>/<uuid4>` (optionally keeping only an allowlisted extension derived from validated magic bytes—never use `file.filename` or `originalname` in filesystem paths or storage keys). Keep original display filenames in DB metadata and sanitize control chars/CRLF when formatting `Content-Disposition`.
3. **Magic Bytes Over Headers:** Browser-supplied MIME types and file extensions are trivially forged (`malware.exe` renamed `invoice.pdf` or HTML masquerading as `.png`). Verify magic-byte signatures AND attempt structural decode with a bounded parser when accepting images/archives/documents.

---

## 2. Archive Extraction Defense (Zip Slip, Symlinks & Zip Bombs)

Calling `.extractall()` on untrusted `.zip` or `.tar` archives exposes three distinct vulnerabilities:
- **Path Traversal (Zip Slip):** Member names like `../../../../etc/cron.d/pwn` or `C:\...` escape the destination root.
- **Symlink / Hardlink Attacks:** An archive contains a symlink entry pointing to `/etc/passwd`, followed by a regular file or read operation dereferencing it.
- **Zip Bombs / Ratio Explosions:** A 100 KB compressed payload expands to 10+ GB on disk or exhausts inode limits via millions of tiny files.

### Mandatory Safe Extraction Algorithm
1. Canonicalize destination base once: `dest_root = Path(dest_dir).resolve()`.
2. Track `total_uncompressed_bytes = 0` and `entry_count = 0` against hard limits (e.g., `max_entries <= 500`, `max_total_bytes <= 100 MiB`, `max_compression_ratio <= 100`).
3. For every archive entry:
   - Increment `entry_count`; abort if over cap.
   - Skip or reject any symlink, hardlink, device node, FIFO, or directory traversal entry (`Path(member_name).is_absolute()` or `".."`).
   - Resolve target path: `target = (dest_root / member_name).resolve()`.
   - Verify containment (`target.is_relative_to(dest_root)` in Python 3.10+, or `os.path.commonpath([dest_root, target]) == str(dest_root)`). Never rely on `str(target).startswith(str(dest_root))`—`/tmp/upload-evil` passes `startswith('/tmp/upload')`!
   - Copy stream in fixed chunks (e.g. `64 KiB`), counting extracted bytes continuously (never trust header `file_size` alone) and aborting immediately if `total_uncompressed_bytes` exceeds cap.
   - In Python `tarfile` on Python 3.12+, pass `filter="data"` as belt-and-suspenders alongside explicit checks.

---

## 3. Direct Object-Storage Uploads (Presigned URLs / POST Policies)

Never proxy gigabytes of user blobs through API worker threads when object storage is available—**but** never let presigned URLs bypass tenant isolation or billing quotas:

| Presigned Control | Why It Matters |
| :--- | :--- |
| **Server-Assigned Key** | `uploads/quarantine/{tenant_id}/{upload_id}` prevents callers from overwriting existing objects or other tenants' keys. |
| **Strict Policy Conditions** | Presigned POST policy or signed PUT headers MUST pin exact `Content-Type` (from allowlist), `content-length-range` `[1, MAX_BYTES]`, and short expiry (`<= 5–15 min`). |
| **Quarantine -> Ready State** | DB record starts as `PENDING` inside a quarantine prefix/bucket. Only after webhook/worker verifies magic bytes, size, and AV scan does the app promote to `READY`. |
| **Orphan Lifecycle Cleanup** | Set object-storage lifecycle expiration (`24h`) on the quarantine prefix so abandoned uploads do not incur silent storage costs. |
