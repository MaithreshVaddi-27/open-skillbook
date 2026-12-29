#!/usr/bin/env python3
"""diff_build_artifacts.py: Pure-stdlib reproducible build artifact differ & config scanner.

Subcommands:
  diff <artifact_a> <artifact_b> [--json]   Read-only diff of dirs, .zip/.whl, or .tar*.
  scan-config <target> [--json]             Scans build configs for non-hermetic flags/macros.

Zero extraction to disk, zero third-party deps, zero dynamic code execution, pruned os.walk.
Exit codes: 0 clean/identical, 1 drift/P0-P1 findings, 2 usage/IO error.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tarfile
import zipfile
from dataclasses import asdict, dataclass
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".next", "dist", "build", ".venv", "venv", "__pycache__"}
SELF_PATH = Path(__file__).resolve()
CONFIG_NAMES = {"Makefile", "CMakeLists.txt", "Dockerfile", "build.rs", "setup.py", "pyproject.toml"}
CONFIG_EXTS = {".mk", ".cmake", ".c", ".cc", ".cpp", ".h", ".toml", ".sh"}
MAX_BYTES = 1_500_000
MAX_MEMBERS = 5_000
MAX_SINGLE_MEMBER_BYTES = 25_000_000
MAX_TOTAL_ARCHIVE_BYTES = 100_000_000

NON_HERMETIC_RULES = (
    ("P1", "march-native-flag", re.compile(r"-march=native\b"), "Avoid -march=native in release builds; pin explicit target ISA."),
    ("P1", "build-clock-macro", re.compile(r"\b(?:__DATE__|__TIME__|__TIMESTAMP__)\b"), "Embedded wall-clock macro breaks reproducible builds."),
    ("P1", "gzip-timestamp-flag", re.compile(r"\bgzip\b(?![^\n|;&]*(?:\s-n\b|--no-name\b))"), "Pass `gzip -n` / `--no-name` so archive headers do not embed wall-clock timestamps."),
    ("P1", "non-utc-tz-pin", re.compile(r"\bTZ=(?!UTC\b|GMT\b|Etc/UTC\b|\"?\$)([A-Za-z0-9_./+-]+)"), "Non-UTC TZ leaks host/region timezone formatting into builds; pin TZ=UTC."),
    ("P2", "absolute-build-path-risk", re.compile(r"\$(?:HOME|USER|PWD)\b"), "Check whether host path/user env vars leak into generated artifacts."),
)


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


def _read_bounded_stream(fh, name: str, running_total: int) -> tuple[str, int]:
    """Hash a stream read-only while enforcing single-member and total decompression caps."""
    h = hashlib.sha256()
    member_bytes = 0
    while True:
        chunk = fh.read(65536)
        if not chunk:
            break
        member_bytes += len(chunk)
        running_total += len(chunk)
        if member_bytes > MAX_SINGLE_MEMBER_BYTES:
            raise ValueError(f"Archive member '{name}' exceeds single-member limit ({MAX_SINGLE_MEMBER_BYTES} bytes)")
        if running_total > MAX_TOTAL_ARCHIVE_BYTES:
            raise ValueError(f"Archive exceeds total read limit ({MAX_TOTAL_ARCHIVE_BYTES} bytes)")
        h.update(chunk)
    return h.hexdigest(), running_total


def _read_artifact(path: Path) -> tuple[list[str], dict[str, str], dict[str, str], list[str], dict[str, str]]:
    """Return (member_order, content_sha256_map, metadata_map, duplicate_names, link_targets) read-only."""
    order: list[str] = []
    hashes: dict[str, str] = {}
    meta: dict[str, str] = {}
    duplicates: list[str] = []
    links: dict[str, str] = {}
    seen: set[str] = set()
    total_bytes = 0

    if path.is_dir():
        for fp in _walk_files(path):
            rel = fp.relative_to(path).as_posix()
            st = fp.stat()
            if st.st_size > MAX_SINGLE_MEMBER_BYTES:
                raise ValueError(f"Directory file '{rel}' exceeds single-file limit ({MAX_SINGLE_MEMBER_BYTES} bytes)")
            order.append(rel)
            with fp.open("rb") as fh:
                hashes[rel], total_bytes = _read_bounded_stream(fh, rel, total_bytes)
            mode_exec = "x" if (st.st_mode & 0o111) else "-"
            meta[rel] = f"mtime={int(st.st_mtime)},exec={mode_exec}"
        return order, hashes, meta, duplicates, links

    lower = path.name.lower()
    if lower.endswith((".zip", ".whl", ".jar")):
        with zipfile.ZipFile(path, "r") as zf:
            infos = zf.infolist()
            if len(infos) > MAX_MEMBERS:
                raise ValueError(f"Archive exceeds member limit ({MAX_MEMBERS})")
            for info in infos:
                if info.is_dir():
                    continue
                if info.filename in seen:
                    duplicates.append(info.filename)
                    continue
                seen.add(info.filename)
                order.append(info.filename)
                if info.file_size > MAX_SINGLE_MEMBER_BYTES:
                    raise ValueError(f"Archive member '{info.filename}' exceeds single-member limit ({MAX_SINGLE_MEMBER_BYTES} bytes)")
                with zf.open(info, "r") as fh:
                    hashes[info.filename], total_bytes = _read_bounded_stream(fh, info.filename, total_bytes)
                perm = (info.external_attr >> 16) & 0o777
                meta[info.filename] = f"dt={info.date_time},mode={oct(perm) if perm else 'unset'}"
        return order, hashes, meta, duplicates, links

    if lower.endswith((".tar", ".tar.gz", ".tgz", ".tar.bz2", ".tar.xz")):
        with tarfile.open(path, "r:*") as tf:
            members = tf.getmembers()
            if len(members) > MAX_MEMBERS:
                raise ValueError(f"Archive exceeds member limit ({MAX_MEMBERS})")
            for m in members:
                if m.isdir():
                    continue
                if m.name in seen:
                    duplicates.append(m.name)
                    continue
                seen.add(m.name)
                if m.issym() or m.islnk():
                    kind = "symlink" if m.issym() else "hardlink"
                    links[m.name] = f"{kind}->{m.linkname}"
                    order.append(m.name)
                    meta[m.name] = f"mtime={int(m.mtime)},uid={m.uid},gid={m.gid},mode={oct(m.mode & 0o777)}"
                    continue
                if not m.isfile():
                    continue
                if m.size > MAX_SINGLE_MEMBER_BYTES:
                    raise ValueError(f"Archive member '{m.name}' exceeds single-member limit ({MAX_SINGLE_MEMBER_BYTES} bytes)")
                order.append(m.name)
                fh = tf.extractfile(m)
                if fh is not None:
                    with fh:
                        hashes[m.name], total_bytes = _read_bounded_stream(fh, m.name, total_bytes)
                meta[m.name] = f"mtime={int(m.mtime)},uid={m.uid},gid={m.gid},mode={oct(m.mode & 0o777)}"
        return order, hashes, meta, duplicates, links

    st = path.stat()
    if st.st_size > MAX_SINGLE_MEMBER_BYTES:
        raise ValueError(f"File '{path.name}' exceeds single-file limit ({MAX_SINGLE_MEMBER_BYTES} bytes)")
    order.append(path.name)
    with path.open("rb") as fh:
        hashes[path.name], _ = _read_bounded_stream(fh, path.name, 0)
    meta[path.name] = f"size={st.st_size}"
    return order, hashes, meta, duplicates, links


def diff_artifacts(a: Path, b: Path) -> list[Finding]:
    ord_a, h_a, m_a, dup_a, links_a = _read_artifact(a)
    ord_b, h_b, m_b, dup_b, links_b = _read_artifact(b)
    findings: list[Finding] = []

    for label, dups in (("A", dup_a), ("B", dup_b)):
        for name in sorted(set(dups))[:10]:
            findings.append(Finding("P1", "archive-duplicate-entry", f"{label}:{name}", f"Duplicate archive entry '{name}' in artifact {label} (parser-differential risk)."))

    for name in sorted(set(links_a) | set(links_b)):
        if links_a.get(name) != links_b.get(name):
            findings.append(Finding("P1", "archive-link-drift", name, f"Link target differs ({links_a.get(name, 'absent')} vs {links_b.get(name, 'absent')})."))

    only_a = sorted(set(h_a) - set(h_b))
    only_b = sorted(set(h_b) - set(h_a))
    for name in only_a[:10]:
        findings.append(Finding("P0", "artifact-missing-in-b", name, f"Entry '{name}' present only in A."))
    for name in only_b[:10]:
        findings.append(Finding("P0", "artifact-extra-in-b", name, f"Entry '{name}' present only in B."))

    common = sorted(set(h_a) & set(h_b))
    for name in common:
        if h_a[name] != h_b[name]:
            findings.append(Finding("P0", "artifact-content-mismatch", name, f"Content SHA-256 differs ({h_a[name][:12]} vs {h_b[name][:12]})."))
        elif m_a[name] != m_b[name]:
            findings.append(Finding("P1", "artifact-metadata-drift", name, f"Metadata differs despite identical content ({m_a[name]} vs {m_b[name]}); pin SOURCE_DATE_EPOCH and normalized modes."))

    if set(ord_a) == set(ord_b) and ord_a != ord_b:
        findings.append(Finding("P1", "archive-entry-order-drift", "archive", "Identical file sets packed in different member order; sort entries deterministically."))
    return findings


def scan_config(target: Path) -> list[Finding]:
    findings: list[Finding] = []
    files = [target] if target.is_file() else _walk_files(target)
    base = target.parent if target.is_file() else target
    for fp in files:
        if fp.resolve() == SELF_PATH or fp.is_symlink():
            continue
        if fp.name not in CONFIG_NAMES and fp.suffix.lower() not in CONFIG_EXTS:
            continue
        if fp.stat().st_size > MAX_BYTES:
            continue
        rel = fp.relative_to(base).as_posix() if fp != base else fp.name
        for lineno, line in enumerate(fp.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
            stripped = line.lstrip()
            if stripped.startswith(("#", "//", "/*")):
                continue
            for sev, rule, pat, msg in NON_HERMETIC_RULES:
                if pat.search(line):
                    findings.append(Finding(sev, rule, f"{rel}:{lineno}", msg))
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build hermeticity & reproducibility forensics.")
    sub = parser.add_subparsers(dest="command", required=True)
    p_df = sub.add_parser("diff")
    p_df.add_argument("artifact_a", type=Path)
    p_df.add_argument("artifact_b", type=Path)
    p_df.add_argument("--json", action="store_true")

    p_sc = sub.add_parser("scan-config")
    p_sc.add_argument("target", type=Path)
    p_sc.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    try:
        if args.command == "diff":
            if not args.artifact_a.exists() or not args.artifact_b.exists():
                print("Error: both artifact paths must exist", file=sys.stderr)
                return 2
            findings = diff_artifacts(args.artifact_a, args.artifact_b)
        else:
            if not args.target.exists():
                print(f"Error: target not found: {args.target}", file=sys.stderr)
                return 2
            findings = scan_config(args.target)
    except (ValueError, OSError, zipfile.BadZipFile, tarfile.TarError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings]}, indent=2))
    else:
        print(f"Build Hermeticity ({args.command}): {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")
    return 1 if any(f.severity in ("P0", "P1") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
