#!/usr/bin/env python3
"""check_protocol_trace.py: Pure-stdlib protocol state-confusion & auth-handler auditor.

Subcommands:
  trace <trace.json> [--json]
      Checks declarative multi-party protocol traces for RFC 9207 OAuth2 mix-up,
      missing PKCE, WebAuthn origin/RP-ID omission, replayable messages,
      cross-protocol aud/purpose confusion, and parsed-vs-signed field mismatches.
  audit-handlers <target> [--json]
      Read-only static scan of Python/JS/TS handlers for untrusted JWT jku/x5u/kid
      usage and SAML/XML DOM lookups prone to XML Signature Wrapping (XSW).

Zero network, zero dynamic code execution, pruned os.walk, skips symlinks and SELF_PATH.
Exit codes: 0 clean, 1 P0/P1 findings, 2 usage/IO error.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", ".venv", "venv", "__pycache__"}
SELF_PATH = Path(__file__).resolve()
CODE_EXTS = {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".java", ".go"}
MAX_BYTES = 1_500_000

JKU_X5U_RE = re.compile(r"""["'](?:jku|x5u)["']|\.(?:jku|x5u)\b""")
KID_PATH_RE = re.compile(r"""open\([^)]*kid|readFile(?:Sync)?\([^)]*kid|SELECT\b[^;\n]*\bkid\b""", re.I)
ALG_NONE_RE = re.compile(r"""verify_signature["']?\s*:\s*False|algorithms\s*=\s*\[\s*["']none["']""", re.I)
XSW_LOOKUP_RE = re.compile(r"""getElementsByTagName\s*\(\s*["'](?:[\w:]*NameID|Assertion|Subject|Attribute)["']""")


@dataclass
class Finding:
    severity: str
    rule: str
    location: str
    message: str


def _walk_files(root: Path) -> list[Path]:
    out: list[Path] = []
    for cur, dirs, names in os.walk(root, followlinks=False):
        cur_path = Path(cur)
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not (cur_path / d).is_symlink())
        for name in sorted(names):
            fp = cur_path / name
            if not fp.is_symlink() and fp.is_file():
                out.append(fp)
    return out


def analyze_trace(data: dict[str, Any]) -> list[Finding]:
    findings: list[Finding] = []
    proto = str(data.get("protocol", "custom")).lower()
    multi_as = bool(data.get("multi_as", False))
    messages = data.get("messages")
    if not isinstance(messages, list) or not messages:
        raise ValueError("trace JSON must contain a non-empty 'messages' list")

    for idx, msg in enumerate(messages):
        if not isinstance(msg, dict):
            raise ValueError(f"messages[{idx}] must be an object")
        step = msg.get("step", idx + 1)
        kind = str(msg.get("kind", "message"))
        loc = f"step:{step} ({kind})"
        fields = msg.get("fields") if isinstance(msg.get("fields"), dict) else {}
        state_changing = bool(msg.get("state_changing", False))

        if proto in {"oauth2", "oidc"} and "callback" in kind.lower():
            if multi_as and not fields.get("iss"):
                findings.append(
                    Finding("P0", "oauth-missing-issuer-check", loc, "Multi-AS OAuth2/OIDC callback omits RFC 9207 'iss' validation (AS mix-up risk).")
                )
            if not fields.get("pkce"):
                findings.append(
                    Finding("P0", "oauth-missing-pkce", loc, "OAuth2/OIDC callback omits PKCE ('code_challenge'/'code_verifier') binding.")
                )
            if not fields.get("state"):
                findings.append(
                    Finding("P0", "oauth-missing-state", loc, "OAuth2/OIDC callback omits CSRF 'state' binding.")
                )

        if proto == "webauthn" or "webauthn" in kind.lower():
            if not fields.get("origin"):
                findings.append(Finding("P0", "webauthn-missing-origin", loc, "WebAuthn check omits clientDataJSON 'origin' verification."))
            if not fields.get("rp_id_hash") and not fields.get("rp_id"):
                findings.append(Finding("P0", "webauthn-missing-rpid", loc, "WebAuthn check omits 'rp_id_hash' verification."))

        if state_changing:
            has_fresh = any(fields.get(k) for k in ("nonce", "challenge", "jti", "state"))
            if not has_fresh:
                findings.append(
                    Finding("P0", "protocol-replay-missing-nonce", loc, "State-changing message lacks nonce/challenge/jti freshness binding.")
                )
            if not msg.get("receiver") or not fields.get("aud"):
                if proto != "oauth2":
                    findings.append(
                        Finding("P1", "missing-audience-binding", loc, "State-changing message lacks explicit 'receiver' and 'aud' binding.")
                    )
            if not fields.get("purpose"):
                findings.append(
                    Finding("P1", "missing-purpose-tag", loc, "Message lacks explicit 'purpose' domain-separation tag (cross-protocol replay risk).")
                )

        parsed = msg.get("parsed_fields")
        signed = msg.get("signature_scope")
        if isinstance(parsed, list) and isinstance(signed, list):
            uncovered = sorted(set(str(x) for x in parsed) - set(str(x) for x in signed))
            if uncovered:
                findings.append(
                    Finding(
                        "P0",
                        "signature-scope-mismatch",
                        loc,
                        f"Parsed authorization field(s) outside verified signature_scope: {', '.join(uncovered)}",
                    )
                )
    return findings


