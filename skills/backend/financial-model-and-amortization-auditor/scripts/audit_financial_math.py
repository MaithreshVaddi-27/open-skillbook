#!/usr/bin/env python3
"""audit_financial_math.py: Pure-stdlib Decimal allocation, amortization, day-count & XIRR verifier.

Subcommands:
  allocate <amount> <parts> [--json]
  amortize <spec.json> [--json]
  day-count <start_iso> <end_iso> <convention> [--json]
  xirr <cashflows.json> [--json]

Zero third-party deps, zero binary float in money reconciliation, zero network.
Exit codes: 0 clean, 1 P0/P1 findings, 2 usage/IO error.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from datetime import date
from decimal import Decimal, ROUND_DOWN, ROUND_HALF_EVEN
from pathlib import Path
from typing import Any

CENT = Decimal("0.01")


@dataclass
class Finding:
    severity: str
    rule: str
    location: str
    message: str


def allocate_hamilton(amount: Decimal, parts: int) -> list[Decimal]:
    if parts <= 0:
        raise ValueError("parts must be > 0")
    exact = amount / Decimal(parts)
    floored = exact.quantize(CENT, rounding=ROUND_DOWN)
    items = [floored] * parts
    residual_cents = int(((amount - sum(items)) / CENT).to_integral_value(rounding=ROUND_HALF_EVEN))
    for idx in range(residual_cents):
        items[idx] += CENT
    if sum(items) != amount:
        raise ValueError("Allocation reconciliation failed unexpectedly")
    return items


def day_count_fraction(d1: date, d2: date, conv: str) -> Decimal:
    if d2 < d1:
        raise ValueError("end date must be >= start date")
    c = conv.upper()
    if c == "ACT/360":
        return Decimal((d2 - d1).days) / Decimal(360)
    if c == "ACT/365F":
        return Decimal((d2 - d1).days) / Decimal(365)
    if c == "30E/360":
        day1 = min(d1.day, 30)
        day2 = min(d2.day, 30)
        num = 360 * (d2.year - d1.year) + 30 * (d2.month - d1.month) + (day2 - day1)
        return Decimal(num) / Decimal(360)
    raise ValueError(f"Unsupported day-count convention: {conv} (use ACT/360, ACT/365F, or 30E/360)")


def check_amortization(data: dict[str, Any]) -> tuple[list[Finding], dict[str, Any]]:
    principal = Decimal(str(data["principal"])).quantize(CENT)
    apr = Decimal(str(data["apr"]))
    n = int(data["periods"])
    if principal <= 0 or n <= 0 or apr < 0:
        raise ValueError("principal > 0, periods > 0, apr >= 0 required")
    r = apr / Decimal(12)
    if r == 0:
        pmt = (principal / Decimal(n)).quantize(CENT, rounding=ROUND_HALF_EVEN)
    else:
        f_r = float(r)
        f_pmt = float(principal) * f_r / (1.0 - (1.0 + f_r) ** (-n))
        pmt = Decimal(f"{f_pmt:.2f}")

    bal = principal
    prin_sum = Decimal("0.00")
    int_sum = Decimal("0.00")
    for p_idx in range(1, n + 1):
        interest = (bal * r).quantize(CENT, rounding=ROUND_HALF_EVEN)
        if p_idx == n:
            prin_part = bal
        else:
            prin_part = min(bal, pmt - interest)
        bal -= prin_part
        prin_sum += prin_part
        int_sum += interest

    findings: list[Finding] = []
    if bal != Decimal("0.00") or prin_sum != principal:
        findings.append(Finding("P0", "amortization-residual", "schedule", f"Ending balance {bal} or principal sum {prin_sum} != {principal}."))

    # Optional supplied schedule reconciliation check
    supplied = data.get("schedule_principal_sum")
    if supplied is not None:
        sup_dec = Decimal(str(supplied)).quantize(CENT)
        if sup_dec != principal:
            findings.append(Finding("P0", "supplied-schedule-mismatch", "schedule", f"Supplied principal sum {sup_dec} != initial principal {principal} (residual {principal - sup_dec})."))

    apy = (Decimal(1) + r) ** 12 - Decimal(1)
    return findings, {
        "principal": str(principal),
        "payment": str(pmt),
        "ending_balance": str(bal),
        "interest_sum": str(int_sum),
        "effective_apy": f"{apy:.6f}",
    }


def check_xirr(data: dict[str, Any]) -> tuple[list[Finding], dict[str, Any]]:
    cfs = data.get("cashflows")
    if not isinstance(cfs, list) or len(cfs) < 2:
        raise ValueError("xirr JSON requires 'cashflows' list with >=2 {date, amount} objects")
    rows = sorted(((date.fromisoformat(str(c["date"])), float(c["amount"])) for c in cfs), key=lambda t: t[0])
    signs = [1 if amt > 0 else -1 for _, amt in rows if amt != 0]
    sign_changes = sum(1 for i in range(len(signs) - 1) if signs[i] != signs[i + 1])

    findings: list[Finding] = []
    if sign_changes == 0:
        findings.append(Finding("P0", "no-irr-sign-change", "xirr", "Cashflows have zero sign changes; XIRR is undefined."))
        return findings, {"sign_changes": 0, "xirr": None}
    if sign_changes > 1:
        findings.append(Finding("P1", "multiple-irr-warning", "xirr", f"Cashflows have {sign_changes} sign changes (Descartes' rule); multiple real IRRs may exist — report NPV/MIRR."))

    d0 = rows[0][0]

    def npv(rate: float) -> float:
        return sum(amt / ((1.0 + rate) ** ((d - d0).days / 365.0)) for d, amt in rows)

    # Bracket search + bisection
    lo, hi = -0.99, 10.0
    f_lo, f_hi = npv(lo), npv(hi)
    root: float | None = None
    if f_lo * f_hi <= 0:
        for _ in range(100):
            mid = (lo + hi) / 2.0
            f_mid = npv(mid)
            if abs(f_mid) < 1e-9 or (hi - lo) < 1e-9:
                root = mid
                break
            if f_lo * f_mid <= 0:
                hi, f_hi = mid, f_mid
            else:
                lo, f_lo = mid, f_mid
    return findings, {"sign_changes": sign_changes, "xirr": round(root, 6) if root is not None else None}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Financial math, day-count & XIRR auditor.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_al = sub.add_parser("allocate")
    p_al.add_argument("amount")
    p_al.add_argument("parts", type=int)
    p_al.add_argument("--json", action="store_true")

    p_am = sub.add_parser("amortize")
    p_am.add_argument("input", type=Path)
    p_am.add_argument("--json", action="store_true")

    p_dc = sub.add_parser("day-count")
    p_dc.add_argument("start_iso")
    p_dc.add_argument("end_iso")
    p_dc.add_argument("convention")
    p_dc.add_argument("--json", action="store_true")

    p_xi = sub.add_parser("xirr")
    p_xi.add_argument("input", type=Path)
    p_xi.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    findings: list[Finding] = []
    summary: dict[str, Any] = {}
    try:
        if args.command == "allocate":
            amt = Decimal(args.amount).quantize(CENT)
            items = allocate_hamilton(amt, args.parts)
            summary = {"amount": str(amt), "parts": [str(x) for x in items], "residual": str(amt - sum(items))}
        elif args.command == "day-count":
            frac = day_count_fraction(date.fromisoformat(args.start_iso), date.fromisoformat(args.end_iso), args.convention)
            summary = {"convention": args.convention.upper(), "year_fraction": f"{frac:.8f}"}
        elif args.command == "amortize":
            if not args.input.is_file():
                raise ValueError(f"File not found: {args.input}")
            findings, summary = check_amortization(json.loads(args.input.read_text(encoding="utf-8")))
        else:
            if not args.input.is_file():
                raise ValueError(f"File not found: {args.input}")
            findings, summary = check_xirr(json.loads(args.input.read_text(encoding="utf-8")))
    except (ValueError, KeyError, json.JSONDecodeError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings], "summary": summary}, indent=2))
    else:
        print(f"Financial Audit ({args.command}): {len(findings)} finding(s) | {summary}")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")
    return 1 if any(f.severity in ("P0", "P1") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
