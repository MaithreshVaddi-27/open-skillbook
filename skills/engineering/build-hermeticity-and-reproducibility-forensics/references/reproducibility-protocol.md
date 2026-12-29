# Reproducible Builds Protocol

1. Build `A` with normal environment (`TZ=UTC`, `build_a/`).
2. Build `B` with perturbed `TZ=Pacific/Auckland`, `LC_ALL=fr_FR.UTF-8`, `build_b/`, different wall clock, and `-j1` vs `-jN`.
3. Run `diff_build_artifacts.py diff A B --json` to classify:
   - Missing/extra files
   - Content SHA-256 diffs (`P0`)
   - Archive member order diffs (`P1`)
   - Embedded `mtime`/`date_time`/`uid`/`gid` diffs (`P1`)
4. Inspect remaining binary differences with `diffoscope` if installed.
