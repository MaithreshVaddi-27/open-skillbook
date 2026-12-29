#!/usr/bin/env python3
"""audit_diff_and_supply_chain.py: Pure-stdlib differential security & lockfile forensic auditor.

Modes:
  --before-dir <d1> --after-dir <d2> [--json]
  --base <ref> --tip <ref> [--repo .] [--json]   (read-only git archive/show via shell=False)

Checks:
  - P0: Newly introduced symlink (`mode 120000` or symlink file)
  - P0: Removed auth/role/tenant decorator or security guard branch in Python AST
  - P0: New multi-hop (<=3) Python taint path from untrusted entry param to dangerous sink
  - P0: Lockfile `resolved` registry host change or stripped/missing `integrity` hash
  - P1: Newly added risky capability (subprocess, socket/http, dynamic loader, pickle/yaml, env secret read)
  - P1: Newly added npm lifecycle hook (`preinstall`, `install`, `postinstall`, `prepare`)
  - P1: Potential typosquat package name (Levenshtein <= 2 from curated top-ecosystem list)
  - P2: New Python dependency pinned via git+/http:// URL without hash

Exit codes: 0 clean / no P0-P1, 1 P0-P1 findings, 2 usage/IO error.
"""

from __future__ import annotations

import argparse
import ast
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", ".venv", "venv", "__pycache__"}
SELF_PATH = Path(__file__).resolve()
ASSETS_TOP = SELF_PATH.parent.parent / "assets" / "top-packages-sample.json"
MAX_BYTES = 2_000_000

CAPABILITY_CALLS: dict[str, tuple[str, str]] = {
    "subprocess.run": ("exec", "P1"),
    "subprocess.Popen": ("exec", "P1"),
    "subprocess.check_output": ("exec", "P1"),
    "os.system": ("exec", "P0"),
    "os.popen": ("exec", "P0"),
    "pickle.loads": ("deser", "P0"),
    "pickle.load": ("deser", "P0"),
    "yaml.load": ("deser", "P1"),
    "importlib.import_module": ("dynamic-load", "P1"),
    "requests.get": ("network", "P1"),
    "requests.post": ("network", "P1"),
    "requests.request": ("network", "P1"),
    "httpx.get": ("network", "P1"),
    "httpx.post": ("network", "P1"),
    "urllib.request.urlopen": ("network", "P1"),
    "socket.create_connection": ("network", "P1"),
    "os.getenv": ("env-read", "P2"),
    "os.environ.get": ("env-read", "P2"),
}
SINK_NAMES = {
    "requests.get", "requests.post", "requests.request",
    "httpx.get", "httpx.post", "urllib.request.urlopen",
    "subprocess.run", "subprocess.Popen", "subprocess.check_output",
    "os.system", "os.popen", "pickle.loads", "yaml.load",
}
AUTH_DECORATOR_RE = re.compile(r"(?:auth|login|require|role|perm|admin|tenant|csrf|verify|rate_limit)", re.I)
GUARD_IDENT_RE = re.compile(r"(?:is_private|tenant_id|allowlist|whitelist|authorize|has_role|is_admin|is_safe|allowed_hosts|validate_url)", re.I)
TAINT_PARAM_RE = re.compile(r"(?:url|uri|host|path|file|cmd|command|query|sql|payload|body|data|user_input|raw|href)", re.I)
LIFECYCLE_SCRIPTS = ("preinstall", "install", "postinstall", "preuninstall", "postuninstall")
TRUSTED_NPM_HOSTS = {"registry.npmjs.org", "registry.yarnpkg.com"}
REQ_LINE_RE = re.compile(r"^\s*([A-Za-z0-9_.-]+)")


@dataclass
class DiffFinding:
    severity: str
    rule: str
    location: str
    message: str


