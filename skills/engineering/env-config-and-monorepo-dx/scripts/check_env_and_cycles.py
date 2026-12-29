#!/usr/bin/env python3
"""check_env_and_cycles.py: Zero-dependency auditor for .env.example parity and
Python circular import cycles (via AST).

Detects:
- P0: Circular runtime import chains between local Python modules under target root
      (automatically ignores imports inside `if TYPE_CHECKING:` blocks)
- P1: Undocumented environment variables read via `os.getenv` / `os.environ` (Python AST)
      or `process.env.KEY` (JS/TS) missing from `.env.example` when `.env.example` exists
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", ".venv", "venv", "__pycache__", "tests", "__tests__"}
MAX_BYTES = 1_500_000
SELF_PATH = Path(__file__).resolve()

STANDARD_ENV_ALLOWLIST = {
    "PATH",
    "HOME",
    "USER",
    "SHELL",
    "TERM",
    "NO_COLOR",
    "CI",
    "DEBUG",
    "NODE_ENV",
    "PORT",
    "HOST",
    "TZ",
    "LANG",
    "PWD",
    "TMPDIR",
    "TEMP",
    "TMP",
    "PYTHONPATH",
    "VIRTUAL_ENV",
    "XDG_CONFIG_HOME",
    "XDG_CACHE_HOME",
    "APPDATA",
    "USERPROFILE",
}

ENV_ASSIGN_RE = re.compile(r"^\s*(?:export\s+)?([A-Z][A-Z0-9_]{1,})\s*=")
JS_ENV_RE = re.compile(r"\bprocess\.env\.([A-Z][A-Z0-9_]{1,})\b")


@dataclass
class EnvCycleFinding:
    severity: str
    rule: str
    location: str
    message: str


def _parse_env_example(env_path: Path) -> set[str]:
    keys: set[str] = set()
    for line in env_path.read_text(encoding="utf-8", errors="replace").splitlines():
        m = ENV_ASSIGN_RE.match(line)
        if m:
            keys.add(m.group(1))
    return keys


def _is_type_checking_if(node: ast.If) -> bool:
    t = node.test
    if isinstance(t, ast.Name) and t.id == "TYPE_CHECKING":
        return True
    if isinstance(t, ast.Attribute) and t.attr == "TYPE_CHECKING":
        return True
    return False


def _walk_files(root: Path, suffix: str | None = None) -> list[Path]:
    out: list[Path] = []
    for cur, dirs, names in os.walk(root, followlinks=False):
        cur_path = Path(cur)
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not (cur_path / d).is_symlink())
        for name in sorted(names):
            if suffix is not None and not name.endswith(suffix):
                continue
            fp = cur_path / name
            if not fp.is_symlink() and fp.is_file():
                out.append(fp)
    return out


def _scan_python_modules(root: Path) -> tuple[dict[str, set[str]], dict[str, str]]:
    """Build local Python module import graph and collect env var reads via AST."""
    py_files = [
        p
        for p in _walk_files(root, ".py")
        if p.resolve() != SELF_PATH and p.stat().st_size <= MAX_BYTES
    ]

    mod_to_file: dict[str, Path] = {}
    for p in py_files:
        rel = p.relative_to(root).with_suffix("")
        parts = list(rel.parts)
        if parts and parts[-1] == "__init__":
            parts = parts[:-1]
        if parts:
            mod_to_file[".".join(parts)] = p

    graph: dict[str, set[str]] = {m: set() for m in mod_to_file}
    env_refs: dict[str, str] = {}

    for mod, p in mod_to_file.items():
        rel_str = p.relative_to(root).as_posix()
        try:
            tree = ast.parse(p.read_text(encoding="utf-8", errors="replace"), filename=rel_str)
        except SyntaxError:
            continue

        pkg_parts = mod.split(".")[:-1]

        class Visitor(ast.NodeVisitor):
            def visit_If(self, node: ast.If) -> None:
                if _is_type_checking_if(node):
                    for stmt in node.orelse:
                        self.visit(stmt)
                    return
                self.generic_visit(node)

            def visit_Import(self, node: ast.Import) -> None:
                for alias in node.names:
                    if alias.name in mod_to_file and alias.name != mod:
                        graph[mod].add(alias.name)

            def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
                target_base = node.module or ""
                if node.level > 0:
                    up = node.level - 1
                    prefix = pkg_parts[: len(pkg_parts) - up] if up <= len(pkg_parts) else []
                    target_mod = ".".join(prefix + ([target_base] if target_base else []))
                else:
                    target_mod = target_base

                if target_mod in mod_to_file and target_mod != mod:
                    graph[mod].add(target_mod)
                for alias in node.names:
                    cand = f"{target_mod}.{alias.name}" if target_mod else alias.name
                    if cand in mod_to_file and cand != mod:
                        graph[mod].add(cand)

            def visit_Call(self, node: ast.Call) -> None:
                if isinstance(node.func, ast.Attribute) and node.func.attr in {"getenv", "get"}:
                    is_env_obj = (
                        (isinstance(node.func.value, ast.Name) and node.func.value.id == "os" and node.func.attr == "getenv")
                        or (isinstance(node.func.value, ast.Attribute) and node.func.value.attr == "environ")
                    )
                    if is_env_obj and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                        env_refs.setdefault(node.args[0].value, f"{rel_str}:{node.lineno}")
                self.generic_visit(node)

            def visit_Subscript(self, node: ast.Subscript) -> None:
                if (
                    isinstance(node.value, ast.Attribute)
                    and node.value.attr == "environ"
                    and isinstance(node.slice, ast.Constant)
                    and isinstance(node.slice.value, str)
                ):
                    env_refs.setdefault(node.slice.value, f"{rel_str}:{node.lineno}")
                self.generic_visit(node)

        Visitor().visit(tree)

    return graph, env_refs


def _find_cycles(graph: dict[str, set[str]]) -> list[list[str]]:
    state: dict[str, int] = {}  # 0=unvisited, 1=visiting, 2=done
    stack: list[str] = []
    cycles: list[list[str]] = []
    seen_sigs: set[tuple[str, ...]] = set()

    def dfs(node: str) -> None:
        state[node] = 1
        stack.append(node)
        for nxt in sorted(graph.get(node, ())):
            st = state.get(nxt, 0)
            if st == 0:
                dfs(nxt)
            elif st == 1 and nxt in stack:
                idx = stack.index(nxt)
                cyc = stack[idx:] + [nxt]
                canon = tuple(sorted(cyc[:-1]))
                if canon not in seen_sigs:
                    seen_sigs.add(canon)
                    cycles.append(cyc)
        stack.pop()
        state[node] = 2

    for node in sorted(graph):
        if state.get(node, 0) == 0:
            dfs(node)
    return cycles


def audit_workspace(root: Path, env_file: Path | None = None) -> list[EnvCycleFinding]:
    """Audit Python import cycles and .env.example parity across Python/JS/TS."""
    findings: list[EnvCycleFinding] = []
    graph, env_refs = _scan_python_modules(root)

    for cyc in _find_cycles(graph):
        findings.append(
            EnvCycleFinding(
                "P0",
                "circular-python-import",
                cyc[0],
                f"Circular import cycle detected: {' -> '.join(cyc)}",
            )
        )

    for p in _walk_files(root):
        if p.resolve() == SELF_PATH:
            continue
        if p.suffix.lower() not in {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"} or p.stat().st_size > MAX_BYTES:
            continue
        rel_str = p.relative_to(root).as_posix()
        for lineno, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
            if line.lstrip().startswith(("//", "/*", "*")):
                continue
            for m in JS_ENV_RE.finditer(line):
                env_refs.setdefault(m.group(1), f"{rel_str}:{lineno}")

    target_env = env_file if env_file is not None else (root / ".env.example")
    if target_env.is_file():
        documented = _parse_env_example(target_env)
        for key, loc in sorted(env_refs.items()):
            if key in STANDARD_ENV_ALLOWLIST:
                continue
            if key not in documented:
                findings.append(
                    EnvCycleFinding(
                        "P1",
                        "undocumented-env-var",
                        loc,
                        f"Environment variable `{key}` used in code is missing from `{target_env.name}`.",
                    )
                )
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check .env.example parity and AST circular Python imports.")
    parser.add_argument("target", type=Path, help="Project root directory to scan.")
    parser.add_argument("--env-file", type=Path, help="Optional path to .env.example (defaults to <target>/.env.example).")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.target.is_dir():
        print(f"ERROR: Target directory not found: {args.target}", file=sys.stderr)
        return 2

    findings = audit_workspace(args.target, env_file=args.env_file)
    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Env & Import Cycle Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
