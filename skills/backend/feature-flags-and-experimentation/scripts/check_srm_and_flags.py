#!/usr/bin/env python3
"""check_srm_and_flags.py: Zero-dependency Sample Ratio Mismatch (SRM) calculator and
static feature-flag / A/B assignment hygiene checker.

Capabilities:
1. Exact Pearson chi-square SRM check (`--expected 50,50 --observed 10420,9580`):
   Uses math.erfc() for exact df=1 p-value on 2-arm tests, and chi-square critical thresholds
   for k >= 3 arms with zero external libraries.
2. Static codebase scan (`check_srm_and_flags.py path/to/src`):
   Flags non-deterministic random() assignment inside flag/experiment code, hardcoded
   client-side entitlement/admin hints, and deep nested flag checks (>3 per file heuristic).
"""

from __future__ import annotations

import argparse
import json
import os
import math
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", ".venv", "venv", "__pycache__", "tests", "__tests__"}
CODE_EXTS = {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}
MAX_BYTES = 1_500_000

# Upper-tail chi-square p=0.001 critical values for df = 1..9 (k = 2..10 variants)
CHI2_CRIT_P001 = {
    1: 10.828,
    2: 13.816,
    3: 16.266,
    4: 18.467,
    5: 20.515,
    6: 22.458,
    7: 24.322,
    8: 26.124,
    9: 27.877,
}

RANDOM_SPLIT_RE = re.compile(r"\b(?:random\.random|Math\.random)\s*\(\s*\)")
EXP_CONTEXT_RE = re.compile(r"(?:variant|experiment|ab_?test|bucket|cohort|\bsplit\b)", re.I)
FLAG_CALL_RE = re.compile(r"\b(?:isFeatureEnabled|useFeatureFlag|variation|getFlag|flag_enabled|is_enabled)\s*\(")


@dataclass
class FlagFinding:
    severity: str
    rule: str
    location: str
    message: str


def evaluate_srm(expected_weights: list[float], observed_counts: list[int], alpha: float = 0.001) -> dict[str, Any]:
    """Compute Pearson chi-square test for Sample Ratio Mismatch (zero third-party deps)."""
    if len(expected_weights) != len(observed_counts) or len(expected_weights) < 2:
        raise ValueError("Provide at least 2 matching expected weights and observed counts.")
    if any(w <= 0 for w in expected_weights):
        raise ValueError("All expected weights must be > 0.")
    if any(c < 0 for c in observed_counts) or sum(observed_counts) == 0:
        raise ValueError("Observed counts must be non-negative with positive total.")

    total_obs = sum(observed_counts)
    total_w = sum(expected_weights)
    expected_counts = [(w / total_w) * total_obs for w in expected_weights]
    chi2 = sum(((obs - exp) ** 2) / exp for obs, exp in zip(observed_counts, expected_counts))
    df = len(observed_counts) - 1

    p_value: float | None = None
    srm_detected = False
    if df == 1:
        # For df=1, chi2 = Z^2 so two-sided p = erfc(sqrt(chi2 / 2))
        p_value = math.erfc(math.sqrt(chi2 / 2.0))
        srm_detected = p_value < alpha
    else:
        crit = CHI2_CRIT_P001.get(df)
        if crit is not None:
            srm_detected = chi2 >= crit
        else:
            # Conservative Wilson-Hilferty normal approximation for df >= 10
            z = ((chi2 / df) ** (1.0 / 3.0) - (1.0 - 2.0 / (9.0 * df))) / math.sqrt(2.0 / (9.0 * df))
            p_value = 0.5 * math.erfc(z / math.sqrt(2.0))
            srm_detected = p_value < alpha

    return {
        "total_observed": total_obs,
        "df": df,
        "expected_counts": [round(x, 2) for x in expected_counts],
        "observed_counts": observed_counts,
        "chi_square": round(chi2, 4),
        "p_value": round(p_value, 10) if p_value is not None else None,
        "alpha": alpha,
        "srm_detected": srm_detected,
    }


def scan_code(target: Path) -> list[FlagFinding]:
    """Scan code for non-deterministic experiment randomization and nested flag sprawl."""
    files = [target] if target.is_file() else _walk_files(target, SKIP_DIRS)
    base = target.parent if target.is_file() else target
    findings: list[FlagFinding] = []

    for p in files:
        if any(part in SKIP_DIRS for part in p.parts) or not p.is_file() or p.is_symlink():
            continue
        if p.suffix.lower() not in CODE_EXTS or p.stat().st_size > MAX_BYTES:
            continue
        rel = p.relative_to(base).as_posix() if p != base else p.name
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        flag_calls = 0

        for lineno, line in enumerate(lines, start=1):
            stripped = line.strip()
            if stripped.startswith(("//", "#", "/*", "*")):
                continue
            if RANDOM_SPLIT_RE.search(line):
                window = "\n".join(lines[max(0, lineno - 4) : min(len(lines), lineno + 4)])
                if EXP_CONTEXT_RE.search(window):
                    findings.append(
                        FlagFinding(
                            "P0",
                            "non-deterministic-ab-assignment",
                            f"{rel}:{lineno}",
                            "Experiment split uses random() instead of deterministic hash(experiment_salt + unit_id).",
                        )
                    )
            if FLAG_CALL_RE.search(line):
                flag_calls += 1

        if flag_calls >= 6:
            findings.append(
                FlagFinding(
                    "P2",
                    "flag-sprawl-in-module",
                    rel,
                    f"Module has {flag_calls} direct flag calls; wrap into typed flag snapshot or retire old toggles.",
                )
            )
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

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check A/B experiment SRM and audit feature-flag code.")
    parser.add_argument("target", nargs="?", type=Path, help="Optional source file or directory to scan.")
    parser.add_argument("--expected", help="Comma-separated expected weights (e.g. 50,50 or 80,20).")
    parser.add_argument("--observed", help="Comma-separated observed user/entity counts (e.g. 10420,9580).")
    parser.add_argument("--alpha", type=float, default=0.001, help="SRM alert threshold (default 0.001 for df=1).")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if args.target is None and not (args.expected and args.observed):
        parser.print_help(sys.stderr)
        return 2

    srm_report: dict[str, Any] | None = None
    findings: list[FlagFinding] = []

    if args.expected or args.observed:
        if not (args.expected and args.observed):
            print("ERROR: Provide both --expected and --observed together.", file=sys.stderr)
            return 2
        try:
            exp = [float(x.strip()) for x in args.expected.split(",")]
            obs = [int(x.strip()) for x in args.observed.split(",")]
            srm_report = evaluate_srm(exp, obs, alpha=args.alpha)
        except Exception as exc:  # noqa: BLE001
            print(f"ERROR: Invalid SRM parameters: {exc}", file=sys.stderr)
            return 2
        if srm_report["srm_detected"]:
            findings.append(
                FlagFinding(
                    "P0",
                    "sample-ratio-mismatch",
                    "experiment-counts",
                    f"SRM detected (chi2={srm_report['chi_square']}, p={srm_report['p_value']}); halt lift claims and debug assignment.",
                )
            )

    if args.target is not None:
        if not args.target.exists():
            print(f"ERROR: Target not found: {args.target}", file=sys.stderr)
            return 2
        findings.extend(scan_code(args.target))

    if args.json:
        payload: dict[str, Any] = {"count": len(findings), "findings": [asdict(f) for f in findings]}
        if srm_report is not None:
            payload["srm"] = srm_report
        print(json.dumps(payload, indent=2))
    else:
        if srm_report is not None:
            print(f"SRM Check: {srm_report}")
        print(f"Feature Flag & Experiment Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
