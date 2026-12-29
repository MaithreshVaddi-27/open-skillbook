# Lockfile Integrity & Supply-Chain Attack Forensics

## Four Primary Diff Vectors
1. **Registry host switching (`package-lock.json`):** A transitive package whose `resolved` URL moves away from `registry.npmjs.org` / `registry.yarnpkg.com` (or downgrades to `http://` / `git+`) can bypass private mirror auditing or substitute malicious tarballs.
2. **SRI hash removal or same-version hash flip:** Stripping `integrity` removes tamper detection; changing `integrity` while `version` stays identical is a strong compromise signal.
3. **Install-time lifecycle hooks (`package.json`):** `preinstall`, `install`, `postinstall`, and `preuninstall` execute arbitrary shell commands during `npm install` before unit tests ever run.
4. **Typosquatting (`requirements*.txt` / `package.json`):** Edit distance `1–2` from popular packages (`reqeusts` vs `requests`, `lodsh` vs `lodash`) catches classic typo-injection PRs. Verify maintainer ownership, release age, and repository link manually before approving.
