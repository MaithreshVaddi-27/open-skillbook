# Constant-Time Hygiene & Wycheproof Edge-Case Testing

## Timing Side-Channel Checklist

1. **Equality Comparisons:** String/byte comparisons (`==`, `===`, `memcmp`) short-circuit on the first mismatched byte, leaking secrets byte-by-byte across local/LAN timing averages.
   - Python: `hmac.compare_digest(actual_bytes, expected_bytes)` (ensure matching UTF-8/byte lengths or compare fixed-size HMAC digests).
   - Node/TS: verify `bufA.length === bufB.length` cleanly (or hash both inputs with HMAC/SHA-256 under a fixed secret first so lengths match), then call `crypto.timingSafeEqual(bufA, bufB)`.
2. **Secret-Dependent Branches & Division:** In custom C/Rust/Go cryptographic code, avoid `if secret_bit:` branches, secret-indexed lookup tables (`sbox[secret]` cache timing), and integer `/` or `%` on secret scalars (non-constant-time latency on CPUs; e.g., KyberSlash-class bugs).

## Wycheproof Edge-Case Vector Matrix

When writing unit tests for AEAD, signatures, or key exchange wrappers, always include negative edge-case tests modeled on Project Wycheproof attack vectors:

| Algorithm | Mandatory Negative / Edge-Case Tests |
| :--- | :--- |
| **AES-GCM / ChaCha20-Poly1305** | Tampered 1-bit ciphertext, tampered 1-bit `AAD`, truncated tag (`< 16 bytes`), wrong nonce length (reject `0`-length nonces!) |
| **ECDSA / EdDSA Signatures** | Non-canonical ASN.1 DER padding/length, malleable high-S signatures, `s = 0` or `r = 0` zero signatures, identity point |
| **ECDH / X25519 Key Exchange** | All-zero shared secret output (low-order / invalid curve public point rejection) |
| **HMAC / KDF** | Empty key handling, truncated signature length rejection without raising uncaught buffer-length TypeErrors |
