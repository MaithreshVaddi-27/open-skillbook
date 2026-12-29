#!/usr/bin/env python3
"""run_metamorphic_diff.py: Read-only fuzz harness auditor & opt-in differential/metamorphic runner.

Subcommands:
  audit-harness <target> [--json]
      Read-only static AST/text audit of Hypothesis, fast-check, proptest, atheris,
      and cargo-fuzz harnesses. Zero target code execution.
  diff --target <script> --reference <script> --generator ints|floats|strings|bytes|json
       [--max-iter 200] [--seed 42] [--timeout-ms 2000] [--abs-tol 0.0] [--rel-tol 0.0]
       [--allow-exec] [--json]
  metamorphic --target <script> --relation permutation|idempotent|add-irrelevant|scale-invariant
              --generator json|ints|strings|bytes [--max-iter 200] [--seed 42]
              [--timeout-ms 2000] [--allow-exec] [--json]

Target protocol (isolated subprocess per call, stdin/stdout JSON line):
  stdin:  {"input": <json-value>}
  stdout: {"ok": true, "value": <json-value>}  OR  {"ok": false, "error": "ErrType: msg"}

Safety:
  - Execution subcommands refuse to run without explicit --allow-exec; exit 2.
  - Zero shell invocation, strict per-call timeout, capped stdout/stderr (64 KiB).
  - Verifies 3/3 reproducibility before shrinking via 1-minimal ddmin; else labels FLAKY.

Exit codes: 0 clean, 1 P0/P1 findings or bugs/flakiness, 2 usage/auth/IO error.
"""

from __future__ import annotations

import argparse
import ast
import json
import math
import os
import random
import re
import subprocess
import sys
import zlib
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", ".venv", "venv", "__pycache__", "target"}
SELF_PATH = Path(__file__).resolve()
MAX_OUTPUT_BYTES = 65_536
MAX_FILE_BYTES = 1_000_000
JS_EXTS = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}
RS_EXTS = {".rs"}

UNSEEDED_JS_RE = re.compile(r"\bMath\.random\s*\(")
FC_PRE_RE = re.compile(r"\bfc\.pre\s*\(")
JS_CATCH_EMPTY_RE = re.compile(r"catch\s*(?:\([^)]*\))?\s*\{\s*(?://[^\n]*)?\}")
RS_ASSUME_RE = re.compile(r"\bprop_assume!\s*\(")
HYP_MARKER_RE = re.compile(r"(?:from\s+hypothesis|import\s+hypothesis|@given\b|import\s+atheris|atheris\.Setup)")
JS_FUZZ_MARKER_RE = re.compile(r"(?:fast-check|fc\.assert\s*\(|fc\.property\s*\()")
RS_FUZZ_MARKER_RE = re.compile(r"(?:proptest!|fuzz_target!)")


@dataclass
class Finding:
    severity: str
    rule: str
    location: str
    message: str


def _iter_files(target: Path) -> list[Path]:
    if target.is_symlink():
        return []
    if target.is_file():
        return [] if target.resolve() == SELF_PATH else [target]
    out: list[Path] = []
    for root, dirs, files in os.walk(target, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not (Path(root) / d).is_symlink())
        for name in sorted(files):
            fp = Path(root) / name
            if fp.is_symlink():
                continue
            try:
                if fp.resolve() == SELF_PATH or fp.stat().st_size > MAX_FILE_BYTES:
                    continue
            except OSError:
                continue
            out.append(fp)
    return out


def _is_given_decorator(dec: ast.expr) -> bool:
    if isinstance(dec, ast.Call):
        func = dec.func
        if isinstance(func, ast.Name) and func.id == "given":
            return True
        if isinstance(func, ast.Attribute) and func.attr == "given":
            return True
    return False


def _has_assertion(func_node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    for node in ast.walk(func_node):
        if isinstance(node, ast.Assert):
            return True
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Attribute):
                if node.func.attr.startswith("assert") or node.func.attr == "raises":
                    return True
            elif isinstance(node.func, ast.Name):
                if node.func.id.startswith("assert"):
                    return True
    return False


