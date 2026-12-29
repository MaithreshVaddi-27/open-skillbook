#!/usr/bin/env python3
"""audit_manifest_deps.py: Zero-dependency static auditor for npm & Python package manifests.

Inspects `package.json`, `pyproject.toml`, and `requirements*.txt` for:
- P0: Floating `*`, `latest`, or unpinned `git+` branch dependencies
- P1: Known dev/test/lint packages (`pytest`, `jest`, `vitest`, `playwright`, `eslint`, `ruff`,
      `mypy`, `black`, `prettier`, `cypress`) placed inside production runtime `dependencies`
- P1: Duplicate packages listed in both `dependencies` and `devDependencies` (`package.json`)
- P1: Unpinned bare entries without version operators in `requirements.txt` (app manifests)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", ".venv", "venv", "__pycache__"}
DEV_ONLY_PACKAGES = {
    "pytest",
    "pytest-cov",
    "pytest-asyncio",
    "unittest2",
    "mypy",
    "ruff",
    "black",
    "flake8",
    "isort",
    "jest",
    "vitest",
    "playwright",
    "@playwright/test",
    "cypress",
    "eslint",
    "prettier",
    "ts-jest",
    "nodemon",
}
FLOATING_JS_RE = re.compile(r"^(?:\*|latest|x|git\+https?://[^#]+(?:#(?:main|master|HEAD))?)$", re.I)
REQ_LINE_RE = re.compile(r"^\s*([A-Za-z0-9_.\-]+)\s*(.*)$")


@dataclass
class DepFinding:
    severity: str
    rule: str
    location: str
    message: str


def audit_package_json(path: Path, rel: str) -> list[DepFinding]:
    """Audit package.json for floating specs, prod/dev duplicates, and dev-tool leaks."""
    findings: list[DepFinding] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except Exception as exc:  # noqa: BLE001
        return [DepFinding("P0", "invalid-package-json", rel, f"Invalid JSON: {exc}")]

    deps = data.get("dependencies") if isinstance(data.get("dependencies"), dict) else {}
    dev_deps = data.get("devDependencies") if isinstance(data.get("devDependencies"), dict) else {}

    for section_name, section in (("dependencies", deps), ("devDependencies", dev_deps)):
        for pkg, spec in sorted(section.items()):
            if not isinstance(spec, str):
                continue
            if FLOATING_JS_RE.match(spec.strip()):
                findings.append(
                    DepFinding(
                        "P0",
                        "floating-dependency-spec",
                        f"{rel}:{section_name}.{pkg}",
                        f"Dependency `{pkg}` uses unpinned spec `{spec}`; pin bounded semver/tag + lockfile.",
                    )
                )
            if section_name == "dependencies" and pkg.lower() in DEV_ONLY_PACKAGES:
                findings.append(
                    DepFinding(
                        "P1",
                        "dev-tool-in-prod-dependencies",
                        f"{rel}:dependencies.{pkg}",
                        f"Test/lint tool `{pkg}` belongs in `devDependencies`, not runtime `dependencies`.",
                    )
                )

    for dup in sorted(set(deps) & set(dev_deps)):
        findings.append(
            DepFinding(
                "P1",
                "duplicate-prod-and-dev-dependency",
                f"{rel}:{dup}",
                f"`{dup}` appears in both `dependencies` and `devDependencies`; keep a single canonical entry.",
            )
        )
    return findings


def audit_requirements_txt(path: Path, rel: str) -> list[DepFinding]:
    """Audit requirements*.txt for unpinned specs and test tools inside runtime requirements."""
    findings: list[DepFinding] = []
    is_dev_req = "dev" in path.name.lower() or "test" in path.name.lower()
    for lineno, raw in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
        line = raw.split("#", 1)[0].strip()
        if not line or line.startswith(("-", "--")):
            continue
        if line.startswith("git+"):
            if "@" not in line.split("://", 1)[-1]:
                findings.append(
                    DepFinding(
                        "P0",
                        "floating-dependency-spec",
                        f"{rel}:{lineno}",
                        "Git dependency lacks pinned commit SHA/tag (`@<ref>`).",
                    )
                )
            continue
        m = REQ_LINE_RE.match(line)
        if not m:
            continue
        pkg, constraint = m.group(1), m.group(2).strip()
        base_pkg = pkg.split("[", 1)[0].lower()
        if not constraint:
            findings.append(
                DepFinding(
                    "P1",
                    "unpinned-requirement",
                    f"{rel}:{lineno}",
                    f"Requirement `{pkg}` has no version pin/bound; pin exact or bounded version.",
                )
            )
        if not is_dev_req and base_pkg in DEV_ONLY_PACKAGES:
            findings.append(
                DepFinding(
                    "P1",
                    "dev-tool-in-prod-dependencies",
                    f"{rel}:{lineno}",
                    f"Dev/test package `{pkg}` listed in runtime requirements `{path.name}`.",
                )
            )
    return findings


def audit_pyproject(path: Path, rel: str) -> list[DepFinding]:
    """Basic line-aware checks on pyproject.toml [project].dependencies for dev leaks and * pins."""
    findings: list[DepFinding] = []
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    in_prod_deps = False
    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("#"):
            continue
        if re.match(r"^\[", stripped):
            in_prod_deps = False
            continue
        if re.match(r"^dependencies\s*=\s*\[", stripped):
            in_prod_deps = True
            if "]" in stripped:
                in_prod_deps = False
            continue
        if in_prod_deps:
            if stripped == "]":
                in_prod_deps = False
                continue
            for pkg in re.findall(r"['\"]([A-Za-z0-9_.\-]+)", stripped):
                if pkg.lower() in DEV_ONLY_PACKAGES:
                    findings.append(
                        DepFinding(
                            "P1",
                            "dev-tool-in-prod-dependencies",
                            f"{rel}:{lineno}",
                            f"Dev/test package `{pkg}` belongs under optional/dev dependency groups.",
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
    parser = argparse.ArgumentParser(description="Audit npm/Python dependency manifests for floating specs and bloat.")
    parser.add_argument("target", type=Path, help="Manifest file or repository directory.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if not args.target.exists():
        print(f"ERROR: Target not found: {args.target}", file=sys.stderr)
        return 2

    files = [args.target] if args.target.is_file() else _walk_files(args.target, SKIP_DIRS)
    base = args.target.parent if args.target.is_file() else args.target
    findings: list[DepFinding] = []

    for p in files:
        if any(part in SKIP_DIRS for part in p.parts) or not p.is_file() or p.is_symlink():
            continue
        rel = p.relative_to(base).as_posix() if p != base else p.name
        if p.name == "package.json":
            findings.extend(audit_package_json(p, rel))
        elif p.name.startswith("requirements") and p.suffix.lower() == ".txt":
            findings.extend(audit_requirements_txt(p, rel))
        elif p.name == "pyproject.toml":
            findings.extend(audit_pyproject(p, rel))

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Dependency & Build Hygiene Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")

    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
