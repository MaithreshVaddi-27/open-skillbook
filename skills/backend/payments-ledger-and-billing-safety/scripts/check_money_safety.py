#!/usr/bin/env python3
"""check_money_safety.py: Static auditor for common billing, currency float, and client-amount hazards.

Detects:
- P0: Binary float parsing/casting on currency names (`float(amount)`, `parseFloat(price)`)
- P0: Client request body amount/price (`req.body.amount`, `request.json["price"]`) read in handler code
- P1: Floating-point rate/tax math on money-named variables (e.g. `amount * 1.08`)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", ".venv", "venv", "__pycache__", "tests", "__tests__"}
CODE_EXTS = {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".go", ".rb", ".java", ".php"}
MAX_BYTES = 1_500_000
SELF_PATH = Path(__file__).resolve()

MONEY_VAR = r"(?:amount|price|subtotal|tax|fee|discount|balance|refund|cost|order_?total|cart_?total|grand_?total|total_?(?:cents|amount|price|usd|eur|gbp|jpy))"
BILLING_CONTEXT_RE = re.compile(r"(?:stripe|invoice|payment|checkout|currency|billing|ledger|cents|decimal|wallet|subscription)", re.I)

RULES: list[tuple[str, str, re.Pattern[str], str]] = [
    (
        "P0",
        "float-currency-cast",
        re.compile(rf"\b(?:float|parseFloat|Number)\s*\(\s*[A-Za-z0-9_.]*(?:{MONEY_VAR}|total)\s*\)", re.I),
        "Do not cast currency values to binary float/Number; use integer minor units or Decimal.",
    ),
    (
        "P0",
        "client-amount-trust",
        re.compile(rf"\b(?:req\.body|request\.json|request\.data|payload)\b[^\n;]*\b(?:unit_amount|amount|price|discount_percent|total)\b", re.I),
        "Verify pricing/amounts strictly from server-side catalog DB instead of trusting request body values.",
    ),
    (
        "P1",
        "float-currency-arithmetic",
        re.compile(rf"\b[A-Za-z0-9_]*{MONEY_VAR}[A-Za-z0-9_]*\s*[*\/]\s*\d+\.\d+|\b\d+\.\d+\s*[*\/]\s*[A-Za-z0-9_]*{MONEY_VAR}", re.I),
        "Floating-point multiplication/division on money variable risks rounding drift; use Decimal + explicit rounding.",
    ),
]
BARE_TOTAL_ARITH_RE = re.compile(r"\b[A-Za-z0-9_]*total[A-Za-z0-9_]*\s*[*\/]\s*\d+\.\d+|\b\d+\.\d+\s*[*\/]\s*[A-Za-z0-9_]*total\b", re.I)


@dataclass
class MoneyFinding:
    severity: str
    rule: str
    location: str
    message: str


def scan_file(path: Path, root: Path) -> list[MoneyFinding]:
    """Scan a source file for money math and client-price trust hazards."""
    text = path.read_text(encoding="utf-8", errors="replace")
    has_billing_ctx = bool(BILLING_CONTEXT_RE.search(text))
    lines = text.splitlines()
    rel = path.relative_to(root).as_posix() if path != root else path.name
    findings: list[MoneyFinding] = []
    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith(("#", "//", "*")):
            continue
        matched_arith = False
        for sev, rule_id, pat, msg in RULES:
            if pat.search(line):
                findings.append(MoneyFinding(sev, rule_id, f"{rel}:{lineno}", msg))
                if rule_id == "float-currency-arithmetic":
                    matched_arith = True
        if not matched_arith and has_billing_ctx and BARE_TOTAL_ARITH_RE.search(line):
            findings.append(
                MoneyFinding(
                    "P1",
                    "float-currency-arithmetic",
                    f"{rel}:{lineno}",
                    "Floating-point multiplication/division on money variable risks rounding drift; use Decimal + explicit rounding.",
                )
            )
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Static auditor for money math and payment integrity hazards.")
    parser.add_argument("target", type=Path, help="File or source directory to audit.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.target.exists():
        print(f"ERROR: Target not found: {args.target}", file=sys.stderr)
        return 2

    if args.target.is_file():
        files = [args.target]
    else:
        files = []
        for dirpath, dirnames, filenames in os.walk(args.target, topdown=True, followlinks=False):
            dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
            cur = Path(dirpath)
            files.extend(cur / name for name in sorted(filenames))
    base = args.target.parent if args.target.is_file() else args.target
    findings: list[MoneyFinding] = []

    for p in files:
        if not p.is_file() or p.is_symlink() or p.suffix.lower() not in CODE_EXTS:
            continue
        if p.resolve() == SELF_PATH or p.stat().st_size > MAX_BYTES:
            continue
        findings.extend(scan_file(p, base))

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Billing Safety Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