def _audit_python_harness(fp: Path, text: str, findings: list[Finding]) -> None:
    if not HYP_MARKER_RE.search(text):
        return
    try:
        tree = ast.parse(text, filename=str(fp))
    except SyntaxError:
        findings.append(Finding("P2", "syntax-error", str(fp), "Could not parse Python harness file"))
        return

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            is_prop = any(_is_given_decorator(d) for d in node.decorator_list)
            assume_count = 0
            for sub in ast.walk(node):
                if isinstance(sub, ast.Call):
                    name = sub.func.id if isinstance(sub.func, ast.Name) else sub.func.attr if isinstance(sub.func, ast.Attribute) else ""
                    if name == "assume":
                        assume_count += 1
                    if isinstance(sub.func, ast.Attribute) and sub.func.attr == "Random" and not sub.args and not sub.keywords:
                        findings.append(
                            Finding("P1", "unseeded-randomness", f"{fp}:{sub.lineno}", f"Unseeded Random() inside harness '{node.name}'")
                        )
                    if isinstance(sub.func, ast.Attribute) and isinstance(sub.func.value, ast.Name) and sub.func.value.id == "random":
                        if sub.func.attr in {"randint", "random", "choice", "uniform", "randbytes"}:
                            findings.append(
                                Finding("P1", "unseeded-randomness", f"{fp}:{sub.lineno}", f"Global random.{sub.func.attr}() inside harness '{node.name}'")
                            )
                elif isinstance(sub, ast.ExceptHandler):
                    body_silent = all(isinstance(stmt, (ast.Pass, ast.Return, ast.Continue)) for stmt in sub.body)
                    catches_broad = sub.type is None or (isinstance(sub.type, ast.Name) and sub.type.id in {"Exception", "BaseException"})
                    if catches_broad and body_silent:
                        findings.append(
                            Finding("P1", "swallowed-exception-in-harness", f"{fp}:{sub.lineno}", f"Broad silent exception handler inside '{node.name}' hides crashes")
                        )
            if is_prop and not _has_assertion(node):
                findings.append(
                    Finding("P1", "missing-assertion-in-property", f"{fp}:{node.lineno}", f"@given property '{node.name}' has no assertion or raises check")
                )
            if assume_count >= 2:
                findings.append(
                    Finding("P1", "unbounded-assume-filter", f"{fp}:{node.lineno}", f"Harness '{node.name}' uses {assume_count} assume() filters (risks example starvation)")
                )


def _audit_text_harness(fp: Path, text: str, findings: list[Finding]) -> None:
    ext = fp.suffix.lower()
    if ext in JS_EXTS and JS_FUZZ_MARKER_RE.search(text):
        for m in UNSEEDED_JS_RE.finditer(text):
            line = text.count("\n", 0, m.start()) + 1
            findings.append(Finding("P1", "unseeded-randomness", f"{fp}:{line}", "Math.random() inside fast-check harness breaks replay"))
        pre_hits = len(FC_PRE_RE.findall(text))
        if pre_hits >= 2:
            findings.append(Finding("P1", "unbounded-assume-filter", str(fp), f"{pre_hits} fc.pre() filters risk example starvation"))
        for m in JS_CATCH_EMPTY_RE.finditer(text):
            line = text.count("\n", 0, m.start()) + 1
            findings.append(Finding("P1", "swallowed-exception-in-harness", f"{fp}:{line}", "Empty catch block in JS/TS fuzz harness hides crashes"))
    elif ext in RS_EXTS and RS_FUZZ_MARKER_RE.search(text):
        assume_hits = len(RS_ASSUME_RE.findall(text))
        if assume_hits >= 2:
            findings.append(Finding("P1", "unbounded-assume-filter", str(fp), f"{assume_hits} prop_assume! filters risk example starvation"))


def _cmd_audit_harness(args: argparse.Namespace) -> int:
    target = Path(args.target)
    if not target.exists():
        print(f"Error: target not found: {target}", file=sys.stderr)
        return 2
    findings: list[Finding] = []
    for fp in _iter_files(target):
        if fp.suffix.lower() not in {".py", *JS_EXTS, *RS_EXTS}:
            continue
        try:
            text = fp.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if fp.suffix.lower() == ".py":
            _audit_python_harness(fp, text, findings)
        else:
            _audit_text_harness(fp, text, findings)

    payload = {"count": len(findings), "findings": [asdict(f) for f in findings]}
    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        print(f"Harness audit findings: {len(findings)}")
        for f in findings:
            print(f"  [{f.severity}] {f.rule} ({f.location}): {f.message}")
    return 1 if any(f.severity in ("P0", "P1") for f in findings) else 0


