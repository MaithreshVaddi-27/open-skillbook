#!/usr/bin/env python3
"""audit_crypto_usage.py: Zero-dependency static auditor for cryptographic and key hygiene hazards.

Inspects Python (AST) and JS/TS (comment-stripped regex) to catch:
- P0: Insecure ciphers/modes (ECB, unauthenticated DES/RC4/Blowfish)
- P0: Non-constant-time `==`/`===`/`!=` comparing secret digests/signatures/HMAC/reset tokens
- P0: Non-CSPRNG (`random.*` / `Math.random()`) inside functions handling tokens/secrets/nonces/OTPs
- P0: Hardcoded static literal IV/nonce passed into cipher creation (`iv=b'...'`, `nonce=b'...'`)
- P0: Weak password hashing (`hashlib.md5`/`sha1`/`sha256` inside password hash/verify functions)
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

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", ".venv", "venv", "__pycache__", "tests", "__tests__"}
PY_EXTS = {".py"}
JS_EXTS = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}
MAX_BYTES = 1_500_000
SELF_PATH = Path(__file__).resolve()

SECRET_COMPARE_NAME_RE = re.compile(
    r"(?:hmac|signature|digest|webhook_?sig|expected_?sig|actual_?sig|reset_?token|csrf_?token|verify_?token|secret_?token|(?:^|_)sig(?:$|_)|(?:^|_)mac(?:$|_))",
    re.I,
)
SECURITY_FN_OR_VAR_RE = re.compile(r"(?:token|secret|nonce|salt|otp|csrf|session|api_key|apikey|reset_code|iv)", re.I)
PASSWORD_FN_RE = re.compile(r"(?:password|passwd|pwd|credential)", re.I)
_JS_SECRET_TOK = r"[A-Za-z0-9_]*(?:hmac|signature|webhookSig|expectedSig|digest|resetToken)"
JS_SECRET_CMP_RE = re.compile(rf"\b({_JS_SECRET_TOK})\s*(?:===?|!==?)\s*([A-Za-z0-9_.]+)", re.I)
JS_SECRET_CMP_REV_RE = re.compile(rf"\b([A-Za-z0-9_.]+)\s*(?:===?|!==?)\s*({_JS_SECRET_TOK})\b", re.I)


@dataclass
class CryptoFinding:
    severity: str
    rule: str
    location: str
    message: str


def _extract_names(node: ast.AST) -> list[str]:
    names: list[str] = []
    for sub in ast.walk(node):
        if isinstance(sub, ast.Name):
            names.append(sub.id)
        elif isinstance(sub, ast.Attribute):
            names.append(sub.attr)
    return names


def scan_python(path: Path, rel: str) -> list[CryptoFinding]:
    findings: list[CryptoFinding] = []
    source = path.read_text(encoding="utf-8", errors="replace")
    try:
        tree = ast.parse(source, filename=rel)
    except SyntaxError:
        return findings

    const_bindings: dict[str, bool] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and isinstance(node.value, (ast.Constant, ast.BinOp)):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name):
                    const_bindings[tgt.id] = True
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and isinstance(node.value, (ast.Constant, ast.BinOp)):
            const_bindings[node.target.id] = True

    class Visitor(ast.NodeVisitor):
        def __init__(self) -> None:
            self.fn_name = ""
            self.assigned_target = ""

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

        def visit_Assign(self, node: ast.Assign) -> None:
            prev = self.assigned_target
            names: list[str] = []
            for t in node.targets:
                names.extend(_extract_names(t))
            self.assigned_target = " ".join(names)
            self.generic_visit(node)
            self.assigned_target = prev

        def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
            prev = self.assigned_target
            self.assigned_target = " ".join(_extract_names(node.target))
            self.generic_visit(node)
            self.assigned_target = prev

        def visit_Attribute(self, node: ast.Attribute) -> None:
            if node.attr in {"MODE_ECB", "ECB"}:
                findings.append(
                    CryptoFinding(
                        "P0",
                        "insecure-cipher-mode",
                        f"{rel}:{node.lineno}",
                        "ECB cipher mode leaks plaintext patterns; use authenticated AES-GCM or ChaCha20-Poly1305.",
                    )
                )
            self.generic_visit(node)

        def visit_Compare(self, node: ast.Compare) -> None:
            if any(isinstance(op, (ast.Eq, ast.NotEq)) for op in node.ops):
                all_nodes = [node.left, *node.comparators]
                # Skip literal None/""/0 length sentinel checks cleanly
                non_trivial = [
                    n for n in all_nodes if not (isinstance(n, ast.Constant) and n.value in {None, "", 0, False, True})
                ]
                if len(non_trivial) >= 2:
                    all_names = [nm for n in all_nodes for nm in _extract_names(n)]
                    if any(SECRET_COMPARE_NAME_RE.search(nm) for nm in all_names):
                        # Ignore `.startswith` / `len(...)` style shape checks
                        if not any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "len" for n in all_nodes):
                            findings.append(
                                CryptoFinding(
                                    "P0",
                                    "non-constant-time-secret-compare",
                                    f"{rel}:{node.lineno}",
                                    "Secret signature/HMAC/token compared with `==`/`!=`; use `hmac.compare_digest()`.",
                                )
                            )
            self.generic_visit(node)

        def visit_Call(self, node: ast.Call) -> None:
            loc = f"{rel}:{node.lineno}"
            # 1. Weak ciphers DES / ARC4 / Blowfish / RC2
            if isinstance(node.func, ast.Attribute) and node.func.attr == "new":
                if isinstance(node.func.value, ast.Name) and node.func.value.id in {"DES", "DES3", "ARC4", "ARC2", "Blowfish"}:
                    findings.append(
                        CryptoFinding(
                            "P0",
                            "insecure-cipher-algorithm",
                            loc,
                            f"{node.func.value.id} is broken/deprecated; use AES-256-GCM or ChaCha20-Poly1305.",
                        )
                    )
            if isinstance(node.func, ast.Name) and node.func.id in {"ECB", "DES", "RC4", "ARC4"}:
                findings.append(
                    CryptoFinding(
                        "P0",
                        "insecure-cipher-mode",
                        loc,
                        f"Weak cipher primitive `{node.func.id}`; use AEAD (AES-256-GCM / ChaCha20-Poly1305).",
                    )
                )

            # 2. Static hardcoded IV/nonce literal (keyword, constant var, or 3rd positional arg to AES/DES.new)
            for kw in node.keywords:
                is_static = isinstance(kw.value, (ast.Constant, ast.BinOp)) or (
                    isinstance(kw.value, ast.Name) and const_bindings.get(kw.value.id, False)
                )
                if kw.arg in {"iv", "nonce"} and is_static:
                    findings.append(
                        CryptoFinding(
                            "P0",
                            "static-crypto-nonce",
                            loc,
                            f"Static/literal `{kw.arg}=` passed to cipher; generate a fresh CSPRNG {kw.arg} per encryption.",
                        )
                    )
            if (
                isinstance(node.func, ast.Attribute)
                and node.func.attr == "new"
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id in {"AES", "ChaCha20", "ChaCha20_Poly1305"}
                and len(node.args) >= 3
            ):
                pos_iv = node.args[2]
                if isinstance(pos_iv, ast.Constant) or (isinstance(pos_iv, ast.Name) and const_bindings.get(pos_iv.id, False)):
                    findings.append(
                        CryptoFinding(
                            "P0",
                            "static-crypto-nonce",
                            loc,
                            "Static/literal positional IV/nonce passed to cipher.new(); generate a fresh CSPRNG nonce per encryption.",
                        )
                    )

            # 3. Non-CSPRNG `random.*` used for tokens/secrets/OTPs/nonces
            if (
                isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id == "random"
                and node.func.attr in {"random", "randint", "randrange", "choice", "choices", "getrandbits", "randbytes"}
            ):
                if SECURITY_FN_OR_VAR_RE.search(self.fn_name) or SECURITY_FN_OR_VAR_RE.search(self.assigned_target):
                    findings.append(
                        CryptoFinding(
                            "P0",
                            "non-csprng-security-token",
                            loc,
                            "Stdlib `random` is predictable; use `secrets` / `os.urandom` for security tokens, keys, OTPs, or nonces.",
                        )
                    )

            # 4. Raw hashlib inside password-hashing functions
            if (
                isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id == "hashlib"
                and node.func.attr in {"md5", "sha1", "sha224", "sha256", "sha384", "sha512"}
                and PASSWORD_FN_RE.search(self.fn_name)
            ):
                findings.append(
                    CryptoFinding(
                        "P0",
                        "weak-password-hash",
                        loc,
                        f"Fast hash `hashlib.{node.func.attr}` inside `{self.fn_name}` is brute-forceable; use Argon2id or scrypt.",
                    )
                )

            self.generic_visit(node)

    Visitor().visit(tree)
    return findings


def _strip_js_comments(source: str) -> str:
    source = re.sub(r"/\*[\s\S]*?\*/", lambda m: "\n" * m.group(0).count("\n"), source)
    return re.sub(r"(?m)(^|[^:\\])//.*$", r"\1", source)


def scan_js(path: Path, rel: str) -> list[CryptoFinding]:
    findings: list[CryptoFinding] = []
    lines = _strip_js_comments(path.read_text(encoding="utf-8", errors="replace")).splitlines()
    for idx, line in enumerate(lines, 1):
        loc = f"{rel}:{idx}"
        if re.search(r"createCipheriv\s*\(\s*['\"`][^'\"`]*(?:ecb|des|rc4)", line, re.I):
            findings.append(
                CryptoFinding(
                    "P0",
                    "insecure-cipher-mode",
                    loc,
                    "Insecure cipher mode/algorithm in createCipheriv(); use 'aes-256-gcm' or 'chacha20-poly1305'.",
                )
            )
        if re.search(r"Math\.random\s*\(", line) and SECURITY_FN_OR_VAR_RE.search(line):
            findings.append(
                CryptoFinding(
                    "P0",
                    "non-csprng-security-token",
                    loc,
                    "Math.random() is not cryptographically secure; use crypto.randomBytes() or crypto.getRandomValues().",
                )
            )
        m_cmp = JS_SECRET_CMP_RE.search(line)
        m_rev = JS_SECRET_CMP_REV_RE.search(line)
        other_side = m_cmp.group(2) if m_cmp else (m_rev.group(1) if m_rev else None)
        if other_side is not None and other_side not in {"null", "undefined", "true", "false", "''", '""'}:
            findings.append(
                CryptoFinding(
                    "P0",
                    "non-constant-time-secret-compare",
                    loc,
                    "Secret signature/HMAC compared with `===`/`==`; verify lengths and use crypto.timingSafeEqual().",
                )
            )
    return findings


def scan_target(target: Path) -> list[CryptoFinding]:
    if target.is_file():
        files = [target]
    else:
        files = []
        for dirpath, dirnames, filenames in os.walk(target, topdown=True, followlinks=False):
            dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
            cur = Path(dirpath)
            files.extend(cur / name for name in sorted(filenames))
    findings: list[CryptoFinding] = []
    for p in files:
        if p.is_dir() or p.is_symlink():
            continue
        if p.resolve() == SELF_PATH or p.stat().st_size > MAX_BYTES:
            continue
        rel = p.as_posix() if target.is_file() else p.relative_to(target).as_posix()
        ext = p.suffix.lower()
        if ext in PY_EXTS:
            findings.extend(scan_python(p, rel))
        elif ext in JS_EXTS:
            findings.extend(scan_js(p, rel))
    return findings


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit cryptographic modes, KDFs, CSPRNG, nonces, and comparison timing.")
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
        print(f"Applied Crypto Audit: {len(findings)} finding(s)")
    return 1 if blocking else 0


if __name__ == "__main__":
    sys.exit(main())
