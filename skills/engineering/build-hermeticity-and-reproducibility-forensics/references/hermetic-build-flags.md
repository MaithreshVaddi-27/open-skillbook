# Hermetic Build Flags & Fixes

- Set `SOURCE_DATE_EPOCH` (Unix commit timestamp) globally across packaging tools (`tar --mtime=@$SOURCE_DATE_EPOCH --sort=name`, Python wheel/flit/hatch builders).
- C/C++: `-ffile-prefix-map=/abs/build/dir=.` and replace `-march=native` with explicit baseline ISA (e.g., `-march=x86-64-v2`). Avoid `__DATE__` / `__TIME__`.
- Rust: `--remap-path-prefix`, pinned `Cargo.lock` (`--locked`), exact toolchain version.
- Python: `PYTHONHASHSEED=0`, pinned wheel hashes, offline `--no-index` / locked installs.
