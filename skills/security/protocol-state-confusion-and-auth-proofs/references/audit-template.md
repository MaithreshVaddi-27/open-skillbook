# Protocol State Confusion & Auth Proof Report

- **Protocol / Flows:** `<oauth2 | oidc | webauthn | saml | jwt | custom>`
- **Actors:** `<Client, RP, AS/IdP, RS, Attacker>`

## Binding Matrix

| Step | Message | Freshness (`nonce`/`jti`) | Sender/Receiver (`iss`/`aud`/`origin`) | Purpose Tag | Signed == Parsed |
| :--- | :--- | :---: | :---: | :---: | :---: |

## Findings (`P0`–`P2`)

| Severity | Rule | Location | Message | Fix |
| :--- | :--- | :--- | :--- | :--- |

## Unverified Scope

- Symbolic solver (ProVerif/Tamarin), TLS termination, IdP live metadata, and HSM/KMS controls: `<VERIFIED / UNVERIFIED>`