def _invoke_target(script: Path, inp: Any, timeout_ms: int) -> dict[str, Any]:
    cmd = [sys.executable, str(script)] if script.suffix.lower() == ".py" else [str(script)]
    req = json.dumps({"input": inp}, allow_nan=True) + "\n"
    try:
        proc = subprocess.run(
            cmd,
            input=req.encode("utf-8"),
            capture_output=True,
            timeout=max(0.05, timeout_ms / 1000.0),
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "TimeoutExpired: target exceeded timeout", "kind": "timeout"}
    except OSError as exc:
        return {"ok": False, "error": f"OSError: {exc}", "kind": "launch"}

    if len(proc.stdout) > MAX_OUTPUT_BYTES or len(proc.stderr) > MAX_OUTPUT_BYTES:
        return {"ok": False, "error": "OutputLimitExceeded", "kind": "output-cap"}
    if proc.returncode != 0:
        err_text = proc.stderr.decode("utf-8", errors="replace").strip()[:200]
        return {"ok": False, "error": f"ExitCode({proc.returncode}): {err_text}", "kind": "crash"}
    raw_out = proc.stdout.decode("utf-8", errors="replace").strip()
    try:
        parsed = json.loads(raw_out)
    except json.JSONDecodeError:
        return {"ok": False, "error": f"InvalidJSON: {raw_out[:120]}", "kind": "protocol"}
    if isinstance(parsed, dict) and "ok" in parsed:
        if parsed["ok"]:
            return {"ok": True, "value": parsed.get("value")}
        err = str(parsed.get("error", "Error"))
        return {"ok": False, "error": err, "kind": err.split(":", 1)[0]}
    return {"ok": True, "value": parsed}


def _values_equal(a: Any, b: Any, abs_tol: float, rel_tol: float, strict_signed_zero: bool) -> bool:
    if type(a) is bool or type(b) is bool:
        return type(a) is type(b) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        if math.isnan(a) and math.isnan(b):
            return True
        if strict_signed_zero and a == 0 and b == 0 and isinstance(a, float) and isinstance(b, float):
            if math.copysign(1.0, a) != math.copysign(1.0, b):
                return False
        if abs_tol > 0.0 or rel_tol > 0.0:
            return math.isclose(float(a), float(b), rel_tol=rel_tol, abs_tol=abs_tol)
        return a == b
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_values_equal(x, y, abs_tol, rel_tol, strict_signed_zero) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_values_equal(a[k], b[k], abs_tol, rel_tol, strict_signed_zero) for k in a)
    return a == b


def _generate_inputs(gen_name: str, max_iter: int, seed: int) -> list[Any]:
    rng = random.Random(seed)
    items: list[Any] = []
    if gen_name == "ints":
        items.extend([0, 1, -1, 127, 128, 255, 256, 32767, 32768, 65535, 65536, (1 << 31) - 1, -(1 << 31), (1 << 63) - 1])
        while len(items) < max_iter:
            items.append(rng.randint(-100_000, 100_000))
    elif gen_name == "floats":
        items.extend([0.0, -0.0, 1.0, -1.0, 5e-324, 1e-308, 1e308, float("inf"), float("-inf"), float("nan")])
        while len(items) < max_iter:
            items.append(rng.uniform(-1e6, 1e6))
    elif gen_name == "strings":
        items.extend(["", "a", "abc", "\x00", "'\"\\", "e\u0301", "\u202eabc", "🚀", "x" * 127, "x" * 128, "x" * 255, "x" * 256])
        alphabet = "abcdef0123456789 _-\n\x00é"
        while len(items) < max_iter:
            length = rng.randint(0, 160)
            items.append("".join(rng.choice(alphabet) for _ in range(length)))
    elif gen_name == "bytes":
        boundary_lens = [0, 1, 2, 15, 16, 126, 127, 128, 129, 255, 256, 300]
        for bl in boundary_lens:
            items.append([0x41] * bl)
        items.extend([[0x00] * 128, [0xFF] * 128, [0x7F, 0x80] * 64])
        while len(items) < max_iter:
            length = rng.randint(0, 260)
            items.append([rng.randint(0, 255) for _ in range(length)])
    elif gen_name == "json":
        items.extend([[], [1], [1, 2, 3], [3, 1, 2], [{"id": 1, "score": 5}, {"id": 2, "score": 5}], {"a": 1, "b": 2}])
        while len(items) < max_iter:
            length = rng.randint(1, 10)
            items.append([{"id": i, "score": rng.randint(0, 4)} for i in range(length)])
    return items[:max_iter]


