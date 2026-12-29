#!/usr/bin/env python3
"""audit_training_logs.py: Pure-stdlib ML training curve forensics & zero-PyTorch AST auditor.

Subcommands:
  logs <metrics.csv|jsonl> [--clip-threshold 1.0] [--json]
  audit-code <target> [--json]

Zero third-party imports, zero network, zero dynamic code execution, pruned os.walk, skips symlinks.
Exit codes: 0 clean, 1 P0/P1 findings, 2 usage/IO error.
"""

from __future__ import annotations

import argparse
import ast
import csv
import json
import math
import os
import statistics
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", ".venv", "venv", "__pycache__"}
SELF_PATH = Path(__file__).resolve()
MAX_BYTES = 5_000_000


@dataclass
class Finding:
    severity: str
    rule: str
    location: str
    message: str


def _walk_py(root: Path) -> list[Path]:
    out: list[Path] = []
    for cur, dirs, names in os.walk(root, followlinks=False):
        cur_path = Path(cur)
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not (cur_path / d).is_symlink())
        for name in sorted(names):
            if not name.endswith(".py"):
                continue
            fp = cur_path / name
            if not fp.is_symlink() and fp.is_file():
                out.append(fp)
    return out


def _to_float(val: Any) -> float | None:
    if val is None or val == "":
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def _load_rows(path: Path) -> list[dict[str, Any]]:
    text = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix.lower() in {".jsonl", ".ndjson"}:
        rows = []
        for idx, line in enumerate(text.splitlines(), start=1):
            stripped = line.strip()
            if not stripped:
                continue
            obj = json.loads(stripped)
            if not isinstance(obj, dict):
                raise ValueError(f"Line {idx} is not a JSON object")
            rows.append(obj)
        return rows
    reader = csv.DictReader(text.splitlines())
    return list(reader)


def analyze_logs(rows: list[dict[str, Any]], clip_threshold: float) -> list[Finding]:
    if not rows:
        raise ValueError("Metrics file contains zero rows")
    findings: list[Finding] = []
    losses: list[tuple[Any, float]] = []
    val_losses: list[tuple[Any, float]] = []
    grads: list[tuple[Any, float]] = []
    seen_nan = False

    for idx, row in enumerate(rows):
        step = row.get("step", idx)
        loss = _to_float(row.get("train_loss") if "train_loss" in row else row.get("loss"))
        vloss = _to_float(row.get("val_loss"))
        gnorm = _to_float(row.get("grad_norm"))

        if loss is not None:
            if not math.isfinite(loss):
                if not seen_nan:
                    findings.append(Finding("P0", "nan-or-inf-loss", f"step:{step}", f"Non-finite training loss ({loss}) first observed at step {step}."))
                    seen_nan = True
            else:
                if len(losses) >= 5:
                    med = statistics.median(v for _, v in losses[-5:])
                    if med > 0 and loss > med * 3.0:
                        findings.append(Finding("P1", "loss-spike", f"step:{step}", f"Loss jumped to {loss:.4g} (>3x recent median {med:.4g})."))
                losses.append((step, loss))
        if vloss is not None and math.isfinite(vloss):
            val_losses.append((step, vloss))
        if gnorm is not None:
            if not math.isfinite(gnorm):
                findings.append(Finding("P0", "nan-or-inf-grad", f"step:{step}", f"Non-finite grad_norm ({gnorm}) at step {step}."))
            else:
                grads.append((step, gnorm))
                if gnorm > 100.0:
                    findings.append(Finding("P1", "exploding-grad-norm", f"step:{step}", f"Exploding grad_norm={gnorm:.2f} (>100)."))

    if grads:
        pinned = sum(1 for _, g in grads if abs(g - clip_threshold) <= max(1e-4, clip_threshold * 0.02))
        if len(grads) >= 4 and pinned / len(grads) >= 0.5:
            findings.append(Finding("P1", "grad-norm-saturation", f"grads:{len(grads)}", f"{pinned}/{len(grads)} steps pinned near clip threshold {clip_threshold}."))

    if len(val_losses) >= 3 and len(losses) >= 3:
        recent_val = [v for _, v in val_losses[-3:]]
        train_falling = losses[-1][1] < losses[-3][1]
        val_rising = recent_val[0] < recent_val[1] < recent_val[2]
        if train_falling and val_rising:
            findings.append(
                Finding("P1", "train-val-divergence", f"step:{val_losses[-1][0]}", f"Train loss fell ({losses[-3][1]:.4g}->{losses[-1][1]:.4g}) while val_loss rose ({recent_val[0]:.4g}->{recent_val[2]:.4g}).")
            )
    return findings


