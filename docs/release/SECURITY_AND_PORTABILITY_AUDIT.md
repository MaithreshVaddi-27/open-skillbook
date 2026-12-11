# Security and Portability Audit — Independent Full Audit

All checks below were executed or code-read this cycle. "Clean" means the
stated sweep/command produced zero hits on the stated scope — not a proof
of absence beyond that scope.

## Security checks executed

| Check | Command / method | Result |
| :--- | :--- | :--- |
| Secrets in tracked text (excl. `tests/fixtures/`) | `git grep` for `sk_live_…`, `ghp_…`, `AKIA…`, private-key headers | 0 hits |
| Unsafe execution in skill/repo scripts | grep `shell=True`, `eval(`, `exec(` | Only fixed-argv sites below; auditor detection-patterns mention them as strings |
| `shell=True` sites (3) | Code-read `scripts/distribution_smoke.py`, `trigger_eval.py`, `harness_smoke.py` | All use `subprocess.list2cmdline(argv)` with code-controlled argv on Windows, list-form without shell elsewhere; prompt travels as one quoted argument. Acceptable; no user input reaches argv construction except repo path (`str(REPO)`, code-derived) |
| Prompt-injection boundary in skills | Validator requires untrusted-content clause; sweep confirms all 50 bodies contain it | Present 50/50. Routing-level injection tested by `adv-01` (pass) / `adv-03` (new, unscored-live) |
| Path traversal / symlink escape | Umbrella audit (28 auditors incl. symlink-skipping dir walks) | 0 findings. `validate_skills.py` rejects symlinked `SKILL.md` |
| DNS rebinding (preflight probe) | Code-read `_resolve_validated` + pinned HTTP/HTTPS/TLS connections (dial validated IP, keep hostname for Host/SNI); `tests/test_website_launch_readiness.py::test_fetch_pins_validated_ip_against_dns_rebinding` | Fixed prior cycle; regression test green in suite |
| Temp files / permissions | Code-read: `tempfile.TemporaryDirectory` in all runners/smokes; harness smoke copies (never symlinks) into throwaway projects; auto-approve flags scoped to empty temp projects | OK. Never point `harness_smoke.py` at a real repo |
| CI supply chain | `.github/workflows/validate.yml`: `permissions: contents: read`; `checkout`/`setup-python`/`setup-node` pinned to full SHAs; own pipeline auditor | 0 findings; no `pull_request_target`, no unpinned actions |
| Credential handling (this audit) | Read-only auth-status checks only (`claude`/`droid`/`freehand status`/`doctor`) | No secrets read, printed, logged, or committed. Freehand auth file mode 0o600 (doctor) |

Script-ecosystem scope note: 44 skill helpers verified on fixtures/sweeps
only; auditor precision/recall on arbitrary real-world repos remains
unmeasured (REMAINING R7). Zero findings ≠ secure — skills state this.

## Portability

| Surface | Evidence | Verdict |
| :--- | :--- | :--- |
| macOS (local) | Full gate suite this cycle: validator, 110 tests, umbrella, distribution 9/9 | PASS (this machine: Python 3.12.16, Node v24.22.1) |
| Linux / Windows (committed tree) | CI runs 48745676054, 48753435527, 48754459857: validate 3 OS × Python 3.10/3.12/3.13 + distribution ×3 OS, all success | PASS for baseline `e49ae33` |
| Linux / Windows (this fix wave) | New code is stdlib-only, UTF-8/`errors="replace"` decoding, `list2cmdline` pattern reused; unit tests run in the same CI matrix **on push** | **CI-PENDING** — not yet pushed (approval gate). Do not quote as verified |
| Python versions | No 3.11+-only APIs found (grep `tomllib`/`ExceptionGroup`/`datetime.UTC`/`StrEnum`: clean); no POSIX-only modules (`pwd`/`fcntl`/`termios`/`os.fork`: clean). `dict[str \| None, int]` annotation is 3.10-safe under `from __future__ import annotations` | Floor 3.10 stands, CI-matrix-backed |
| Shells / encoding | Windows cp1252 lesson applied: all subprocess decoding UTF-8+replace; `NO_COLOR=1` discovery smoke (ANSI split the asserted phrase) | Learned fixes in CI history (`c7d951c` etc.) |
| Performance | Validator ~0.15 s; ablation scorer ~0.04 s; manifest check ~0.04 s; tests ~12–14 s; distribution smoke ~7.7 s (npx network-bound); live trigger trials 57–100 s (model-bound, see routing report) | No script-side bottleneck; model/network-bound steps labeled |

Interactive-shell behavior (TTY prompts, host restart-after-install notes)
remains untested by definition — CI and headless smokes cannot cover it.