def _ddmin(candidate: Any, fails: Callable[[Any], bool]) -> tuple[Any, int]:
    steps = 0
    if isinstance(candidate, (list, str)) and len(candidate) > 1:
        cur = candidate
        n = 2
        while len(cur) >= 2:
            chunk_size = max(1, len(cur) // n)
            reduced = False
            for start in range(0, len(cur), chunk_size):
                trial = cur[:start] + cur[start + chunk_size :]
                if not trial:
                    continue
                steps += 1
                if fails(trial):
                    cur = trial
                    n = max(n - 1, 2)
                    reduced = True
                    break
            if not reduced:
                if n >= len(cur):
                    break
                n = min(n * 2, len(cur))
        return cur, steps
    if isinstance(candidate, int) and not isinstance(candidate, bool):
        sign = -1 if candidate < 0 else 1
        lo, hi = 0, abs(candidate)
        best = candidate
        while lo <= hi:
            mid = (lo + hi) // 2
            trial = sign * mid
            steps += 1
            if fails(trial):
                best = trial
                hi = mid - 1
            else:
                lo = mid + 1
        return best, steps
    return candidate, steps


def _input_size(val: Any) -> int:
    if isinstance(val, (list, str, dict)):
        return len(val)
    return 1


def _run_execution_mode(args: argparse.Namespace, mode: str) -> int:
    if not args.allow_exec:
        print("Error: execution refused without explicit --allow-exec flag", file=sys.stderr)
        return 2
    target = Path(args.target)
    if not target.is_file() or target.is_symlink():
        print(f"Error: target script not found or symlink: {target}", file=sys.stderr)
        return 2
    ref: Path | None = None
    if mode == "diff":
        ref = Path(args.reference)
        if not ref.is_file() or ref.is_symlink():
            print(f"Error: reference script not found or symlink: {ref}", file=sys.stderr)
            return 2

    inputs = _generate_inputs(args.generator, args.max_iter, args.seed)
    buckets: dict[str, dict[str, Any]] = {}
    findings: list[Finding] = []

    def check_one(x: Any) -> tuple[bool, str, dict[str, Any], dict[str, Any]]:
        res_t = _invoke_target(target, x, args.timeout_ms)
        if mode == "diff":
            assert ref is not None
            res_r = _invoke_target(ref, x, args.timeout_ms)
            if not res_t["ok"] and not res_r["ok"]:
                ok = res_t.get("kind") == res_r.get("kind")
                return (not ok), f"error-mismatch:{res_t.get('kind')}:{res_r.get('kind')}", res_t, res_r
            if res_t["ok"] != res_r["ok"]:
                tag = f"ok-mismatch:t={res_t['ok']}:r={res_r['ok']}:{res_t.get('kind', res_r.get('kind', 'diff'))}"
                return True, tag, res_t, res_r
            eq = _values_equal(res_t["value"], res_r["value"], args.abs_tol, args.rel_tol, args.strict_signed_zero)
            return (not eq), "value-mismatch", res_t, res_r

        rel = args.relation
        if isinstance(x, list):
            tx = list(x)
            if rel == "permutation":
                perm_rng = random.Random(args.seed + zlib.crc32(repr(x).encode("utf-8", errors="replace")))
                perm_rng.shuffle(tx)
            elif rel == "add-irrelevant":
                tx.append({"id": "__irrelevant__", "score": -999999})
            elif rel == "scale-invariant" and all(isinstance(v, (int, float)) for v in tx):
                tx = [v * 2 for v in tx]
            elif rel == "idempotent":
                if not res_t["ok"]:
                    return True, f"crash:{res_t.get('kind')}", res_t, {}
                res_2 = _invoke_target(target, res_t["value"], args.timeout_ms)
                eq = res_2["ok"] and _values_equal(res_t["value"], res_2["value"], args.abs_tol, args.rel_tol, args.strict_signed_zero)
                return (not eq), f"metamorphic:{rel}", res_t, res_2
        else:
            tx = x
        res_2 = _invoke_target(target, tx, args.timeout_ms)
        if not res_t["ok"] or not res_2["ok"]:
            return True, f"crash:{res_t.get('kind', res_2.get('kind'))}", res_t, res_2
        if rel == "add-irrelevant" and isinstance(res_t["value"], list) and isinstance(res_2["value"], list):
            filtered = [item for item in res_2["value"] if not (isinstance(item, dict) and item.get("id") == "__irrelevant__")]
            eq = _values_equal(res_t["value"], filtered, args.abs_tol, args.rel_tol, args.strict_signed_zero)
        elif rel == "scale-invariant" and isinstance(res_t["value"], (int, float)) and isinstance(res_2["value"], (int, float)):
            eq = _values_equal(res_t["value"] * 2, res_2["value"], args.abs_tol, args.rel_tol, args.strict_signed_zero)
        else:
            eq = _values_equal(res_t["value"], res_2["value"], args.abs_tol, args.rel_tol, args.strict_signed_zero)
        return (not eq), f"metamorphic:{rel}", res_t, res_2

    for idx, x in enumerate(inputs):
        failed, tag, res_t, res_r = check_one(x)
        if not failed or tag in buckets:
            continue
        repro_hits = sum(1 for _ in range(3) if check_one(x)[0])
        if repro_hits < 3:
            sev = "P1"
            status = "FLAKY"
            shrunk = x
            shrink_steps = 0
        else:
            sev = "P0"
            status = "DETERMINISTIC"
            shrunk, shrink_steps = _ddmin(x, lambda cand: check_one(cand)[0])
        buckets[tag] = {
            "bucket": tag,
            "status": status,
            "repro_count": f"{repro_hits}/3",
            "found_at_iter": idx,
            "original_size": _input_size(x),
            "shrunk_size": _input_size(shrunk),
            "shrink_steps": shrink_steps,
            "shrunk_input": shrunk,
            "target_sample": res_t,
            "other_sample": res_r,
        }
        findings.append(
            Finding(
                sev,
                f"{mode}-{status.lower()}",
                f"{tag}@{idx}",
                f"{status} failure ({repro_hits}/3) shrunk size {_input_size(x)} -> {_input_size(shrunk)}",
            )
        )

    payload = {
        "count": len(findings),
        "findings": [asdict(f) for f in findings],
        "iterations": len(inputs),
        "seed": args.seed,
        "buckets": list(buckets.values()),
    }
    if args.json:
        print(json.dumps(payload, indent=2, allow_nan=True))
    else:
        print(f"Mode: {mode} | Iterations: {len(inputs)} | Seed: {args.seed} | Buckets: {len(buckets)}")
        for b in buckets.values():
            print(f"  [{b['status']}] {b['bucket']} ({b['repro_count']}) size {b['original_size']}->{b['shrunk_size']} shrunk={b['shrunk_input']!r}")
    return 1 if findings else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only harness auditor and opt-in differential/metamorphic runner.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_aud = sub.add_parser("audit-harness", help="Read-only static audit of property/fuzz harnesses.")
    p_aud.add_argument("target")
    p_aud.add_argument("--json", action="store_true")

    for mode_name in ("diff", "metamorphic"):
        p = sub.add_parser(mode_name, help=f"Run opt-in {mode_name} campaign (requires --allow-exec).")
        p.add_argument("--target", required=True)
        if mode_name == "diff":
            p.add_argument("--reference", required=True)
        else:
            p.add_argument("--relation", choices=("permutation", "idempotent", "add-irrelevant", "scale-invariant"), required=True)
        p.add_argument("--generator", choices=("ints", "floats", "strings", "bytes", "json"), default="bytes")
        p.add_argument("--max-iter", type=int, default=200)
        p.add_argument("--seed", type=int, default=42)
        p.add_argument("--timeout-ms", type=int, default=2000)
        p.add_argument("--abs-tol", type=float, default=0.0)
        p.add_argument("--rel-tol", type=float, default=0.0)
        p.add_argument("--strict-signed-zero", action="store_true")
        p.add_argument("--allow-exec", action="store_true", help="Explicitly authorize subprocess execution of target scripts.")
        p.add_argument("--json", action="store_true")

    args = parser.parse_args()
    if args.command == "audit-harness":
        return _cmd_audit_harness(args)
    return _run_execution_mode(args, args.command)


if __name__ == "__main__":
    sys.exit(main())