def _call_name(node: ast.Call) -> str:
    if isinstance(node.func, ast.Attribute):
        return node.func.attr
    if isinstance(node.func, ast.Name):
        return node.func.id
    return ""


def audit_code_file(fp: Path, base: Path) -> list[Finding]:
    try:
        text = fp.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(text, filename=str(fp))
    except (OSError, SyntaxError):
        return []
    rel = fp.relative_to(base).as_posix() if fp != base else fp.name
    findings: list[Finding] = []
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)]
    names = {_call_name(c) for c in calls}
    has_backward = "backward" in names
    has_step = "step" in names
    has_zero_grad = "zero_grad" in names
    has_eval = "eval" in names
    has_train = "train" in names
    has_no_grad = bool(names & {"no_grad", "inference_mode"})
    has_bf16 = "bfloat16" in text or ".half(" in text
    has_scaler = "GradScaler" in text

    if has_backward and has_step and not has_zero_grad:
        findings.append(Finding("P0", "missing-zero-grad", rel, "Calls .backward() and .step() without visible zero_grad()."))
    if has_eval and not has_no_grad and has_backward:
        findings.append(Finding("P1", "eval-without-no-grad", rel, "Training script calls .eval() without visible no_grad()/inference_mode()."))
    if has_eval and has_backward and not has_train:
        findings.append(Finding("P2", "missing-model-train-restore", rel, "Calls .eval() in training file without visible .train() restore."))
    if has_bf16 and has_step and not has_scaler and "float32" not in text:
        findings.append(Finding("P1", "bf16-master-weight-risk", rel, "Uses bfloat16/.half() with optimizer step without visible fp32 master/GradScaler."))
    if has_backward and "world_size" in text and "DistributedDataParallel" in text:
        findings.append(Finding("P1", "ddp-loss-scale-check", rel, "DDP averages gradients automatically; audit manual world_size scaling near loss.backward()."))
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="ML training dynamics log & AST auditor.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_log = sub.add_parser("logs")
    p_log.add_argument("target", type=Path)
    p_log.add_argument("--clip-threshold", type=float, default=1.0)
    p_log.add_argument("--json", action="store_true")

    p_code = sub.add_parser("audit-code")
    p_code.add_argument("target", type=Path)
    p_code.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    try:
        if args.command == "logs":
            if not args.target.is_file() or args.target.is_symlink():
                print(f"Error: metrics file not found or symlink: {args.target}", file=sys.stderr)
                return 2
            if args.target.stat().st_size > MAX_BYTES:
                raise ValueError("Metrics file exceeds 5 MB safety cap")
            rows = _load_rows(args.target)
            findings = analyze_logs(rows, args.clip_threshold)
        else:
            if not args.target.exists():
                print(f"Error: target not found: {args.target}", file=sys.stderr)
                return 2
            files = [args.target] if args.target.is_file() else _walk_py(args.target)
            base = args.target.parent if args.target.is_file() else args.target
            findings = []
            for fp in files:
                if fp.resolve() == SELF_PATH or fp.is_symlink() or fp.stat().st_size > MAX_BYTES:
                    continue
                findings.extend(audit_code_file(fp, base))
    except (ValueError, json.JSONDecodeError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Training Dynamics Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")
    return 1 if any(f.severity in ("P0", "P1") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
