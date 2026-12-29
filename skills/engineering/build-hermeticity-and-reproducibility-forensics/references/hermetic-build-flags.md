# Hermetic Build Flags & Remediation Matrix

Use explicit, pinned tool flags instead of relying on host defaults.

| Ecosystem | Non-Hermetic Leak | Reproducible Fix |
| :--- | :--- | :--- |
| **POSIX archives (`tar`)** | `readdir` entry order, build-time `mtime`, host `uid`/`gid`, `gzip` header MTIME | `tar --sort=name --mtime="@$SOURCE_DATE_EPOCH" --owner=0 --group=0 --numeric-owner -cf out.tar ...` then `gzip -n` (or `GZIP=-n`) |
| **Python wheels / zip** | `zipfile` clock `date_time`, unsorted module order, bytecode `.pyc` timestamp headers | Set `SOURCE_DATE_EPOCH`, `PYTHONHASHSEED=0`, use `--no-compile` or deterministic hash-based `.pyc` (PEP 552 `--invalidation-mode=checked-hash`), lock hashes with `pip --require-hashes` or `uv.lock` |
| **C / C++ (`gcc`/`clang`)** | `-march=native`, `__DATE__`/`__TIME__`, absolute build dirs in DWARF/assert strings, linker build-ID | Explicit baseline ISA (`-march=x86-64-v2`), `-ffile-prefix-map=$PWD=.`, `-Wdate-time`, `-Wno-builtin-macro-redefined`, deterministic `ar D` (`ZERO_AR_DATE=1` on macOS) |
| **Rust (`cargo`/`rustc`)** | Build workspace paths in panic/debug info, floating `Cargo.lock`, toolchain drift | `--remap-path-prefix=$HOME=~/.home --remap-path-prefix=$PWD=/src`, `cargo build --locked --offline`, pin `rust-toolchain.toml` |
| **Go** | Host paths in stack traces, embedded VCS dirtiness, cgo host libs | `-trimpath -buildvcs=false`, `CGO_ENABLED=0`, pin Go toolchain via `go.mod` |
| **Node / JS bundlers** | Unpinned lockfile, dynamic `Date.now()` banners, parallel chunk hash order | `npm ci` / `--frozen-lockfile`, replace timestamp banners with commit SHA, sort plugin/manifest keys deterministically |
| **OCI / Docker** | Floating `:latest` base tags, `apt-get upgrade`, build-arg secrets baked in layer history | Pin `image@sha256:...`, snapshot repos or exact package versions, `--mount=type=secret`, set `SOURCE_DATE_EPOCH` in `FROM` build stage |

## Environment Normalization Checklist

- `SOURCE_DATE_EPOCH`: exact integer Unix timestamp of the commit (never `date +%s`).
- `TZ=UTC`: avoids local-timezone formatting inside codegen, docs, and archive writers.
- `LC_ALL=C` (or `C.UTF-8`): prevents collation order drift (`a, A, b` vs `A, B, a`).
- `umask 0022`: prevents group-writable vs owner-only permission bit drift (`0664` vs `0644`).
- Verify host-path absence: grep extracted text/metadata for `$PWD`, `$HOME`, `$USER`, and CI runner temp paths.

## What Cannot Be Forced Identical Without Policy

- Detached code-signing timestamps (RFC 3161 TSA) and external transparency-log inclusion proofs vary by signing time; hash and compare the **unsigned payload** separately from the signature envelope.
- Self-hosted remote build caches must key on input content digests, not wall-clock or branch names.
