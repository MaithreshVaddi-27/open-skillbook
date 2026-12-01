# Flags, Config Precedence & SDK Ergonomics

## 1. Flag, Env & Config Precedence (Universal Mental Model)

Follow strict least-surprising precedence (highest wins):
1. **Explicit CLI Flag** (`--timeout 10`)
2. **Environment Variable** (`MYTOOL_TIMEOUT=10`)
3. **Project Config File** (`./.mytool.toml` / `pyproject.toml`)
4. **User Global Config** (`$XDG_CONFIG_HOME/mytool/` or OS standard user config dir)
5. **Safe Built-In Default**

### Flag & Help Rules
- Support `-h`/`--help`, `--version`, `--json`, and `--yes`/`-y` (for any mutating/interactive step) consistently across subcommands.
- Group `--help` output cleanly with **2–3 realistic copy-pasteable examples** right near the top/bottom.
- Never accept passwords/API tokens *only* via positional/flag arguments (`--token xyz` leaks in shell history and process lists); prefer env vars or `--token-file` / `--token-stdin`.
- Deprecate old flags cleanly (`warn to stderr`, preserve alias for 1 major cycle) rather than silently breaking scripts.
