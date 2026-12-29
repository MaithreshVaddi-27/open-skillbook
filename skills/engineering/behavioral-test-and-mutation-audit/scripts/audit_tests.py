#!/usr/bin/env python3
"""audit_tests.py: Zero-dependency static test-suite hygiene auditor.

Uses Python AST on .py test files (avoiding string/fixture false positives) and focused
patterns on JS/TS/Go/Rust/Java/Ruby tests to detect:
- P0: tautological `assert True` / `expect(true).toBe(true)` and swallowed errors (`except ...: pass`)
- P1: skipped/disabled tests (`@pytest.mark.skip`, `@unittest.skip`, `.skip(`, `t.Skip(`) and sleep() in tests
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", ".venv", "venv", "__pycache__"}
TEST_EXTS = {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".go", ".rs", ".java", ".rb"}
MAX_BYTES = 1_500_000

NON_PY_RULES: list[tuple[str, str, re.Pattern[str], str]] = [
    (
        "P0",
        "tautological-assertion",
        re.compile(r"expect\(\s*true\s*\)\.toBe\(\s*true\s*\)", re.I),
        "Assertion always succeeds regardless of product behavior; assert real output or invariant.",
    ),
    (
        "P0",
        "swallowed-error-in-test",
        re.compile(r"^\s*catch\s*\([^)]*\)\s*\{\s*\}\s*$"),
        "Test swallows exception silently; use explicit rejects/throw checks or let errors fail.",
    ),
    (
        "P1",
        "skipped-test",
        re.compile(r"\b(?:it|test|describe)\.skip\s*\(|\bxit\s*\(|\bt\.Skip(?:f)?\s*\("),
        "Skipped/disabled test hides regressions; fix, remove, or document explicit environment guard.",
    ),
    (
        "P1",
        "sleep-in-test",
        re.compile(r"\bThread\.sleep\s*\(|\bnew\s+Promise\([^)]*setTimeout\b"),
        "Hardcoded sleep causes timing flakes and slow CI; synchronize on events, futures, or injected clock.",
    ),
]


@dataclass
class TestAuditFinding:
    severity: str
    rule: str
    location: str
    message: str


def is_test_file(path: Path) -> bool:
    name = path.name.lower()
    return (
        path.suffix.lower() in TEST_EXTS
        and (
            name.startswith("test_")
            or name.endswith(("_test.py", "_test.go", ".test.js", ".test.ts", ".test.tsx", ".spec.js", ".spec.ts", ".spec.tsx"))
            or "tests" in {part.lower() for part in path.parts}
            or "__tests__" in {part.lower() for part in path.parts}
        )
    )


def _decorator_name(dec: ast.expr) -> str:
    node = dec.func if isinstance(dec, ast.Call) else dec
    parts: list[str] = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
    return ".".join(reversed(parts))


def scan_python(path: Path, rel: str) -> list[TestAuditFinding]:
    """Use Python AST so string fixtures inside tests never cause false positives."""
    findings: list[TestAuditFinding] = []
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"), filename=rel)
    except SyntaxError:
        return findings

    for node in ast.walk(tree):
        if isinstance(node, ast.Assert) and isinstance(node.test, ast.Constant) and node.test.value is True:
            findings.append(
                TestAuditFinding(
                    "P0",
                    "tautological-assertion",
                    f"{rel}:{node.lineno}",
                    "`assert True` always succeeds; assert real output or invariant.",
                )
            )
        elif isinstance(node, ast.ExceptHandler) and len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
            findings.append(
                TestAuditFinding(
                    "P0",
                    "swallowed-error-in-test",
                    f"{rel}:{node.lineno}",
                    "Test swallows exception silently (`except: pass`); use assertRaises or let errors fail.",
                )
            )
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for dec in node.decorator_list:
                dname = _decorator_name(dec)
                if dname in {"pytest.mark.skip", "unittest.skip"} or dname.endswith(".skip"):
                    findings.append(
                        TestAuditFinding(
                            "P1",
                            "skipped-test",
                            f"{rel}:{dec.lineno}",
                            "Skipped test hides regressions; fix, remove, or guard explicitly.",
                        )
                    )
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "sleep":
            if isinstance(node.func.value, ast.Name) and node.func.value.id in {"time", "asyncio"}:
                findings.append(
                    TestAuditFinding(
                        "P1",
                        "sleep-in-test",
                        f"{rel}:{node.lineno}",
                        "Hardcoded `sleep()` in test causes timing flakes; use events or injected clocks.",
                    )
                )
    return findings


def scan_non_python(path: Path, rel: str) -> list[TestAuditFinding]:
    """Scan non-Python test files line-by-line."""
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    findings: list[TestAuditFinding] = []
    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith(("//", "*", "/*")):
            continue
        for sev, rule_id, pat, msg in NON_PY_RULES:
            if pat.search(line):
                findings.append(TestAuditFinding(sev, rule_id, f"{rel}:{lineno}", msg))
    return findings



def _walk_files(root: Path, skip_dirs: set[str]) -> list[Path]:
    out: list[Path] = []
    for cur, dirs, names in os.walk(root, followlinks=False):
        cur_path = Path(cur)
        dirs[:] = sorted(d for d in dirs if d not in skip_dirs and not (cur_path / d).is_symlink())
        for name in sorted(names):
            fp = cur_path / name
            if not fp.is_symlink() and fp.is_file():
                out.append(fp)
    return out

def _run_mutant_smoke(src_file: Path, test_target: Path, max_mutants: int, timeout_s: int) -> tuple[list[TestAuditFinding], dict]:
    """Mutate comparison/arithmetic AST operators in a temp copy and verify unittest catches them."""
    if not src_file.is_file() or src_file.is_symlink():
        raise ValueError(f"Source file not found or symlink: {src_file}")
    source = src_file.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(src_file))
    swap_map = {
        ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt,
        ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Add: ast.Sub, ast.Sub: ast.Add,
    }
    sites: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Compare) and len(node.ops) == 1 and type(node.ops[0]) in swap_map:
            sites.append((node.lineno, type(node.ops[0]).__name__))
        elif isinstance(node, ast.BinOp) and type(node.op) in swap_map:
            sites.append((node.lineno, type(node.op).__name__))
    sites = sites[: max(1, max_mutants)]
    findings: list[TestAuditFinding] = []
    killed = 0
    survived = 0

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        shutil.copy2(src_file, tmp / src_file.name)
        tests_dir = tmp / "tests"
        tests_dir.mkdir()
        if test_target.is_file():
            shutil.copy2(test_target, tests_dir / test_target.name)
        else:
            for tf in _walk_files(test_target, SKIP_DIRS):
                if tf.suffix == ".py":
                    shutil.copy2(tf, tests_dir / tf.name)

        env = os.environ.copy()
        env["PYTHONPATH"] = str(tmp)
        baseline = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", str(tests_dir), "-q"],
            cwd=str(tmp), env=env, capture_output=True, text=True, timeout=timeout_s, check=False,
        )
        if baseline.returncode != 0:
            raise ValueError(f"Baseline test suite failed inside temp copy (exit {baseline.returncode}); fix tests before mutant smoke.")

        class _SingleMutator(ast.NodeTransformer):
            def __init__(self, target_idx: int) -> None:
                self.target_idx = target_idx
                self.seen = 0

            def visit_Compare(self, node: ast.Compare) -> ast.AST:
                node = self.generic_visit(node)  # type: ignore[assignment]
                if len(node.ops) == 1 and type(node.ops[0]) in swap_map:
                    if self.seen == self.target_idx:
                        node.ops[0] = swap_map[type(node.ops[0])]()
                    self.seen += 1
                return node

            def visit_BinOp(self, node: ast.BinOp) -> ast.AST:
                node = self.generic_visit(node)  # type: ignore[assignment]
                if type(node.op) in swap_map:
                    if self.seen == self.target_idx:
                        node.op = swap_map[type(node.op)]()
                    self.seen += 1
                return node

        for idx, (lineno, op_name) in enumerate(sites):
            mut_tree = _SingleMutator(idx).visit(ast.parse(source, filename=str(src_file)))
            ast.fix_missing_locations(mut_tree)
            (tmp / src_file.name).write_text(ast.unparse(mut_tree) + "\n", encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, "-m", "unittest", "discover", "-s", str(tests_dir), "-q"],
                cwd=str(tmp), env=env, capture_output=True, text=True, timeout=timeout_s, check=False,
            )
            if proc.returncode == 0:
                survived += 1
                findings.append(
                    TestAuditFinding(
                        "P1",
                        "survived-mutant",
                        f"{src_file.name}:{lineno}",
                        f"Mutant #{idx + 1} ({op_name}) survived unittest suite; strengthen boundary assertion.",
                    )
                )
            else:
                killed += 1

    return findings, {"mutants_tested": killed + survived, "killed": killed, "survived": survived}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Static test-suite hygiene auditor and opt-in Python AST mutant smoke.")
    parser.add_argument("target", type=Path, help="Test file or tests directory.")
    parser.add_argument("--mutant-smoke", action="store_true", help="Run opt-in AST mutant smoke in temp copy (requires --src and --allow-exec).")
    parser.add_argument("--src", type=Path, help="Python source file to mutate under --mutant-smoke.")
    parser.add_argument("--max-mutants", type=int, default=5)
    parser.add_argument("--timeout-s", type=int, default=15)
    parser.add_argument("--allow-exec", action="store_true", help="Explicitly authorize executing unittest in a temp copy.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.target.exists():
        print(f"ERROR: Target not found: {args.target}", file=sys.stderr)
        return 2

    if args.mutant_smoke:
        if not args.allow_exec:
            print("ERROR: --mutant-smoke requires explicit --allow-exec authorization.", file=sys.stderr)
            return 2
        if not args.src:
            print("ERROR: --mutant-smoke requires --src <module.py>.", file=sys.stderr)
            return 2
        try:
            findings, summary = _run_mutant_smoke(args.src, args.target, args.max_mutants, args.timeout_s)
        except (ValueError, SyntaxError, OSError, subprocess.TimeoutExpired) as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings], "summary": summary}, indent=2))
        else:
            print(f"Mutant Smoke: killed={summary['killed']} survived={summary['survived']} (total={summary['mutants_tested']})")
            for f in findings:
                print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")
        return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0

    files = [args.target] if args.target.is_file() else _walk_files(args.target, SKIP_DIRS)
    base = args.target.parent if args.target.is_file() else args.target
    findings: list[TestAuditFinding] = []

    for p in files:
        if any(part in SKIP_DIRS for part in p.parts) or not p.is_file() or p.is_symlink() or p.stat().st_size > MAX_BYTES:
            continue
        if args.target.is_file() or is_test_file(p):
            rel = p.relative_to(base).as_posix() if p != base else p.name
            if p.suffix.lower() == ".py":
                findings.extend(scan_python(p, rel))
            else:
                findings.extend(scan_non_python(p, rel))

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Test Hygiene Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
