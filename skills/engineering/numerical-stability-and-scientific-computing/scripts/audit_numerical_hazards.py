#!/usr/bin/env python3
"""audit_numerical_hazards.py: Zero-dependency AST auditor for IEEE-754 and scientific Python bugs.

Inspects .py files via Python AST to detect:
- P0: Naive `log(sum(exp(...)))` / `np.log(np.sum(np.exp(...)))` overflow/underflow hazard
- P1: Catastrophic cancellation `exp(x) - 1` or `log(1 + x)` instead of `expm1`/`log1p`
- P1: Direct `==`/`!=` equality checks against non-zero floating-point constants
- P1: Global RNG state mutation (`random.seed(...)` / `np.random.seed(...)`) instead of isolated generators
- P1: `float32` array `.sum()` / `.mean()` missing `dtype=...64` accumulation precision
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", ".venv", "venv", "__pycache__", "tests", "__tests__"}
PY_EXTS = {".py"}
MAX_BYTES = 1_500_000
SELF_PATH = Path(__file__).resolve()


@dataclass
class NumericalFinding:
    severity: str
    rule: str
    location: str
    message: str


def _call_name(node: ast.AST) -> str:
    if isinstance(node, ast.Call):
        if isinstance(node.func, ast.Name):
            return node.func.id
        if isinstance(node.func, ast.Attribute):
            return node.func.attr
    return ""


def _has_unshifted_exp(node: ast.AST) -> bool:
    for sub in ast.walk(node):
        if _call_name(sub) == "exp" and isinstance(sub, ast.Call) and sub.args:
            arg = sub.args[0]
            if not (isinstance(arg, ast.BinOp) and isinstance(arg.op, ast.Sub)):
                return True
    return False


def scan_python(path: Path, rel: str) -> list[NumericalFinding]:
    findings: list[NumericalFinding] = []
    source = path.read_text(encoding="utf-8", errors="replace")
    try:
        tree = ast.parse(source, filename=rel)
    except SyntaxError:
        return findings

    has_float32_cast = "float32" in source

    def _is_float32_expr(node: ast.AST) -> bool:
        seg = ast.get_source_segment(source, node) or ""
        return "float32" in seg or "np.single" in seg

    class Visitor(ast.NodeVisitor):
        def __init__(self) -> None:
            self.f32_vars: list[set[str]] = [set()]

        def _visit_scoped(self, node: ast.AST) -> None:
            self.f32_vars.append(set(self.f32_vars[-1]))
            self.generic_visit(node)
            self.f32_vars.pop()

        def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
            self._visit_scoped(node)

        def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
            self._visit_scoped(node)

        def visit_Assign(self, node: ast.Assign) -> None:
            is_f32 = _is_float32_expr(node.value)
            for tgt in node.targets:
                if isinstance(tgt, ast.Name):
                    if is_f32:
                        self.f32_vars[-1].add(tgt.id)
                    else:
                        self.f32_vars[-1].discard(tgt.id)
            self.generic_visit(node)

        def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
            if isinstance(node.target, ast.Name) and node.value is not None:
                if _is_float32_expr(node.value):
                    self.f32_vars[-1].add(node.target.id)
                else:
                    self.f32_vars[-1].discard(node.target.id)
            self.generic_visit(node)
        def visit_Compare(self, node: ast.Compare) -> None:
            if any(isinstance(op, (ast.Eq, ast.NotEq)) for op in node.ops):
                all_operands = [node.left, *node.comparators]
                has_nonzero_float = any(
                    isinstance(op, ast.Constant)
                    and isinstance(op.value, float)
                    and op.value != 0.0
                    for op in all_operands
                )
                if has_nonzero_float:
                    findings.append(
                        NumericalFinding(
                            "P1",
                            "float-direct-equality",
                            f"{rel}:{node.lineno}",
                            "Direct `==`/`!=` with non-zero float literal; use `math.isclose()` / `np.isclose()` with tolerances.",
                        )
                    )
            self.generic_visit(node)

        def visit_BinOp(self, node: ast.BinOp) -> None:
            loc = f"{rel}:{node.lineno}"
            # Detect `exp(x) - 1`
            if isinstance(node.op, ast.Sub):
                if _call_name(node.left) == "exp" and isinstance(node.right, ast.Constant) and node.right.value in {1, 1.0}:
                    findings.append(
                        NumericalFinding(
                            "P1",
                            "catastrophic-cancellation-expm1-log1p",
                            loc,
                            "`exp(x) - 1` suffers cancellation near zero; use `math.expm1(x)` or `np.expm1(x)`.",
                        )
                    )
            # Detect `log(1 + x)` inside Call below; skip duplicate here
            self.generic_visit(node)

        def visit_Call(self, node: ast.Call) -> None:
            loc = f"{rel}:{node.lineno}"
            cname = _call_name(node)

            # 1. `log(sum(exp(...)))` without shift subtraction (`exp(x - m)`)
            if cname == "log" and node.args:
                arg0 = node.args[0]
                if _call_name(arg0) == "sum" and _has_unshifted_exp(arg0):
                    findings.append(
                        NumericalFinding(
                            "P0",
                            "naive-log-sum-exp",
                            loc,
                            "Naive `log(sum(exp(...)))` overflows/underflows; use max-shifted log-sum-exp or `scipy.special.logsumexp`.",
                        )
                    )
                # `log(1 + x)` or `log(x + 1)`
                if isinstance(arg0, ast.BinOp) and isinstance(arg0.op, ast.Add):
                    if any(isinstance(side, ast.Constant) and side.value in {1, 1.0} for side in (arg0.left, arg0.right)):
                        findings.append(
                            NumericalFinding(
                                "P1",
                                "catastrophic-cancellation-expm1-log1p",
                                loc,
                                "`log(1 + x)` loses precision near zero; use `math.log1p(x)` or `np.log1p(x)`.",
                            )
                        )

            # 2. Global RNG state mutation (`random.seed(...)` / `np.random.seed(...)`)
            if isinstance(node.func, ast.Attribute) and node.func.attr == "seed":
                val = node.func.value
                is_global_rng = (isinstance(val, ast.Name) and val.id == "random") or (
                    isinstance(val, ast.Attribute) and val.attr == "random"
                )
                if is_global_rng:
                    findings.append(
                        NumericalFinding(
                            "P1",
                            "global-rng-mutation",
                            loc,
                            "Global `.seed()` mutates shared RNG state; inject `random.Random(seed)` or `np.random.default_rng(seed)`.",
                        )
                    )

            # 3. `float32` sum/mean accumulation without upcast `dtype` (expression or tracked variable)
            if (
                has_float32_cast
                and isinstance(node.func, ast.Attribute)
                and node.func.attr in {"sum", "mean"}
                and not any(kw.arg == "dtype" for kw in node.keywords)
            ):
                recv = node.func.value
                recv_src = ast.get_source_segment(source, recv) or ""
                is_tracked_f32 = isinstance(recv, ast.Name) and recv.id in self.f32_vars[-1]
                if "float32" in recv_src or "f32" in recv_src.lower() or is_tracked_f32:
                    findings.append(
                        NumericalFinding(
                            "P1",
                            "float32-untyped-accumulation",
                            loc,
                            "Reduction on `float32` array omits `dtype=np.float64` accumulator, risking precision loss.",
                        )
                    )

            self.generic_visit(node)

    Visitor().visit(tree)
    return findings


def scan_target(target: Path) -> list[NumericalFinding]:
    if target.is_file():
        files = [target]
    else:
        files = []
        for dirpath, dirnames, filenames in os.walk(target, topdown=True, followlinks=False):
            dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
            cur = Path(dirpath)
            files.extend(cur / name for name in sorted(filenames))
    findings: list[NumericalFinding] = []
    for p in files:
        if p.is_dir() or p.is_symlink():
            continue
        if p.resolve() == SELF_PATH or p.stat().st_size > MAX_BYTES:
            continue
        if p.suffix.lower() not in PY_EXTS:
            continue
        rel = p.as_posix() if target.is_file() else p.relative_to(target).as_posix()
        findings.extend(scan_python(p, rel))
    return findings


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit scientific Python code for IEEE-754, cancellation, and RNG hazards.")
    ap.add_argument("target", nargs="?", default=".", help="File or directory to audit")
    ap.add_argument("--json", action="store_true", help="Emit JSON output")
    args = ap.parse_args()

    target = Path(args.target)
    if not target.exists():
        print(f"Target not found: {target}", file=sys.stderr)
        return 2

    findings = scan_target(target)
    blocking = [f for f in findings if f.severity in {"P0", "P1"}]
    if args.json:
        print(
            json.dumps(
                {
                    "target": str(target),
                    "count": len(findings),
                    "finding_count": len(findings),
                    "blocking_count": len(blocking),
                    "findings": [asdict(f) for f in findings],
                },
                indent=2,
            )
        )
    else:
        for f in findings:
            print(f"{f.severity} [{f.rule}] {f.location}: {f.message}")
        print(f"Numerical Stability Audit: {len(findings)} finding(s)")
    return 1 if blocking else 0


if __name__ == "__main__":
    sys.exit(main())
