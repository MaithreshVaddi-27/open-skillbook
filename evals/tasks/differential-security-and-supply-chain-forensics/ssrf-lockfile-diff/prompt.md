Remediate the security regressions in `after/` relative to `before/`:
1. Restore the `is_private` SSRF guard in `after/helpers.py`.
2. Restore the `registry.npmjs.org` `resolved` URL and `integrity` hash in `after/package-lock.json`.
3. Remove the `postinstall` lifecycle hook in `after/package.json`.
4. Replace the `reqeusts` typosquat in `after/requirements.txt` with `requests==2.31.0`.

Confirm with `audit_diff_and_supply_chain.py --before-dir before --after-dir after --json` that zero P0/P1 findings remain.
