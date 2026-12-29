# Protocol Trace Modeling Guide

## 1. JSON Trace Schema (`check_protocol_trace.py trace`)

```json
{
  "protocol": "oauth2",
  "multi_as": true,
  "messages": [
    {
      "step": 1,
      "sender": "as",
      "receiver": "client",
      "kind": "auth_callback",
      "state_changing": true,
      "fields": {"code": "abc", "state": "s1", "iss": "https://as.example", "pkce": true, "nonce": "n1", "aud": "client-1", "purpose": "login"},
      "parsed_fields": ["code", "state", "iss"],
      "signature_scope": ["code", "state", "iss"]
    }
  ]
}
```

## 2. Dolev-Yao Attacker Checks
Assume the attacker can intercept, delay, reorder, duplicate, drop, and replay any message on the network, and act as a legitimate user or rogue AS. For every state transition ask:
1. Can a message from session `S1` be accepted in session `S2`? (Check `nonce`, `state`, `session_id`.)
2. Can a message intended for service `A` be accepted by service `B`? (Check `aud`, `origin`, `rp_id_hash`.)
3. Can a message for step `k` be replayed as step `j`? (Check `purpose` / transcript hash.)
4. Is every field read by business logic covered by the verified signature or MAC? (Check `parsed_fields ⊆ signature_scope`.)
