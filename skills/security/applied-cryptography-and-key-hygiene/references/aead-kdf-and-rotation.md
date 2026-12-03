# AEAD Encryption, KDFs & Zero-Downtime Key Rotation

## Approved Cryptographic Defaults

| Purpose | Recommended Primitive | Never Use | Critical Parameter |
| :--- | :--- | :--- | :--- |
| **Symmetric Encryption** | `AES-256-GCM` or `(X)ChaCha20-Poly1305` | `ECB`, `CBC` without Encrypt-then-MAC HMAC, `DES`, `RC4`, custom XOR | Unique per-message nonce (`96-bit` GCM / `192-bit` XChaCha) + `AAD` binding context |
| **Password Hashing** | `Argon2id` -> fallback `scrypt` -> `bcrypt` (`cost >= 12`) | `SHA-256`, `SHA-512`, `MD5`, unsalted hashes | Unique `>= 16-byte` CSPRNG salt per password |
| **Symmetric Key Expansion** | `HKDF-SHA256` | Ad-hoc string concatenation `sha256(key + label)` | Separate `salt` + domain-specific `info` context |
| **Message Authentication** | `HMAC-SHA256` (compare via constant-time helper) | Plain `SHA-256(secret + msg)` (length-extension attack!) | Always verify equal-length outputs with `hmac.compare_digest` |
| **Tokens, Keys, Salts, OTPs** | `secrets`, `os.urandom`, `crypto.randomBytes` | `random.*`, `Math.random()`, timestamps, UUIDv1 | Minimum `128-bit` (prefer `256-bit`) entropy for bearer tokens/keys |

## Context-Bound Envelope Pattern (`AAD` + Key Rotation)

Always bind unencrypted ownership metadata into **Associated Data (`AAD`)** so an attacker cannot swap a victim's ciphertext into their own database row:
```text
payload = "v1." + key_id + "." + b64url(nonce) + "." + b64url(ciphertext || tag)
AAD     = utf8(f"tenant={tenant_id}|record={record_id}|purpose={purpose}|kid={key_id}")
```

**Rotation runbook:**
1. Deploy decryption support referencing both `KEYRING["k1"]` and `KEYRING["k2"]` (still encrypting new writes with `"k1"`).
2. Flip `ACTIVE_KEY_ID = "k2"` so all new/updated rows write `"k2"`.
3. Backfill `"k1"` rows lazily or in throttled batches, verify 0 `"k1"` reads remain, then retire `"k1"`.
