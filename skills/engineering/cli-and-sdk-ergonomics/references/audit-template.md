# CLI & SDK Ergonomics Audit Template

```markdown
# CLI & SDK Ergonomics Report

- **Target:** `<CLI entrypoint, subcommands, output formatters, SDK client>`
- **Runtimes Tested:** `<macOS / Linux / Windows / TTY / Piped CI>`
- **Verification Tool:** `<scripts/audit_cli_ergonomics.py | Piped Smoke Tests | Static Review>`

---

## Ergonomics & CI-Breaking Defects (`P0` / `P1`)

| Severity | Location (`file:line`) | Defect Class | Observed Behavior | Concrete Fix |
| :---: | :--- | :--- | :--- | :--- |
| `P0/P1` | `<path:line>` | `<Prompt Hang / Zero Exit on Error / Stdout Pollution / ANSI Leak / Secret Flag>` | `<exact evidence>` | `<deterministic fix>` |

---

## CLI Contract Scorecard

| Dimension | Status (`PASS | FAIL | UNVERIFIED | N/A`) | Evidence / Notes |
| :--- | :---: | :--- |
| Clean `stdout` (Data) vs `stderr` (Logs/Errors) | `<status>` | `<--json \| jq pipe behavior>` |
| Non-TTY Safety (`isatty()` + `--yes` Non-Interactive Fallback) | `<status>` | `<echo \| cli behavior>` |
| Accurate POSIX Exit Codes (`0` / `1` / `2` / `130`) | `<status>` | `<error exit verification>` |
| `NO_COLOR` / `TERM=dumb` / Non-TTY ANSI Stripping | `<status>` | `<color guard check>` |
| Actionable Error Text & Cross-Platform Paths | `<status>` | `<pathlib / OS dirs>` |
```
