#!/usr/bin/env python3
"""audit_finops_iac.py: Zero-dependency static FinOps auditor for Terraform/HCL & Kubernetes manifests.

Inspects .tf, .tofu, .yaml, and .yml files to catch:
- P0: `aws_autoscaling_group` missing `max_size` or Kubernetes `HorizontalPodAutoscaler` missing `maxReplicas`
- P1: Legacy `gp2` EBS/RDS storage (`volume_type` / `storage_type` / `type = "gp2"`)
- P1: `aws_cloudwatch_log_group` missing `retention_in_days`
- P1: `aws_s3_bucket` in Terraform without `aws_s3_bucket_lifecycle_configuration` / `abort_incomplete_multipart_upload`
- P1: `aws_nat_gateway` in Terraform without any `aws_vpc_endpoint` for Gateway S3/DynamoDB bypass
- P1: `provider "aws"` missing `default_tags`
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
TF_EXTS = {".tf", ".tofu"}
YAML_EXTS = {".yaml", ".yml"}
MAX_BYTES = 1_500_000
SELF_PATH = Path(__file__).resolve()

GP2_RE = re.compile(r"\b(?:volume_type|storage_type|type)\s*[:=]\s*['\"]gp2['\"]", re.I)


@dataclass
class FinopsFinding:
    severity: str
    rule: str
    location: str
    message: str


def _strip_hash_comments(source: str) -> str:
    return re.sub(r"(?m)#.*$", "", source)


HCL_BLOCK_PATTERNS: dict[str, re.Pattern[str]] = {
    "aws_provider": re.compile(r'^\s*provider\s+"aws"(?=\s|\{)[^\n{]*\{', re.M),
    "aws_asg": re.compile(r'^\s*resource\s+"aws_autoscaling_group"(?=\s|\{)[^\n{]*\{', re.M),
    "aws_log_group": re.compile(r'^\s*resource\s+"aws_cloudwatch_log_group"(?=\s|\{)[^\n{]*\{', re.M),
    "aws_s3_bucket": re.compile(r'^\s*resource\s+"aws_s3_bucket"(?=\s|\{)[^\n{]*\{', re.M),
    "aws_nat_gw": re.compile(r'^\s*resource\s+"aws_nat_gateway"(?=\s|\{)[^\n{]*\{', re.M),
}


def _extract_hcl_blocks(text: str, block_key: str) -> list[tuple[int, str, str]]:
    """Return list of (start_lineno, header, block_body) matching precompiled HCL block declarations."""
    blocks: list[tuple[int, str, str]] = []
    pattern = HCL_BLOCK_PATTERNS[block_key]
    for m in pattern.finditer(text):
        start_idx = m.start()
        lineno = text[:start_idx].count("\n") + 1
        brace_idx = m.end() - 1
        depth = 0
        pos = brace_idx
        while pos < len(text):
            ch = text[pos]
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    blocks.append((lineno, m.group(0), text[brace_idx : pos + 1]))
                    break
            pos += 1
    return blocks


def scan_terraform_group(tf_files: list[tuple[Path, str]]) -> list[FinopsFinding]:
    """Scan Terraform/OpenTofu files preserving cross-file module awareness."""
    findings: list[FinopsFinding] = []
    all_cleaned: list[tuple[str, str]] = []
    for p, rel in tf_files:
        cleaned = _strip_hash_comments(p.read_text(encoding="utf-8", errors="replace"))
        all_cleaned.append((rel, cleaned))

    combined = "\n".join(text for _, text in all_cleaned)
    has_lifecycle_cfg = "aws_s3_bucket_lifecycle_configuration" in combined and "abort_incomplete_multipart_upload" in combined
    has_vpc_endpoint = "aws_vpc_endpoint" in combined

    for rel, text in all_cleaned:
        for idx, line in enumerate(text.splitlines(), 1):
            if GP2_RE.search(line):
                findings.append(
                    FinopsFinding(
                        "P1",
                        "ebs-legacy-gp2-volume",
                        f"{rel}:{idx}",
                        "Legacy `gp2` volume configured; switch to `gp3` for lower baseline cost and decoupled IOPS.",
                    )
                )

        for lineno, _, body in _extract_hcl_blocks(text, "aws_provider"):
            if "default_tags" not in body:
                findings.append(
                    FinopsFinding(
                        "P1",
                        "aws-provider-missing-default-tags",
                        f"{rel}:{lineno}",
                        "`provider \"aws\"` lacks `default_tags` block for FinOps cost allocation.",
                    )
                )

        for lineno, _, body in _extract_hcl_blocks(text, "aws_asg"):
            if not re.search(r"\bmax_size\s*=", body):
                findings.append(
                    FinopsFinding(
                        "P0",
                        "unbounded-autoscaling-max",
                        f"{rel}:{lineno}",
                        "`aws_autoscaling_group` missing explicit `max_size` upper cost ceiling.",
                    )
                )

        for lineno, _, body in _extract_hcl_blocks(text, "aws_log_group"):
            if not re.search(r"\bretention_in_days\s*=", body):
                findings.append(
                    FinopsFinding(
                        "P1",
                        "cloudwatch-infinite-log-retention",
                        f"{rel}:{lineno}",
                        "`aws_cloudwatch_log_group` omits `retention_in_days`, retaining logs forever by default.",
                    )
                )

        for lineno, _, body in _extract_hcl_blocks(text, "aws_s3_bucket"):
            inline_abort = "abort_incomplete_multipart_upload" in body
            if not has_lifecycle_cfg and not inline_abort:
                findings.append(
                    FinopsFinding(
                        "P1",
                        "s3-missing-lifecycle-or-abort-multipart",
                        f"{rel}:{lineno}",
                        "`aws_s3_bucket` lacks lifecycle rules with `abort_incomplete_multipart_upload`.",
                    )
                )

        for lineno, _, _ in _extract_hcl_blocks(text, "aws_nat_gw"):
            if not has_vpc_endpoint:
                findings.append(
                    FinopsFinding(
                        "P1",
                        "nat-gateway-missing-vpc-endpoints",
                        f"{rel}:{lineno}",
                        "`aws_nat_gateway` deployed without S3/DynamoDB `aws_vpc_endpoint` (routes AWS traffic over billed NAT per-GB).",
                    )
                )

    return findings


def scan_yaml_finops(path: Path, rel: str) -> list[FinopsFinding]:
    findings: list[FinopsFinding] = []
    cleaned = _strip_hash_comments(path.read_text(encoding="utf-8", errors="replace"))
    for idx, line in enumerate(cleaned.splitlines(), 1):
        if GP2_RE.search(line):
            findings.append(
                FinopsFinding(
                    "P1",
                    "ebs-legacy-gp2-volume",
                    f"{rel}:{idx}",
                    "Legacy `gp2` StorageClass/volume type configured; migrate to `gp3`.",
                )
            )

    if re.search(r"kind:\s*HorizontalPodAutoscaler\b", cleaned):
        docs = re.split(r"(?m)^---\s*$", cleaned)
        offset = 0
        for doc in docs:
            if re.search(r"kind:\s*HorizontalPodAutoscaler\b", doc) and not re.search(r"\bmaxReplicas\s*:", doc):
                findings.append(
                    FinopsFinding(
                        "P0",
                        "unbounded-autoscaling-max",
                        f"{rel}:{offset + 1}",
                        "Kubernetes `HorizontalPodAutoscaler` missing explicit `maxReplicas` cap.",
                    )
                )
            offset += doc.count("\n") + 1
    return findings


def scan_target(target: Path) -> list[FinopsFinding]:
    files = [target] if target.is_file() else _walk_files(target, SKIP_DIRS)
    findings: list[FinopsFinding] = []
    tf_files: list[tuple[Path, str]] = []
    for p in files:
        if p.is_dir() or p.is_symlink() or any(part in SKIP_DIRS for part in p.parts):
            continue
        if p.resolve() == SELF_PATH or p.stat().st_size > MAX_BYTES:
            continue
        rel = p.as_posix() if target.is_file() else p.relative_to(target).as_posix()
        ext = p.suffix.lower()
        if ext in TF_EXTS:
            tf_files.append((p, rel))
        elif ext in YAML_EXTS:
            findings.extend(scan_yaml_finops(p, rel))

    if tf_files:
        findings.extend(scan_terraform_group(tf_files))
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
    ap = argparse.ArgumentParser(description="Audit Terraform and Kubernetes manifests for cloud FinOps cost hazards.")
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
        print(f"Cloud FinOps Audit: {len(findings)} finding(s)")
    return 1 if blocking else 0


if __name__ == "__main__":
    sys.exit(main())
