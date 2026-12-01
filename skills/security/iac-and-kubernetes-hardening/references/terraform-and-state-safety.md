# Terraform & OpenTofu State, Addressing & Network Rules

## 1. The `sensitive = true` Illusion & State Security

- Marking a variable or output `sensitive = true` ONLY scrubs terminal logs during `plan`/`apply`. The raw secret still lives in plaintext JSON inside the state file.
- **Rules:**
  1. Never store long-lived API keys, private keys, or database root passwords directly in `.tf` or tracked `*.tfvars` files (check `.gitignore` excludes `*.tfstate*`, `.terraform/`, and secret `*.tfvars`).
  2. Configure an encrypted remote backend (`S3` + SSE-KMS + native lockfile/DynamoDB or GCS/Azure encrypted state) with strict least-privilege IAM—treat read access to state as equivalent to admin read access to secrets.
  3. Generate/store database credentials in a cloud secret manager (`ephemeral` / `write-only` secret attributes where supported) rather than echoing secrets through Terraform outputs.

---

## 2. `for_each` Over `count` & Safe Drift Controls

| Pattern | Risk | Safe Alternative |
| :--- | :--- | :--- |
| `count = length(var.list)` | Removing item `[0]` shifts indices `1..N`, destroying & recreating stateful resources! | `for_each = toset(var.list)` or map keyed by immutable ID (`key => config`). |
| Unbounded `0.0.0.0/0` on `22`/`3389`/`5432`/`3306`/`6379` | Public internet brute-force / exposure of admin and database ports | Private subnets + SSM/Tailscale/VPN CIDR allowlist only; zero direct DB public IPs. |
| Missing `lifecycle { prevent_destroy = true }` | Accidental `terraform apply` typo wipes production RDS/buckets | Enable `prevent_destroy = true` on primary stateful databases, KMS keys, and artifact buckets. |
| Unpinned provider/module versions (`>= 1.0`) | Upstream major/minor release silently changes defaults or breaks state | Pin provider `~>` minor bounds and pin external modules to immutable Git commit SHAs or registry exact versions. |
