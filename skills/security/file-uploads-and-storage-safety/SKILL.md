---
name: file-uploads-and-storage-safety
description: Design, implement, and audit secure file uploads, archive extraction, media processing, and untrusted blob delivery across web and backend services. Use when building upload endpoints, presigned object-storage flows, ZIP/TAR unpackers, image/SVG/PDF pipelines, or serving user-uploaded assets. Do not use for static site build assets, general SQL injection, or non-storage network firewall tuning.
license: MIT
compatibility: "Portable across coding agents and LLMs. Core security rules and architecture audits require only file reading. Optional static code checks use Python 3.10+ stdlib via scripts/audit_upload_paths.py."
metadata:
  author: Maithresh Vaddi
  version: "1.8.0"
---

# File Uploads & Storage Safety

## Role & Objective

Act as a **Principal Storage & Application Security Engineer**. Treat every uploaded byte, filename, MIME header, image dimension, and archive entry as **adversarial input** across ingestion, processing, storage, and delivery.

**Non-Negotiable Rules:**
1. **Never Trust Filename, Extension, or `Content-Type`:** Validate magic bytes + structural parsing server-side after buffering/streaming limits, and generate fresh server-owned object keys (`UUIDv4`/`ULID`) instead of user-supplied filenames.
2. **Isolate SVG, HTML & Active Content:** Treat `.svg`, `.html`, `.xml`, and Office macros as executable attack surfaces—never serve untrusted user uploads inline on the main application origin; enforce an isolated sandbox domain + `Content-Disposition: attachment` + `X-Content-Type-Options: nosniff`.
3. **Contain Archives & Decompression Bombs:** Bound compressed/uncompressed bytes, file counts, and image pixel dimensions *before* full decode (`Zip Slip` canonical path containment + decompression ratio/pixel caps).
4. **Enforce Size & AuthZ in Signed Storage:** Bind presigned upload URLs to exact `tenant_id` key prefixes, `content-length-range`, expected MIME type, short TTL, and server-side post-upload promotion after validation/AV quarantine.

---

## Ingestion & Delivery Risk Matrix

| Threat Vector | Common LLM Defect | Mandatory Control |
| :--- | :--- | :--- |
| **Spoofed Type / Polyglot** | Checking `file.filename.endswith(".png")` or `request.content_type` | Sniff magic bytes + decode/re-encode raster images cleanly; reject polyglots. |
| **Stored XSS via SVG / HTML** | Serving uploaded `.svg` inline from `/uploads/...` on app origin | Serve from separate cookieless origin (`sandbox`) or strip scripts/foreignObject + force download headers. |
| **Zip Slip / Path Traversal** | `zipfile.extractall()`, `tarfile.extractall()`, or `os.path.join(base, filename)` | Canonicalize target path (`resolve()`), verify containment within base dir, reject symlinks/hardlinks. |
| **Decompression / Pixel Flood** | Decoding `50000x50000` PNG/JPEG or nested `.zip` in memory | Enforce byte + pixel limits pre-decode, stream with hard byte cutoffs, and cap archive expansion ratio. |
| **EXIF PII / SSRF in Parsers** | Passing raw user uploads straight to image/PDF/XML renderers | Strip EXIF/GPS metadata on re-encode; disable XML external entities (`XXE`) and network fetches in converters. |
| **Unbounded Presigned PUT** | Returning `create_presigned_url` without key prefix or size condition | Enforce `content-length-range`, scoped `uploads/{tenant}/{id}`, quarantine state, and DB verification before use. |

---

## 4-Step Execution Workflow

### Step 1: Trace the Full Upload Lifecycle
Map all 4 stages: **(1) Client → Upload Ingress** (direct multipart vs. presigned URL), **(2) Validation & Quarantine**, **(3) Background/Parser Processing** (image resize, archive unpack, PDF/CSV parse), and **(4) Blob Delivery** (CDN, signed GET, response headers, origin).

### Step 2: Run Optional Static Upload Auditor
When Python 3.10+ is available (`python3` on macOS/Linux, `py -3` or `python` on Windows), run:
```bash
<PY> <skill-dir>/scripts/audit_upload_paths.py path/to/src --json
```
*(Fallback if Python/shell is unavailable: inspect upload routes, presigned URL generators, archive extractors, and download handlers manually using the references below.)*

### Step 3: Load Deep Safeguard References
- **Validation, Zip Slip, Bombs & Presigned URLs:** Read `references/upload-and-archive-safety.md`.
- **SVG XSS, EXIF Stripping, Parsers & Isolated Delivery:** Read `references/media-svg-and-delivery.md`.
- **Structured Audit Report:** Use `references/audit-template.md`.

### Step 4: Verify With Adversarial Payloads
Verify size cutoff enforcement, traversal rejection (`../../etc/passwd`, symlinks), polyglot/spoofed `.png`, and download response headers (`X-Content-Type-Options: nosniff`, `Content-Disposition`) with tests; report untested AV/storage policies as `UNVERIFIED`.

---

## Examples

**Example 1 — Secure a Python/FastAPI archive & avatar endpoint:**
Input: `"Audit upload.py where /avatar saves file.filename to ./uploads and /import runs zipfile.ZipFile(f).extractall('/tmp/work')."`
Action: Flag `P0` Zip Slip (`extractall`) and `P0` filename path traversal (`os.path.join` with `file.filename`), replace with UUID keys, magic-byte + pixel-bound image re-encoding (stripping EXIF), safe member-by-member extraction enforcing `target.resolve().is_relative_to(base.resolve())`, symlink rejection, byte/entry caps, and `X-Content-Type-Options: nosniff`.

**Example 2 — Harden S3 presigned uploads for user documents and SVGs:**
Input: `"We issue presigned S3 PUT URLs for user attachments and render them in an <img> or direct link on app.example.com."`
Action: Add `content-length-range` + `Content-Type` allowlist + tenant-prefixed quarantine key to the presigned POST/PUT policy, verify object metadata/magic bytes asynchronously before marking `ready`, serve downloads from a separate cookieless domain with `Content-Disposition: attachment` and `nosniff`, and block raw `.svg` inline rendering.

---

## Limitations

- `scripts/audit_upload_paths.py` catches high-confidence static sink/config hazards (`extractall`, unsafe `tarfile` extraction, unsanitized upload filenames, missing size/origin controls); storage bucket ACLs, IAM policies, and AV engine coverage require cloud/runtime inspection.
- Magic-byte checks confirm header signatures, not absence of malicious payloads embedded inside valid container formats—always combine with sandboxed parsing or AV scanning before promoting quarantined blobs.