def audit_handlers(target: Path) -> list[Finding]:
    findings: list[Finding] = []
    files = [target] if target.is_file() else _walk_files(target)
    base = target.parent if target.is_file() else target
    for fp in files:
        if fp.resolve() == SELF_PATH or fp.is_symlink() or fp.suffix.lower() not in CODE_EXTS:
            continue
        try:
            if fp.stat().st_size > MAX_BYTES:
                continue
            text = fp.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        rel = fp.relative_to(base).as_posix() if fp != base else fp.name
        for lineno, line in enumerate(text.splitlines(), start=1):
            stripped = line.lstrip()
            if stripped.startswith(("#", "//", "*")):
                continue
            if JKU_X5U_RE.search(line):
                findings.append(Finding("P0", "jwt-untrusted-key-url", f"{rel}:{lineno}", "References JWT 'jku'/'x5u' header; never fetch verification keys from attacker-controlled URLs."))
            if KID_PATH_RE.search(line):
                findings.append(Finding("P0", "jwt-kid-injection-risk", f"{rel}:{lineno}", "Interpolates JWT 'kid' into file path or SQL query; resolve via static allowlist map."))
            if ALG_NONE_RE.search(line):
                findings.append(Finding("P0", "jwt-signature-bypass", f"{rel}:{lineno}", "Disables JWT signature verification or accepts 'none' algorithm."))
            if XSW_LOOKUP_RE.search(line):
                findings.append(Finding("P0", "saml-xsw-dom-lookup", f"{rel}:{lineno}", "Unscoped getElementsByTagName lookup on SAML/XML identity element risks XML Signature Wrapping."))
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Protocol state-confusion & auth-handler auditor.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_tr = sub.add_parser("trace", help="Analyze declarative protocol trace JSON.")
    p_tr.add_argument("input", type=Path)
    p_tr.add_argument("--json", action="store_true")

    p_ah = sub.add_parser("audit-handlers", help="Read-only static scan for JWT/SAML state-confusion patterns.")
    p_ah.add_argument("target", type=Path)
    p_ah.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    try:
        if args.command == "trace":
            if not args.input.is_file() or args.input.is_symlink():
                print(f"Error: trace file not found or symlink: {args.input}", file=sys.stderr)
                return 2
            data = json.loads(args.input.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("Root JSON must be an object")
            findings = analyze_trace(data)
        else:
            if not args.target.exists():
                print(f"Error: target not found: {args.target}", file=sys.stderr)
                return 2
            findings = audit_handlers(args.target)
    except (ValueError, json.JSONDecodeError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Protocol Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")
    return 1 if any(f.severity in ("P0", "P1") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
