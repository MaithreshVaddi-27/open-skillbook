#!/usr/bin/env python3
"""verify_temporal_rules.py: Pure-stdlib zoneinfo DST gap/fold, month-end drift & interval verifier.

Subcommands:
  recurrence <spec.json> [--json]
  intervals <bookings.json> [--json]

Zero third-party deps, zero network, zero dynamic code execution.
Exit codes: 0 clean, 1 P0/P1 findings, 2 usage/IO error.
"""

from __future__ import annotations

import argparse
import calendar
import json
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


@dataclass
class Finding:
    severity: str
    rule: str
    location: str
    message: str


def check_recurrence(data: dict[str, Any]) -> tuple[list[Finding], dict[str, Any]]:
    tz_name = str(data.get("timezone", "UTC"))
    if tz_name.upper() in {"UTC", "ETC/UTC", "Z"}:
        tz: timezone | ZoneInfo = timezone.utc
    else:
        try:
            tz = ZoneInfo(tz_name)
        except ZoneInfoNotFoundError as exc:
            raise ValueError(f"Unknown IANA timezone '{tz_name}' (install tzdata on Windows)") from exc

    year = int(data.get("start_year", 2026))
    month = int(data.get("start_month", 1))
    anchor_day = int(data.get("anchor_day", 1))
    hour = int(data.get("hour", 9))
    minute = int(data.get("minute", 0))
    months = int(data.get("months", 12))
    anchor_mode = str(data.get("anchor_mode", "anchored")).lower()
    dst_policy = str(data.get("dst_policy", "")).strip()

    if not (1 <= month <= 12 and 1 <= anchor_day <= 31 and 0 <= hour <= 23 and 0 <= minute <= 59 and 1 <= months <= 120):
        raise ValueError("Recurrence date/time fields out of valid range")

    findings: list[Finding] = []
    cur_day = anchor_day
    gaps = 0
    ambiguous = 0
    drifted = False

    for step in range(months):
        ym = (year * 12 + (month - 1)) + step
        y, m = divmod(ym, 12)
        m += 1
        last_dom = calendar.monthrange(y, m)[1]
        if anchor_mode == "iterative":
            cur_day = min(cur_day, last_dom)
            day = cur_day
            if day < min(anchor_day, last_dom) and not drifted:
                drifted = True
                findings.append(Finding("P0", "month-end-iterative-drift", f"{y:04d}-{m:02d}-{day:02d}", f"Iterative month stepping permanently drifted anchor day {anchor_day} -> {day}."))
        else:
            day = min(anchor_day, last_dom)

        # Also test candidate wall time on every day of DST-risk month? Check scheduled occurrence + sample day
        naive = datetime(y, m, day, hour, minute)
        d0 = naive.replace(tzinfo=tz, fold=0)
        d1 = naive.replace(tzinfo=tz, fold=1)
        rt = d0.astimezone(timezone.utc).astimezone(tz).replace(tzinfo=None)
        if rt != naive:
            gaps += 1
            if not dst_policy:
                findings.append(Finding("P1", "dst-nonexistent-wall-time", f"{y:04d}-{m:02d}-{day:02d} {hour:02d}:{minute:02d}", f"Local time does not exist in {tz_name} (spring-forward gap); declare dst_policy."))
        elif d0.utcoffset() != d1.utcoffset():
            ambiguous += 1
            if not dst_policy:
                findings.append(Finding("P1", "dst-ambiguous-wall-time", f"{y:04d}-{m:02d}-{day:02d} {hour:02d}:{minute:02d}", f"Local time occurs twice in {tz_name} (fall-back fold=0/1); declare dst_policy."))

    if data.get("check_daily_dst") and not dst_policy and tz_name != "UTC":
        # Probe full year day-by-day for spring-forward gap / fall-back overlap at (hour, minute)
        for m_i in range(1, 13):
            for d_i in range(1, calendar.monthrange(year, m_i)[1] + 1):
                naive = datetime(year, m_i, d_i, hour, minute)
                d0 = naive.replace(tzinfo=tz, fold=0)
                d1 = naive.replace(tzinfo=tz, fold=1)
                rt = d0.astimezone(timezone.utc).astimezone(tz).replace(tzinfo=None)
                if rt != naive:
                    gaps += 1
                    findings.append(Finding("P1", "dst-nonexistent-wall-time", f"{year:04d}-{m_i:02d}-{d_i:02d} {hour:02d}:{minute:02d}", f"Daily rule hits nonexistent spring-forward wall time in {tz_name}."))
                elif d0.utcoffset() != d1.utcoffset():
                    ambiguous += 1
                    findings.append(Finding("P1", "dst-ambiguous-wall-time", f"{year:04d}-{m_i:02d}-{d_i:02d} {hour:02d}:{minute:02d}", f"Daily rule hits ambiguous fall-back wall time in {tz_name}."))

    return findings, {"timezone": tz_name, "months_checked": months, "dst_gaps": gaps, "dst_ambiguous": ambiguous}


def check_intervals(data: dict[str, Any]) -> tuple[list[Finding], dict[str, Any]]:
    raw_items = data.get("intervals")
    if not isinstance(raw_items, list) or not raw_items:
        raise ValueError("intervals JSON must contain non-empty 'intervals' list")
    parsed: list[tuple[datetime, datetime, str]] = []
    findings: list[Finding] = []
    for idx, item in enumerate(raw_items):
        s = datetime.fromisoformat(str(item["start"]).replace("Z", "+00:00"))
        e = datetime.fromisoformat(str(item["end"]).replace("Z", "+00:00"))
        label = str(item.get("id", f"interval_{idx}"))
        if e <= s:
            findings.append(Finding("P0", "invalid-empty-or-reversed-interval", label, f"Interval [{s.isoformat()}, {e.isoformat()}) has end <= start."))
        else:
            parsed.append((s, e, label))
    parsed.sort(key=lambda t: t[0])
    overlaps = 0
    gaps = 0
    for i in range(len(parsed) - 1):
        _, e1, l1 = parsed[i]
        s2, _, l2 = parsed[i + 1]
        if s2 < e1:
            overlaps += 1
            findings.append(Finding("P1", "interval-overlap", f"{l1}&{l2}", f"Half-open intervals '{l1}' and '{l2}' overlap ({s2.isoformat()} < {e1.isoformat()})."))
        elif s2 > e1 and data.get("require_contiguous"):
            gaps += 1
            findings.append(Finding("P1", "interval-gap", f"{l1}->{l2}", f"Gap between '{l1}' end ({e1.isoformat()}) and '{l2}' start ({s2.isoformat()})."))
    return findings, {"count": len(parsed), "overlaps": overlaps, "gaps": gaps}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify calendar recurrences, DST gaps/folds & intervals.")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("recurrence", "intervals"):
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
        findings, summary = check_recurrence(data) if args.command == "recurrence" else check_intervals(data)
    except (ValueError, KeyError, json.JSONDecodeError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({"count": len(findings), "findings": [asdict(f) for f in findings], "summary": summary}, indent=2))
    else:
        print(f"Temporal Check ({args.command}): {len(findings)} finding(s)")
        for f in findings:
            print(f"[{f.severity}] ({f.rule}) {f.location} -- {f.message}")
    return 1 if any(f.severity in ("P0", "P1") for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
