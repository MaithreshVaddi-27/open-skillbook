# Dual-Parser Differentials (JSON & URLs)

## 1. Duplicate JSON Keys (RFC 8259 Ambiguity)
`{"role": "user", "role": "admin"}` is legally "should be unique", not "must":
- API Gateway A checks the **first** key (`"user"` → allowed).
- Backend B parses into a dict keeping the **last** key (`"admin"` → escalated!).
- **Fix:** Use a strict parser callback (`object_pairs_hook`) that rejects duplicate keys immediately with HTTP `400`.

## 2. URL Authority Differentials
- **Backslash (`\`):** WHATWG browsers convert `\` to `/`, whereas older `urllib`/Go/curl parsers may treat `https://evil.com\@good.com` as host `good.com` or `evil.com\@good.com`.
- **Userinfo (`@`):** `https://good.com@evil.com` displays `good.com` prominently to humans while actually routing to `evil.com`.
- **Control/whitespace chars:** embedded tabs/newlines/CRs can split headers or bypass regex host matchers.
- **Fix:** Reject `\`, userinfo `@`, and ASCII `< 0x20` / whitespace inside URLs, and parse once with an allowlist on `.hostname`.
