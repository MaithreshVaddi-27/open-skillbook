#!/usr/bin/env python3
"""render_review.py: Pure-stdlib offline HTML reviewer for ablation & trigger eval JSON results.

Generates a self-contained single HTML file (zero external assets, zero JS CDN) with strict
HTML escaping so untrusted model outputs can never execute script in the reviewer browser.
"""

from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import Any


def _esc(val: Any) -> str:
    return html.escape("" if val is None else str(val), quote=True)


def render_html(data: dict[str, Any], title: str) -> str:
    sections: list[str] = []

    meta_rows = "".join(
        f"<tr><th>{_esc(k)}</th><td>{_esc(v)}</td></tr>"
        for k, v in (
            ("Commit / Snapshot", data.get("commit", data.get("snapshot", "unknown"))),
            ("Timestamp", data.get("timestamp", "unknown")),
            ("Runner / Mode", f"{data.get('runner', 'unknown')} / {data.get('mode', 'default')}"),
            ("Trials", data.get("trials", "")),
            ("Catalog Size", data.get("catalog_size", "")),
        )
        if v != ""
    )
    sections.append(f"<section><h2>Run Metadata</h2><table>{meta_rows}</table></section>")

    if "stats" in data and isinstance(data["stats"], dict):
        st = data["stats"]
        paired = st.get("paired", {})
        base = st.get("baseline", {})
        cand = st.get("candidate", {})
        sat = st.get("saturation", {})
        sections.append(
            "<section><h2>Statistical Summary</h2><table>"
            "<tr><th>Arm</th><th>Majority Rate</th><th>Wilson 95% CI</th><th>pass@k</th><th>pass^k</th></tr>"
            f"<tr><td>Baseline</td><td>{_esc(base.get('majority_rate'))}</td><td>{_esc(base.get('wilson_95_ci'))}</td>"
            f"<td>{_esc(base.get('pass_at_k'))}</td><td>{_esc(base.get('pass_pow_k_empirical'))}</td></tr>"
            f"<tr><td>Candidate</td><td>{_esc(cand.get('majority_rate'))}</td><td>{_esc(cand.get('wilson_95_ci'))}</td>"
            f"<td>{_esc(cand.get('pass_at_k'))}</td><td>{_esc(cand.get('pass_pow_k_empirical'))}</td></tr>"
            "</table>"
            f"<p><strong>Claim Status:</strong> {_esc(st.get('claim_status'))} | "
            f"<strong>Exact McNemar p:</strong> {_esc(paired.get('exact_mcnemar_p'))} | "
            f"<strong>Bootstrap 95% CI:</strong> {_esc(paired.get('bootstrap_95_ci'))} | "
            f"<strong>Saturated tasks:</strong> {_esc(sat.get('saturated_ratio'))}</p></section>"
        )

    if isinstance(data.get("results"), dict) and "test" in data["results"]:
        rows_html = []
        for split in ("test", "train"):
            bucket = data["results"].get(split) or {}
            rows_html.append(
                f"<tr><td><strong>{_esc(split)}</strong></td><td>{_esc(bucket.get('total'))}</td>"
                f"<td>{_esc(bucket.get('precision'))}</td><td>{_esc(bucket.get('recall'))}</td>"
                f"<td>{_esc(bucket.get('accuracy'))}</td><td>{_esc(bucket.get('forbidden_activations'))}</td></tr>"
            )
        sections.append(
            "<section><h2>Trigger Summary</h2><table>"
            "<tr><th>Split</th><th>Cases</th><th>Precision</th><th>Recall</th><th>Accuracy</th><th>Forbidden</th></tr>"
            + "".join(rows_html)
            + "</table></section>"
        )
        per_case = (data["results"].get("test") or {}).get("per_case") or []
        if per_case:
            case_rows = "".join(
                f"<tr class=\"{'ok' if c.get('correct') else 'fail'}\">"
                f"<td>{_esc(c.get('id'))}</td><td>{_esc(c.get('expected'))}</td>"
                f"<td>{_esc(c.get('predicted'))}</td><td>{_esc(c.get('consistent'))}</td>"
                f"<td>{_esc('PASS' if c.get('correct') else 'FAIL')}</td></tr>"
                for c in per_case
            )
            sections.append(
                "<section><h2>Test-Split Decisions</h2><table>"
                "<tr><th>Case</th><th>Expected</th><th>Predicted</th><th>Consistent</th><th>Result</th></tr>"
                f"{case_rows}</table></section>"
            )

    if isinstance(data.get("tasks"), list):
        task_rows = []
        for t in data["tasks"]:
            arms = t.get("arms", {})
            arm_cells = " | ".join(
                f"{k}: {'PASS' if v.get('passed') else 'FAIL'} ({v.get('duration_ms', 0)}ms, activated={v.get('skill_activated')})"
                for k, v in sorted(arms.items())
            )
            task_rows.append(
                f"<tr><td>{_esc(t.get('id'))}</td><td>{_esc(t.get('skill'))}</td>"
                f"<td>{_esc(arm_cells)}</td></tr>"
            )
        sections.append(
            "<section><h2>Task Results</h2><table>"
            "<tr><th>Task</th><th>Skill</th><th>Arms</th></tr>"
            + "".join(task_rows)
            + "</table></section>"
        )

    body = "\n".join(sections)
    return (
        "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">"
        f"<title>{_esc(title)}</title>"
        "<style>"
        "body{font-family:system-ui,-apple-system,sans-serif;max-width:1080px;margin:2rem auto;padding:0 1rem;color:#111;background:#fafafa;}"
        "h1,h2{margin-top:1.5rem;}table{width:100%;border-collapse:collapse;background:#fff;margin:.5rem 0 1rem;}"
        "th,td{border:1px solid #d4d4d8;padding:.45rem .6rem;text-align:left;font-size:.9rem;vertical-align:top;}"
        "th{background:#f4f4f5;}tr.fail td{background:#fef2f2;}tr.ok td{background:#f0fdf4;}"
        "p{line-height:1.5;}"
        "</style></head><body>"
        f"<h1>{_esc(title)}</h1>{body}</body></html>\n"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render an eval result JSON artifact as a static offline HTML report.")
    parser.add_argument("input", type=Path, help="Result JSON file.")
    parser.add_argument("--output", type=Path, required=True, help="Output HTML file path.")
    parser.add_argument("--title", default="Open Skillbook Evaluation Review")
    args = parser.parse_args(argv)

    if not args.input.is_file():
        print(f"ERROR: Input file not found: {args.input}", file=sys.stderr)
        return 2
    try:
        data = json.loads(args.input.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Input JSON root must be an object")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(render_html(data, args.title), encoding="utf-8")
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"Wrote {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
