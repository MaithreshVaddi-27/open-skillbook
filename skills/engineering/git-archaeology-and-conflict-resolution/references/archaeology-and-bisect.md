# Git Archaeology & Automated `git bisect`

## 1. Answering "Why Is This Weird Line Here?" in 10 Seconds

Before deleting confusing legacy code, trace the actual commit history:
- **Find when a string/symbol/constant was added or removed:** `git log -S "MAGIC_LIMIT" -p` (pickaxe search) or `git log -G "<regex>" -p`.
- **Follow history across file renames:** `git log --follow -p -- path/to/file`.
- **Ignore formatting noise in blame:** `git blame -w -C -C -L 40,70 path/to/file` (`-w` skips whitespace commits, `-C` follows moved lines across files).

---

## 2. Deterministic Regression Isolation (`git bisect`)

When tests fail after many commits and manual guessing wastes hours:
1. Write or pick a standalone fast command exiting `0` on pass, non-`0` (`1..124`, not `125`) on failure, and `125` if a commit fails to build/skip cleanly.
2. Execute:
   ```bash
   git bisect start HEAD <known_good_ref>
   git bisect run <deterministic_check_cmd>
   ```
3. Inspect the single returned offending commit (`git show <bad_sha>`), then always run `git bisect reset` cleanly before creating your fix commit.
