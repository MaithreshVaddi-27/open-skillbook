# Streams, Non-Interactive Prompts, Colors & Signals

## 1. Stream Hygiene (`stdout` vs `stderr`)

- **`stdout`:** Primary structured output ONLY (`--json` objects, CSV rows, generated code, file paths). Never print banners, `"Done!"`, or spinner frames to `stdout` when `--json` is active (or better: send all status/progress to `stderr` always).
- **`stderr`:** Progress spinners, warnings, debug traces, and actionable error messages.
- **Pipe Compatibility:** Handle `BrokenPipeError` (`SIGPIPE`) gracefully when downstream commands (`head`, `grep -q`) close the pipe early so the CLI doesn't vomit a Python/Node traceback.

---

## 2. TTY & CI Safety Rules

| Condition | Interactive Terminal (`isatty()`) | Piped / CI (`!isatty()`) |
| :--- | :--- | :--- |
| **Confirmation Prompt** | Prompt cleanly with clear default (`[y/N]`) unless `--yes` is passed | **Never hang!** Require `--yes`/`--force`, or exit `2` explaining exact non-interactive flag. |
| **Progress Spinner** | Animated single-line status on `stderr` | Suppress animation; emit concise line milestones (or silent) on `stderr`. |
| **ANSI Colors** | Enable only unless `NO_COLOR` is non-empty or `TERM=dumb` | Strip all ANSI escape codes so CI logs stay grep-friendly. |
| **Interrupt (`Ctrl+C` / `SIGINT`)** | Clean up temp locks/children and exit `130` (`128 + 2`) without huge stack trace | Same clean teardown without orphaned background child processes. |
