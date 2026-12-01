# Prompt Isolation, Tool Authorization & Blast-Radius Controls

## 1. Control-Plane vs. Data-Plane Separation
- Place **authoritative policy and tool contracts** in `system`/`developer` messages only.
- Wrap untrusted RAG chunks, web fetches, emails, file contents, and third-party tool results in explicit inert wrappers (`<untrusted_source id="...">...</untrusted_source>`) inside `user` or `tool` roles.
- **Never** embed raw user profile fields, filenames, or scraped HTML into `system` templates where attackers can spoof instruction headings.

---

## 2. Deterministic Tool-Boundary Checklist (Enforce in Code)

| Tool Action Type | Required Application-Layer Guard |
| :--- | :--- |
| **Filesystem / Doc Read** | Reject `..` / symlinks outside `base_dir.resolve()`; verify `actor.tenant_id` owns the target document. |
| **Database Read / Write** | Never accept raw SQL from the model; accept typed structured args (`order_id`, `status`) bound to `actor.user_id`/`tenant_id`. |
| **Outbound HTTP / Fetch** | Allow `https:` only, resolve DNS, reject loopback/private/link-local/cloud metadata ranges, disable redirects to private ranges, cap timeout & response bytes. |
| **Irreversible / High-Impact Write** | (`delete`, `send_email`, `refund`, `grant_role`) Require explicit **human confirmation outside the model loop** plus idempotency key. |

---

## 3. Multi-Tenant Memory & Cross-Session Isolation
- Never share a mutable global conversation buffer or cross-tenant vector cache across requests.
- Scope persistent agent memory (`session_id`, `memory_id`) strictly to `(tenant_id, user_id)` in storage queries.
- Never load another tenant's documents into context even "for summarization" before server-side filtering passes.
