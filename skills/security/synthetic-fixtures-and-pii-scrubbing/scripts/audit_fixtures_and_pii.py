#!/usr/bin/env python3
"""audit_fixtures_and_pii.py: Zero-dependency auditor for synthetic fixtures and PII scrubbing safety.

Scans code, SQL, JSON, and CSV files to detect:
- P0: Unsalted plain MD5/SHA1/SHA256 hashing of PII fields inside anonymize/scrub/redact helpers
- P0: Live-looking SSNs, credential prefixes, or non-RFC2606 emails inside fixture/seed/dump files
- P1: Test factories/seed builders generating non-RFC2606 real consumer email domains (gmail/yahoo/hotmail/outlook)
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

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", ".venv", "venv", "__pycache__"}
PY_EXTS = {".py"}
CODE_AND_DATA_EXTS = {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".json", ".sql", ".csv", ".yaml", ".yml"}
FIXTURE_PATH_RE = re.compile(r"(?:fixture|seed|dump|sample|staging|anonymiz|scrub|redact|mock_data|testdata)", re.I)
MAX_BYTES = 1_500_000
SELF_PATH = Path(__file__).resolve()

PII_VAR_RE = re.compile(r"(?:email|mail|phone|mobile|ssn|tax_id|national_id|ip_addr|address|user_id|customer)", re.I)
SCRUB_FN_RE = re.compile(r"(?:scrub|anonymiz|pseudonym|redact|mask|obfuscate|hash_pii)", re.I)

REAL_CONSUMER_DOMAIN_RE = re.compile(
    r"@[A-Za-z0-9.-]*\b(?:gmail|yahoo|hotmail|outlook|icloud|protonmail)\.[a-z]{2,}\b", re.I
)
ANY_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")
SAFE_EMAIL_DOMAINS = (".example", "example.com", "example.org", "example.net", ".test", ".invalid", "localhost")

SSN_CANDIDATE_RE = re.compile(r"\b(?!000|666|9\d\d)(\d{3})-(?!00)(\d{2})-(?!0000)(\d{4})\b")
LIVE_SECRET_RE = re.compile(r"\b(?:sk_live_[0-9A-Za-z]{16,}|AKIA[0-9A-Z]{16}|ghp_[0-9A-Za-z]{20,}|xoxb-[0-9A-Za-z-]{10,})")


@dataclass
class FixturePiiFinding:
    severity: str
    rule: str
    location: str
    message: str


def _is_safe_email_domain(domain: str) -> bool:
    d = domain.lower().strip()
    return d in SAFE_EMAIL_DOMAINS or any(d.endswith(sfx) for sfx in (".example", ".test", ".invalid")) or d.endswith("noreply.github.com")


def scan_python(path: Path, rel: str) -> list[FixturePiiFinding]:
    findings: list[FixturePiiFinding] = []
    source = path.read_text(encoding="utf-8", errors="replace")
    try:
        tree = ast.parse(source, filename=rel)
    except SyntaxError:
        return findings

    in_scrub_context = bool(SCRUB_FN_RE.search(rel) or FIXTURE_PATH_RE.search(rel))

    class Visitor(ast.NodeVisitor):
        def __init__(self) -> None:
            self.fn_name = ""

        def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
            prev = self.fn_name
            self.fn_name = node.name
            self.generic_visit(node)
            self.fn_name = prev

        def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
            prev = self.fn_name
            self.fn_name = node.name
            self.generic_visit(node)
            self.fn_name = prev

        def visit_Call(self, node: ast.Call) -> None:
            loc = f"{rel}:{node.lineno}"
            # Detect hashlib.md5/sha1/sha256(pii_var) in scrub/anonymize functions (without hmac)
            if (
                isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id == "hashlib"
                and node.func.attr in {"md5", "sha1", "sha256", "sha512"}
            ):
                if in_scrub_context or SCRUB_FN_RE.search(self.fn_name):
                    arg_src = ast.unparse(node.args[0]) if node.args and hasattr(ast, "unparse") else ""
                    if PII_VAR_RE.search(arg_src) or SCRUB_FN_RE.search(self.fn_name):
                        findings.append(
                            FixturePiiFinding(
                                "P0",
                                "unsalted-pii-hash",
                                loc,
                                "Plain hashlib hash on PII is vulnerable to rainbow-table reversal; use keyed hmac.new(pepper, ...).",
                            )
                        )
            self.generic_visit(node)

        def visit_Constant(self, node: ast.Constant) -> None:
            if isinstance(node.value, str) and (in_scrub_context or "factory" in self.fn_name.lower() or "seed" in self.fn_name.lower() or "fake" in self.fn_name.lower()):
                if REAL_CONSUMER_DOMAIN_RE.search(node.value):
                    findings.append(
                        FixturePiiFinding(
                            "P1",
                            "non-rfc2606-fixture-domain",
                            f"{rel}:{node.lineno}",
                            "Fixture/seed builder uses real consumer email domain; use RFC 2606 @example.com/.test/.invalid.",
                        )
                    )

    Visitor().visit(tree)
    return findings


def scan_text_surfaces(path: Path, rel: str) -> list[FixturePiiFinding]:
    findings: list[FixturePiiFinding] = []
    ext = path.suffix.lower()
    is_fixture_path = bool(FIXTURE_PATH_RE.search(rel))
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()

    for idx, line in enumerate(lines, 1):
        loc = f"{rel}:{idx}"
        if LIVE_SECRET_RE.search(line):
            findings.append(
                FixturePiiFinding(
                    "P0",
                    "live-credential-in-fixture",
                    loc,
                    "Live-looking API credential prefix found; scrub and rotate secrets immediately.",
                )
            )
        if ext in {".json", ".sql", ".csv", ".yaml", ".yml"} or is_fixture_path:
            if SSN_CANDIDATE_RE.search(line):
                findings.append(
                    FixturePiiFinding(
                        "P0",
                        "pii-in-fixture-or-seed",
                        loc,
                        "Valid-range SSN pattern detected in fixture/seed data; replace with redacted or 900-xx-xxxx synthetic values.",
                    )
                )
            # Only flag emails inside explicit fixture/seed/dump/staging data files
            if is_fixture_path and ext in {".json", ".sql", ".csv", ".yaml", ".yml"}:
                for m in ANY_EMAIL_RE.finditer(line):
                    if not _is_safe_email_domain(m.group(1)):
                        findings.append(
                            FixturePiiFinding(
                                "P0",
                                "pii-in-fixture-or-seed",
                                loc,
                                f"Real-looking email domain `{m.group(1)}` inside fixture/seed file; replace with RFC 2606 @example.com.",
                            )
                        )
                        break
            elif ext in {".js", ".jsx", ".ts", ".tsx"} and is_fixture_path and REAL_CONSUMER_DOMAIN_RE.search(line):
                findings.append(
                    FixturePiiFinding(
                        "P1",
                        "non-rfc2606-fixture-domain",
                        loc,
                        "Fixture/seed code uses real consumer email domain; use RFC 2606 @example.com/.test/.invalid.",
                    )
                )
    return findings


def scan_target(target: Path) -> list[FixturePiiFinding]:
    files = [target] if target.is_file() else _walk_files(target, SKIP_DIRS)
    findings: list[FixturePiiFinding] = []
    for p in files:
        if p.is_dir() or p.is_symlink() or any(part in SKIP_DIRS for part in p.parts):
            continue
        if p.resolve() == SELF_PATH or p.stat().st_size > MAX_BYTES:
            continue
        if not target.is_file() and "evals" in p.parts:
            continue
        ext = p.suffix.lower()
        if ext not in CODE_AND_DATA_EXTS:
            continue
        rel = p.as_posix() if target.is_file() else p.relative_to(target).as_posix()
        # Skip test files on broad directory scans unless explicitly targeting a test/fixture path
        if not target.is_file() and ("tests" in p.parts or "__tests__" in p.parts) and not FIXTURE_PATH_RE.search(rel):
            continue
        if ext in PY_EXTS:
            findings.extend(scan_python(p, rel))
        findings.extend(scan_text_surfaces(p, rel))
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

def main() -> int:
    ap = argparse.ArgumentParser(description="Audit fixtures, seeds, and anonymizers for PII leaks and unsalted hashes.")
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
        print(f"Fixtures & PII Audit: {len(findings)} finding(s)")
    return 1 if blocking else 0


if __name__ == "__main__":
    sys.exit(main())
