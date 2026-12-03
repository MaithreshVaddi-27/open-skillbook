# Deterministic Synthetic Factories & Safe Formats

## Reserved Test Ranges (Zero Real-World Collisions)

Always generate synthetic identifiers from standards-reserved blocks so stray emails, webhooks, or test SMS/HTTP calls can never hit real people or third-party hosts:

- **Emails:** `@example.com`, `@example.org`, `@example.net`, `@*.test`, `@*.invalid` (RFC 2606 / RFC 6761)
- **Domains & URLs:** `example.com`, `*.example.test`, `localhost`
- **IPv4 Addresses:** `192.0.2.0/24` (`TEST-NET-1`), `198.51.100.0/24` (`TEST-NET-2`), `203.0.113.0/24` (`TEST-NET-3`) (RFC 5737)
- **IPv6 Addresses:** `2001:db8::/32` (RFC 3849)
- **US Phone Numbers:** `+1-555-0100` through `+1-555-0199` (North American reserved 555-01XX range)
- **SSNs (if format test required):** `900-00-0000`..`999-99-9999` or `000-xx-xxxx` (SSA unissued ranges)

## Deterministic Seeded Factory Checklist

1. **Inject Seed Explicitly:** Construct a dedicated `rng = random.Random(seed)` (never mutate global `random.seed(...)` inside concurrent tests).
2. **Enforce Domain Constraints:** Pass currency minor units, non-empty strings, valid ISO timestamps, and state-machine invariants (`initial` state, FK IDs referencing existing factory parents).
3. **Never Bypass Scrubbers for "Quick Local Repros":** Prefer importing scrubbed minimal reproducer JSON snapshots over downloading prod rows onto developer laptops.
4. **Sanitize Free-Text Fields:** When scrubbing real support tickets or LLM evaluation inputs, run regex + structural detectors for bearer headers (`Authorization:`), API keys, emails, and phone numbers **and** audit manually for names/addresses inside prose.
