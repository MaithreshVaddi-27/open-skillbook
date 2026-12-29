# Reproducible Builds Protocol ("Rebuild Twice and Diff")

Never declare a build reproducible from static flags alone — compare two independent builds executed under intentionally perturbed environments.

## 1. Controlled Perturbation Matrix

Run Build A and Build B from the exact same source commit while varying **every** common hidden input:

| Variable | Build A | Build B | Failure Exposed |
| :--- | :--- | :--- | :--- |
| Wall clock | `t0` | `t0 + 25 hours` | Embedded `__DATE__`, ZIP/tar/gzip/PDF timestamps |
| Working directory | `/tmp/build-alpha` | `/tmp/build-beta-longer-path` | Absolute paths in DWARF, `__FILE__`, `.pth`, RPATH |
| Timezone & Locale | `TZ=UTC LC_ALL=C` | `TZ=Pacific/Auckland LC_ALL=fr_FR.UTF-8` | Locale-sorted lists, local timestamp formatting |
| Parallelism | `-j1` | `-j8` | Race-ordered codegen, concatenated archives, linker input order |
| User / umask | `uid=1000 umask=0022` | `uid=2000 umask=0002` | Tar owner/gid headers, file permission drift (`0644` vs `0664`) |
| CPU / Hostname | host/container A | host/container B | `-march=native`, `gethostname()`, `uname -a` embeds |

## 2. Diff Triage Order

1. **Container-level inventory:** Compare member names first. Missing/extra entries (`P0`) mean conditional packaging, network-fetched artifacts, or failed codegen — fix before byte-diffing.
2. **Duplicate archive entries (`P1`):** ZIP and tar formats allow repeated entry names. Validators may read the first entry while installers extract the last (parser-differential hazard).
3. **Symlink/hardlink targets & mode bits (`P1`):** Verify executable bits (`0755` vs `0644`) and link targets match; differing `uid`/`gid` or `mtime` with identical content indicates metadata-only drift (`SOURCE_DATE_EPOCH`).
4. **Member ordering (`P1`):** Identical sets in different order indicate unsorted `os.listdir`/`readdir` or hash-randomized dict iteration.
5. **Content SHA-256 mismatch (`P0`):** Isolate the smallest differing file. Common causes: compressed container headers (`gzip` without `-n`), random build UUIDs, unsorted JSON/YAML keys, floating-point contraction differences across compilers, or unpinned transitive deps.

## 3. Manual Fallback (No Python)

- `tar`: `tar -tvf a.tar > a.list && tar -tvf b.tar > b.list && diff -u a.list b.list`
- `zip`/`whl`: `unzip -Z1 a.whl > a.names && unzip -Z1 b.whl > b.names && diff -u a.names b.names`
- Binary deep dive: run `diffoscope a b` when installed (deconstructs ELF/Mach-O/PE, `.pyc`, SQLite, and nested archives).