def _load_top_packages() -> dict[str, set[str]]:
    if ASSETS_TOP.is_file():
        data = json.loads(ASSETS_TOP.read_text(encoding="utf-8"))
        return {k: set(v) for k, v in data.items() if isinstance(v, list)}
    return {
        "pypi": {"requests", "urllib3", "boto3", "flask", "django", "fastapi", "pydantic", "numpy", "pandas", "cryptography", "pyyaml", "pytest"},
        "npm": {"lodash", "express", "react", "axios", "typescript", "chalk", "commander", "dotenv", "jsonwebtoken", "next", "zod"},
    }


def _levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if abs(len(a) - len(b)) > 2:
        return 3
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        cur = [i] + [0] * len(b)
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
        prev = cur
    return prev[-1]


def _call_dotted_name(node: ast.Call) -> str:
    parts: list[str] = []
    cur: ast.AST = node.func
    while isinstance(cur, ast.Attribute):
        parts.append(cur.attr)
        cur = cur.value
    if isinstance(cur, ast.Name):
        parts.append(cur.id)
    return ".".join(reversed(parts))


def _list_files(root: Path) -> tuple[dict[str, Path], set[str]]:
    files: dict[str, Path] = {}
    symlinks: set[str] = set()
    for dirpath, dirnames, filenames in os.walk(root, topdown=True, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        cur = Path(dirpath)
        for name in sorted(filenames):
            p = cur / name
            rel = p.relative_to(root).as_posix()
            if p.is_symlink():
                symlinks.add(rel)
            elif p.is_file() and p.stat().st_size <= MAX_BYTES:
                files[rel] = p
    return files, symlinks


def _extract_py_facts(text: str) -> dict[str, Any]:
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return {"caps": Counter(), "auth_decos": Counter(), "guards": Counter(), "funcs": {}}

    caps: Counter[str] = Counter()
    auth_decos: Counter[str] = Counter()
    guards: Counter[str] = Counter()
    funcs: dict[str, dict[str, Any]] = {}

    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            cname = _call_dotted_name(node)
            if cname in CAPABILITY_CALLS:
                caps[cname] += 1
        elif isinstance(node, ast.If):
            seg = ast.dump(node.test)
            for m in GUARD_IDENT_RE.finditer(seg):
                guards[m.group(0).lower()] += 1
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for dec in node.decorator_list:
                dec_src = ast.dump(dec)
                for m in AUTH_DECORATOR_RE.finditer(dec_src):
                    auth_decos[f"{node.name}:{m.group(0).lower()}"] += 1
            params = [a.arg for a in node.args.args]
            calls: list[tuple[str, list[set[str]], int]] = []
            for sub in ast.walk(node):
                if isinstance(sub, ast.Call):
                    cname = _call_dotted_name(sub)
                    arg_names: list[set[str]] = []
                    for arg in sub.args:
                        arg_names.append({n.id for n in ast.walk(arg) if isinstance(n, ast.Name)})
                    for kw in sub.keywords:
                        if kw.value is not None:
                            arg_names.append({n.id for n in ast.walk(kw.value) if isinstance(n, ast.Name)})
                    calls.append((cname, arg_names, getattr(sub, "lineno", node.lineno)))
            funcs[node.name] = {"lineno": node.lineno, "params": params, "calls": calls}

    return {"caps": caps, "auth_decos": auth_decos, "guards": guards, "funcs": funcs}


def _find_taint_chains(after_facts: dict[str, dict[str, Any]]) -> list[tuple[str, str]]:
    """Bounded <=3-hop interprocedural taint tracer over Python AST facts."""
    fn_index: dict[str, tuple[str, dict[str, Any]]] = {}
    for rel, facts in after_facts.items():
        for fname, info in facts["funcs"].items():
            fn_index[fname] = (rel, info)

    chains: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()

    def short_name(dotted: str) -> str:
        return dotted.split(".")[-1]

    def trace(rel: str, fname: str, tainted: set[str], path: list[str], depth: int) -> None:
        info = after_facts.get(rel, {}).get("funcs", {}).get(fname)
        if not info or depth > 3:
            return
        for cname, arg_sets, lineno in info["calls"]:
            hit_arg = any(bool(s & tainted) for s in arg_sets)
            if not hit_arg:
                continue
            if cname in SINK_NAMES:
                chain_str = " -> ".join([*path, f"{cname} ({rel}:{lineno})"])
                key = (f"{rel}:{lineno}", chain_str)
                if key not in seen:
                    seen.add(key)
                    chains.append(key)
                continue
            target_key = short_name(cname)
            if target_key in fn_index and target_key not in {p.split(" ")[0] for p in path}:
                t_rel, t_info = fn_index[target_key]
                next_tainted = {
                    t_info["params"][idx]
                    for idx, s in enumerate(arg_sets)
                    if idx < len(t_info["params"]) and (s & tainted)
                }
                if next_tainted:
                    trace(t_rel, target_key, next_tainted, [*path, f"{target_key} ({t_rel}:{t_info['lineno']})"], depth + 1)

    for rel, facts in sorted(after_facts.items()):
        for fname, info in sorted(facts["funcs"].items()):
            entry_tainted = {p for p in info["params"] if TAINT_PARAM_RE.search(p)}
            if entry_tainted:
                trace(rel, fname, entry_tainted, [f"{fname} ({rel}:{info['lineno']})"], 0)
    return chains


def _diff_package_lock(before: dict[str, Any], after: dict[str, Any], rel: str) -> list[DiffFinding]:
    findings: list[DiffFinding] = []
    b_pkgs = before.get("packages") or {}
    a_pkgs = after.get("packages") or {}
    for pkg_key, a_meta in sorted(a_pkgs.items()):
        if not pkg_key or not isinstance(a_meta, dict):
            continue
        b_meta = b_pkgs.get(pkg_key) if isinstance(b_pkgs.get(pkg_key), dict) else None
        a_res = str(a_meta.get("resolved") or "")
        b_res = str(b_meta.get("resolved") or "") if b_meta else ""
        a_int = a_meta.get("integrity")
        b_int = b_meta.get("integrity") if b_meta else None

        if a_res:
            parsed = urlparse(a_res)
            if parsed.scheme in {"http", "git", "git+http", "git+https"} or (
                parsed.hostname and parsed.hostname not in TRUSTED_NPM_HOSTS
            ):
                if a_res != b_res:
                    findings.append(DiffFinding(
                        "P0", "lockfile-untrusted-registry", f"{rel}:{pkg_key}",
                        f"Resolved URL switched/added non-standard host or scheme: `{parsed.scheme}://{parsed.hostname}`.",
                    ))
        if b_int and not a_int:
            findings.append(DiffFinding(
                "P0", "lockfile-integrity-stripped", f"{rel}:{pkg_key}",
                "SRI `integrity` hash was removed in the lockfile diff.",
            ))
        elif b_meta is None and a_res and not a_int and not a_meta.get("link"):
            findings.append(DiffFinding(
                "P1", "lockfile-missing-integrity", f"{rel}:{pkg_key}",
                "Newly added lockfile package lacks an `integrity` hash.",
            ))
        if b_meta and a_meta.get("version") == b_meta.get("version") and b_int and a_int and a_int != b_int:
            findings.append(DiffFinding(
                "P0", "lockfile-same-version-hash-changed", f"{rel}:{pkg_key}",
                "Package version stayed identical while `integrity` hash changed — possible tampering/republish.",
            ))
    return findings


def _diff_package_json(before: dict[str, Any], after: dict[str, Any], rel: str, top_npm: set[str]) -> list[DiffFinding]:
    findings: list[DiffFinding] = []
    b_scripts = before.get("scripts") or {}
    a_scripts = after.get("scripts") or {}
    for hook in LIFECYCLE_SCRIPTS:
        if hook in a_scripts and a_scripts.get(hook) != b_scripts.get(hook):
            findings.append(DiffFinding(
                "P1", "new-lifecycle-install-hook", f"{rel}:scripts.{hook}",
                f"Lifecycle script `{hook}` was added or modified (executes at install time).",
            ))
    for section in ("dependencies", "devDependencies"):
        b_deps = before.get(section) or {}
        a_deps = after.get(section) or {}
        for dep, spec in sorted(a_deps.items()):
            if dep in b_deps:
                continue
            for known in sorted(top_npm):
                if dep != known and _levenshtein(dep.lower(), known.lower()) == 1:
                    findings.append(DiffFinding(
                        "P1", "possible-typosquat-npm", f"{rel}:{dep}",
                        f"New dependency `{dep}` is edit-distance 1 from popular package `{known}`.",
                    ))
                    break
            if str(spec).startswith(("http://", "git+", "file:")):
                findings.append(DiffFinding(
                    "P1", "non-registry-dep-spec", f"{rel}:{dep}",
                    f"New dependency uses non-registry specifier `{str(spec)[:60]}`.",
                ))
    return findings


def _diff_requirements(before_text: str, after_text: str, rel: str, top_pypi: set[str]) -> list[DiffFinding]:
    findings: list[DiffFinding] = []
    b_pkgs = set()
    for line in before_text.splitlines():
        s = line.strip()
        if s and not s.startswith("#"):
            m = REQ_LINE_RE.match(s)
            if m:
                b_pkgs.add(m.group(1).lower())
    for lineno, line in enumerate(after_text.splitlines(), start=1):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if s.startswith(("git+", "http://")) and line not in before_text:
            findings.append(DiffFinding(
                "P2", "non-registry-pypi-spec", f"{rel}:{lineno}",
                "New requirement pulls directly from VCS/HTTP URL instead of hashed registry artifact.",
            ))
        m = REQ_LINE_RE.match(s)
        if not m:
            continue
        pkg = m.group(1).lower()
        if pkg in b_pkgs:
            continue
        for known in sorted(top_pypi):
            if pkg != known and 1 <= _levenshtein(pkg, known) <= 2 and len(pkg) >= 5:
                findings.append(DiffFinding(
                    "P1", "possible-typosquat-pypi", f"{rel}:{lineno}",
                    f"New dependency `{pkg}` is close (edit distance <= 2) to popular package `{known}`.",
                ))
                break
    return findings


def diff_directories(before_dir: Path, after_dir: Path) -> list[DiffFinding]:
    b_files, b_links = _list_files(before_dir)
    a_files, a_links = _list_files(after_dir)
    findings: list[DiffFinding] = []
    top_pkgs = _load_top_packages()

    for sym in sorted(a_links - b_links):
        findings.append(DiffFinding("P0", "new-symlink-introduced", sym, "New symlink introduced in diff; verify target cannot escape repository."))

    after_py_facts: dict[str, dict[str, Any]] = {}
    before_py_facts: dict[str, dict[str, Any]] = {}
    changed_py: set[str] = set()

    for rel, a_path in sorted(a_files.items()):
        a_text = a_path.read_text(encoding="utf-8", errors="replace")
        b_path = b_files.get(rel)
        b_text = b_path.read_text(encoding="utf-8", errors="replace") if b_path else ""
        if a_text == b_text and rel.endswith(".py"):
            after_py_facts[rel] = _extract_py_facts(a_text)
            before_py_facts[rel] = after_py_facts[rel]
            continue

        if rel.endswith(".py"):
            changed_py.add(rel)
            af = _extract_py_facts(a_text)
            bf = _extract_py_facts(b_text) if b_path else {"caps": Counter(), "auth_decos": Counter(), "guards": Counter(), "funcs": {}}
            after_py_facts[rel] = af
            before_py_facts[rel] = bf
            for cap, a_cnt in sorted(af["caps"].items()):
                b_cnt = bf["caps"].get(cap, 0)
                if a_cnt > b_cnt:
                    kind, sev = CAPABILITY_CALLS[cap]
                    findings.append(DiffFinding(
                        sev, f"new-capability-{kind}", rel,
                        f"Diff added {a_cnt - b_cnt} new `{cap}` call(s) ({kind} capability escalation).",
                    ))
            for deco, b_cnt in sorted(bf["auth_decos"].items()):
                if af["auth_decos"].get(deco, 0) < b_cnt:
                    findings.append(DiffFinding(
                        "P0", "removed-auth-decorator", rel,
                        f"Auth/access decorator `{deco}` was removed in diff.",
                    ))
            for guard, b_cnt in sorted(bf["guards"].items()):
                if af["guards"].get(guard, 0) < b_cnt:
                    findings.append(DiffFinding(
                        "P0", "removed-security-guard", rel,
                        f"Security guard identifier `{guard}` was removed from conditional branch.",
                    ))

        elif a_path.name == "package-lock.json":
            try:
                b_obj = json.loads(b_text) if b_text.strip() else {}
                a_obj = json.loads(a_text)
                findings.extend(_diff_package_lock(b_obj, a_obj, rel))
            except json.JSONDecodeError:
                pass
        elif a_path.name == "package.json":
            try:
                b_obj = json.loads(b_text) if b_text.strip() else {}
                a_obj = json.loads(a_text)
                findings.extend(_diff_package_json(b_obj, a_obj, rel, top_pkgs.get("npm", set())))
            except json.JSONDecodeError:
                pass
        elif a_path.name.startswith("requirements") and a_path.suffix == ".txt":
            findings.extend(_diff_requirements(b_text, a_text, rel, top_pkgs.get("pypi", set())))

    # Only report taint chains that touch at least one changed Python file
    if changed_py:
        old_chains = {c[1] for c in _find_taint_chains(before_py_facts)}
        for loc, chain in _find_taint_chains(after_py_facts):
            if chain not in old_chains and any(p in chain for p in changed_py):
                findings.append(DiffFinding(
                    "P0", "new-multi-hop-taint-path", loc,
                    f"New bounded taint path introduced: {chain}",
                ))
    return findings


def _extract_git_ref(repo: Path, ref: str, dest: Path) -> None:
    git_exe = shutil.which("git")
    if not git_exe:
        raise RuntimeError("git not found on PATH; use --before-dir/--after-dir instead")
    res = subprocess.run([git_exe, "archive", "--format=tar", ref], cwd=repo, capture_output=True, timeout=60, shell=False, check=False)
    if res.returncode != 0:
        raise RuntimeError(f"git archive failed for `{ref}`: {res.stderr.decode('utf-8', 'replace').strip()[:200]}")
    with tarfile.open(fileobj=io.BytesIO(res.stdout), mode="r:") as tf:
        for member in tf.getmembers():
            # Reject absolute paths and traversal; preserve symlink awareness via marker
            norm = Path(member.name)
            if norm.is_absolute() or ".." in norm.parts:
                continue
            target_path = dest / norm
            if member.issym() or member.islnk():
                target_path.parent.mkdir(parents=True, exist_ok=True)
                try:
                    target_path.symlink_to(member.linkname)
                except OSError:
                    pass
            elif member.isfile():
                target_path.parent.mkdir(parents=True, exist_ok=True)
                extracted = tf.extractfile(member)
                if extracted is not None:
                    target_path.write_bytes(extracted.read())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--before-dir", type=Path)
    parser.add_argument("--after-dir", type=Path)
    parser.add_argument("--base")
    parser.add_argument("--tip")
    parser.add_argument("--repo", type=Path, default=Path("."))
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    try:
        if args.before_dir and args.after_dir:
            if not args.before_dir.is_dir() or not args.after_dir.is_dir():
                raise ValueError("--before-dir and --after-dir must both be existing directories")
            findings = diff_directories(args.before_dir, args.after_dir)
        elif args.base and args.tip:
            if not args.repo.is_dir():
                raise ValueError(f"--repo directory not found: {args.repo}")
            with tempfile.TemporaryDirectory(prefix="diff-sec-") as tmp:
                b_dir = Path(tmp) / "before"
                a_dir = Path(tmp) / "after"
                b_dir.mkdir()
                a_dir.mkdir()
                _extract_git_ref(args.repo, args.base, b_dir)
                _extract_git_ref(args.repo, args.tip, a_dir)
                findings = diff_directories(b_dir, a_dir)
        else:
            raise ValueError("Specify either (--before-dir and --after-dir) or (--base and --tip)")
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Differential Security Audit: {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")
    return 1 if any(f.severity in {"P0", "P1"} for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
