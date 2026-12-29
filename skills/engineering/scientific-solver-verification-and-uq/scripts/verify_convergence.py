#!/usr/bin/env python3
"""verify_convergence.py: Pure-stdlib convergence order, GCI, stability & dimensional checker.

Subcommands:
  convergence <grids.json> [--json]
  stability <params.json> [--json]
  dimensions <equation.json> [--json]

Zero third-party imports, zero network, zero dynamic code execution.
Exit codes: 0 clean, 1 P0/P1 findings, 2 usage/IO error.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import asdict, dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any

SI_DIMS = ("M", "L", "T", "I", "Theta", "N", "J")


@dataclass
class Finding:
    severity: str
    rule: str
    location: str
    message: str


def check_convergence(data: dict[str, Any]) -> tuple[list[Finding], dict[str, Any]]:
    findings: list[Finding] = []
    expected = float(data.get("expected_order", 2.0))
    r = float(data.get("refinement_ratio", 2.0))
    if r <= 1.0:
        raise ValueError("refinement_ratio must be > 1.0")

    gci_fine: float | None = None
    if "errors" in data and isinstance(data["errors"], list) and len(data["errors"]) >= 2:
        e1, e2 = abs(float(data["errors"][0])), abs(float(data["errors"][1]))
        if e2 == 0 or e1 == 0:
            raise ValueError("errors must be non-zero for convergence order calculation")
        p = math.log(e1 / e2) / math.log(r)
    elif "solutions" in data and isinstance(data["solutions"], list) and len(data["solutions"]) >= 3:
        f1, f2, f3 = (float(data["solutions"][0]), float(data["solutions"][1]), float(data["solutions"][2]))
        d12 = abs(f1 - f2)
        d23 = abs(f2 - f3)
        if d23 == 0 or d12 == 0:
            raise ValueError("adjacent grid differences must be non-zero")
        p = math.log(d12 / d23) / math.log(r)
        if p > 0:
            gci_fine = 1.25 * d23 / (r**p - 1.0)
    else:
        raise ValueError("convergence JSON needs 'solutions' (3 values) or 'errors' (2 values)")

    if not math.isfinite(p) or p <= 0:
        findings.append(Finding("P0", "non-convergent-solver", "convergence", f"Observed order p={p:.3f} <= 0 (solver diverges or oscillates)."))
    elif p < expected - 0.35:
        findings.append(Finding("P1", "order-degradation", "convergence", f"Observed order p={p:.3f} falls below expected {expected:.2f} (-0.35 tolerance)."))

    summary = {"observed_order": round(p, 4), "expected_order": expected, "gci_fine": round(gci_fine, 8) if gci_fine is not None else None}
    return findings, summary


def check_stability(data: dict[str, Any]) -> tuple[list[Finding], dict[str, Any]]:
    findings: list[Finding] = []
    scheme = str(data.get("scheme", "explicit")).lower()
    dim = int(data.get("dimensions", 1))
    summary: dict[str, Any] = {"scheme": scheme, "dimensions": dim}

    dt = data.get("dt")
    dx = data.get("dx")
    if dt is not None and dx is not None:
        dt_f, dx_f = float(dt), float(dx)
        if dx_f <= 0 or dt_f <= 0:
            raise ValueError("dt and dx must be > 0")
        if data.get("velocity") is not None:
            cfl = abs(float(data["velocity"])) * dt_f / dx_f
            summary["cfl"] = round(cfl, 6)
            if scheme == "explicit" and cfl > 1.0:
                findings.append(Finding("P0", "cfl-violation", "advection", f"Explicit CFL={cfl:.4f} > 1.0; reduce dt <= {dx_f / max(abs(float(data['velocity'])), 1e-30):.6g}."))
        if data.get("diffusivity") is not None:
            alpha = float(data["diffusivity"])
            fo = alpha * dt_f / (dx_f * dx_f)
            limit = 1.0 / (2.0 * max(dim, 1))
            summary["fourier"] = round(fo, 6)
            if scheme == "explicit" and fo > limit:
                findings.append(Finding("P0", "fourier-stability-violation", "diffusion", f"Explicit Fourier number Fo={fo:.4f} > {limit:.4f} for {dim}D; reduce dt or switch to implicit."))

    eig = data.get("eigenvalues")
    if isinstance(eig, list) and eig:
        mags = [abs(float(x)) for x in eig if float(x) != 0]
        if len(mags) >= 2:
            stiff = max(mags) / min(mags)
            summary["stiffness_ratio"] = round(stiff, 3)
            if scheme == "explicit" and stiff > 100.0:
                findings.append(Finding("P1", "stiff-ode-explicit-scheme", "ode", f"Stiffness ratio {stiff:.1f} > 100 with explicit scheme; switch to implicit BDF/Radau."))

    if data.get("hamiltonian") and data.get("long_horizon") and not data.get("symplectic", False):
        findings.append(Finding("P1", "non-symplectic-hamiltonian", "integrator", "Non-symplectic integrator on long-horizon Hamiltonian system risks secular energy drift."))
    return findings, summary


def _vec(obj: dict[str, Any]) -> dict[str, Fraction]:
    return {d: Fraction(str(obj.get(d, 0))) for d in SI_DIMS}


def _fmt_vec(vec: dict[str, Fraction]) -> str:
    parts = [f"{k}^{v}" for k, v in vec.items() if v != 0]
    return "[" + ", ".join(parts) + "]" if parts else "[dimensionless]"


def check_dimensions(data: dict[str, Any]) -> tuple[list[Finding], dict[str, Any]]:
    lhs_raw = data.get("lhs")
    terms = data.get("rhs_terms")
    if not isinstance(lhs_raw, dict) or not isinstance(terms, list) or not terms:
        raise ValueError("dimensions JSON requires 'lhs' object and non-empty 'rhs_terms' list")
    lhs = _vec(lhs_raw)
    findings: list[Finding] = []
    for idx, term in enumerate(terms):
        if not isinstance(term, dict):
            raise ValueError(f"rhs_terms[{idx}] must be an object")
        name = str(term.get("name", f"term_{idx}"))
        tv = _vec(term)
        if tv != lhs:
            findings.append(Finding("P0", "dimensional-mismatch", name, f"LHS {_fmt_vec(lhs)} != RHS term '{name}' {_fmt_vec(tv)}."))
    return findings, {"lhs": _fmt_vec(lhs), "term_count": len(terms)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Scientific solver verification & dimensional checker.")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("convergence", "stability", "dimensions"):
        p = sub.add_parser(name)
        p.add_argument("input", type=Path)
        p.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    if not args.input.is_file() or args.input.is_symlink():
        print(f"Error: input file not found or symlink: {args.input}", file=sys.stderr)
        return 2
    try:
        data = json.loads(args.input.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Root JSON must be an object")
        if args.command == "convergence":
            findings, summary = check_convergence(data)
        elif args.command == "stability":
            findings, summary = check_stability(data)
        else:
            findings, summary = check_dimensions(data)
    except (ValueError, json.JSONDecodeError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings], "summary": summary}, indent=2))
    else:
        print(f"Solver Verification ({args.command}): {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")
    return 1 if any(f.severity in ("P0", "P1") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
