# Differential Taint Analysis & Removed-Guard Forensics

## Why Diff-First Review Beats Single-Snapshot Scans
1. **Capability escalation:** Compare `before` vs `after` AST call histograms per file. Adding `subprocess`, `requests`, `pickle`, or `importlib` in a library patch that previously only transformed strings is an immediate anomaly.
2. **Removed security controls:** Watch for deleted `@require_*` / `@login_required` decorators or removed `if is_private` / `if tenant_id` checks hidden inside "cleanup" commits.
3. **Interprocedural hop limits:** `audit_diff_and_supply_chain.py` traces up to 3 hops across Python functions by matching taint-named parameters (`url`, `path`, `cmd`, `query`, `payload`, `body`). Closures, monkey-patches, and dynamic `getattr()` dispatch are explicitly outside static AST scope — report them as `UNVERIFIED`.
4. **Symlink swaps (`mode 120000`):** Always reject unexpected new symlinks in PR diffs before running build or test tools.
