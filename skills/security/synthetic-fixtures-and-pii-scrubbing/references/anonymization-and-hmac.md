# PII Scrubbing, Column Allowlists & Keyed Pseudonymization

## Choosing the Right Transformation

| Need | Transformation | Reversibility | Safe Implementation |
| :--- | :--- | :--- | :--- |
| **Referential FK join across tables without keeping real values** | Keyed HMAC (`HMAC-SHA256(pepper, canonical_value)`) | Pseudonymous while pepper exists; irreversible once ephemeral job pepper is discarded | Normalize (`value.strip().lower()`), use `hmac.new(secret_bytes, val, "sha256").hexdigest()[:16]` |
| **Staging DB realistic browsing** | Deterministic synthetic replacement | Irreversible | Map PK/user_id + pepper into synthetic name + `user-<hash>@example.com` |
| **LLM prompts & support logs** | Structural placeholder redaction | Contextual placeholder only (`[EMAIL_1]`, `[PHONE_1]`) | Preserve coreference IDs (`[USER_A]`) per session without transmitting raw values |
| **Secrets, tokens, SSNs, raw payment fields** | Hard drop / null / constant sentinel | Always drop | Replace with `NULL` or `REDACTED` (never hash secrets into fixtures) |

## Why Plain `SHA-256` Fails on PII

Small domains (`+1-XXX-XXX-XXXX` phone numbers = $10^{10}$ candidates, SSNs = $10^9$ candidates, common emails) can be precomputed or reversed in seconds with GPUs. Never treat `hashlib.sha256(email)` as anonymization.

- For **one-off anonymized dumps** (staging snapshot, telemetry dataset): generate an ephemeral 32-byte random pepper (`secrets.token_bytes(32)`) for the duration of the scrub run, preserve cross-table consistency across all tables in that snapshot, then **discard** the pepper when the dump completes.
- For **recurring correlation** without storing plaintext: keep pepper in HSM/KMS/Secrets Manager strictly separated from the anonymized storage bucket.

## Default-Scrub Allowlist Architecture

Maintain an explicit schema map per table:
```python
SAFE_PASSTHROUGH_COLUMNS = {
    "orders": {"id", "account_id", "status", "currency", "minor_total", "created_at"},
    "users": {"id", "plan_tier", "locale", "created_at"},
}
```
CI schema-drift guard: fail the pipeline if any column in `information_schema.columns` is missing from both `SAFE_PASSTHROUGH_COLUMNS` and `SCRUB_TRANSFORMS`.
