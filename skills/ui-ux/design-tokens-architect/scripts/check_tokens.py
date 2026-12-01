#!/usr/bin/env python3
"""check_tokens.py: Zero-dependency W3C DTCG & CSS token validator + WCAG 2.2 contrast calculator.

Supports hex (#rgb, #rrggbb, #rgba, #rrggbbaa), rgb()/rgba(), hsl()/hsla(),
oklch(L C H [/ alpha]), and DTCG srgb/oklch color objects with alpha compositing.
"""

from __future__ import annotations

import argparse
import colorsys
import json
import math
import re
import sys
from pathlib import Path
from typing import Any

HEX_RE = re.compile(r"^#([0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
RGB_RE = re.compile(
    r"^rgba?\(\s*([\d.]+)\s*[,\s]\s*([\d.]+)\s*[,\s]\s*([\d.]+)(?:\s*[,/]\s*([\d.]+%?))?\s*\)$"
)
HSL_RE = re.compile(
    r"^hsla?\(\s*([\d.]+(?:deg)?)\s*[,\s]\s*([\d.]+)%\s*[,\s]\s*([\d.]+)%(?:\s*[,/]\s*([\d.]+%?))?\s*\)$"
)
OKLCH_RE = re.compile(
    r"^oklch\(\s*([\d.]+%?)\s+([\d.]+)\s+([\d.]+(?:deg)?)(?:\s*/\s*([\d.]+%?))?\s*\)$"
)
CSS_VAR_RE = re.compile(r"(--[a-zA-Z0-9_-]+)\s*:\s*([^;{}]+);")
ALIAS_RE = re.compile(r"^\{([^{}]+)\}$")
VAR_REF_RE = re.compile(r"var\(\s*(--[a-zA-Z0-9_-]+)(?:\s*,\s*([^)]+))?\s*\)")


def _oklch_to_srgb(l_val: float, c_val: float, h_deg: float) -> tuple[float, float, float]:
    """Convert OKLCH (L in 0..1, C >= 0, H in degrees) to clamped sRGB 0..1."""
    h_rad = math.radians(h_deg)
    a = c_val * math.cos(h_rad)
    b = c_val * math.sin(h_rad)

    l_ = l_val + 0.3963377774 * a + 0.2158037573 * b
    m_ = l_val - 0.1055613458 * a - 0.0638541728 * b
    s_ = l_val - 0.0894841775 * a - 1.2914855480 * b

    l3 = l_ * l_ * l_
    m3 = m_ * m_ * m_
    s3 = s_ * s_ * s_

    r_lin = +4.0767416621 * l3 - 3.3077115913 * m3 + 0.2309699292 * s3
    g_lin = -1.2684380046 * l3 + 2.6097574011 * m3 - 0.3413193965 * s3
    b_lin = -0.0041960863 * l3 - 0.7034186147 * m3 + 1.7076147010 * s3

    def encode(c: float) -> float:
        c = max(0.0, min(1.0, c))
        return 12.92 * c if c <= 0.0031308 else 1.055 * (c ** (1.0 / 2.4)) - 0.055

    return encode(r_lin), encode(g_lin), encode(b_lin)


def _parse_alpha(raw: str | None) -> float:
    if not raw:
        return 1.0
    val = float(raw[:-1]) / 100.0 if raw.endswith("%") else float(raw)
    return max(0.0, min(1.0, val))


def parse_color(val: Any) -> tuple[float, float, float, float]:
    """Parse hex, rgb(), hsl(), oklch(), or DTCG color object into sRGBA (0..1)."""
    if isinstance(val, dict):
        space = str(val.get("colorSpace", "")).lower()
        comps = val.get("components", [])
        if len(comps) < 3:
            raise ValueError(f"Invalid DTCG color components: {val}")
        c0, c1, c2 = float(comps[0]), float(comps[1]), float(comps[2])
        alpha = max(0.0, min(1.0, float(val.get("alpha", 1.0))))
        if space == "srgb":
            return max(0.0, min(1.0, c0)), max(0.0, min(1.0, c1)), max(0.0, min(1.0, c2)), alpha
        if space == "oklch":
            r, g, b = _oklch_to_srgb(c0, c1, c2)
            return r, g, b, alpha
        raise ValueError(f"Unsupported DTCG colorSpace: {space}")

    text = str(val).strip()
    m = HEX_RE.match(text)
    if m:
        h = m.group(1)
        if len(h) in {3, 4}:
            h = "".join(ch * 2 for ch in h)
        a = int(h[6:8], 16) / 255.0 if len(h) == 8 else 1.0
        return int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0, a

    m = RGB_RE.match(text)
    if m:
        return (
            max(0.0, min(1.0, float(m.group(1)) / 255.0)),
            max(0.0, min(1.0, float(m.group(2)) / 255.0)),
            max(0.0, min(1.0, float(m.group(3)) / 255.0)),
            _parse_alpha(m.group(4)),
        )

    m = HSL_RE.match(text)
    if m:
        h_raw, s_raw, l_raw = m.group(1), m.group(2), m.group(3)
        h_deg = float(h_raw[:-3]) if h_raw.endswith("deg") else float(h_raw)
        r, g, b = colorsys.hls_to_rgb((h_deg % 360.0) / 360.0, float(l_raw) / 100.0, float(s_raw) / 100.0)
        return max(0.0, min(1.0, r)), max(0.0, min(1.0, g)), max(0.0, min(1.0, b)), _parse_alpha(m.group(4))

    m = OKLCH_RE.match(text)
    if m:
        l_raw, c_raw, h_raw = m.group(1), m.group(2), m.group(3)
        l_val = float(l_raw[:-1]) / 100.0 if l_raw.endswith("%") else float(l_raw)
        h_val = float(h_raw[:-3]) if h_raw.endswith("deg") else float(h_raw)
        r, g, b = _oklch_to_srgb(l_val, float(c_raw), h_val)
        return r, g, b, _parse_alpha(m.group(4))

    raise ValueError(f"Unsupported color format: {val}")


def relative_luminance(rgb: tuple[float, float, float]) -> float:
    """Compute WCAG 2.x relative luminance for opaque sRGB 0..1 triple."""
    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = lin(rgb[0]), lin(rgb[1]), lin(rgb[2])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(fg: Any, bg: Any) -> float:
    """Compute WCAG 2.x contrast ratio between foreground and background (1.0 .. 21.0)."""
    fr, fg_g, fb, fa = parse_color(fg)
    br, bg_g, bb, ba = parse_color(bg)
    if ba < 1.0:
        # Composite translucent background over white canvas when no lower surface is supplied.
        br = (1.0 - ba) * 1.0 + ba * br
        bg_g = (1.0 - ba) * 1.0 + ba * bg_g
        bb = (1.0 - ba) * 1.0 + ba * bb
    if fa < 1.0:
        fr = (1.0 - fa) * br + fa * fr
        fg_g = (1.0 - fa) * bg_g + fa * fg_g
        fb = (1.0 - fa) * bb + fa * fb
    l1 = relative_luminance((fr, fg_g, fb))
    l2 = relative_luminance((br, bg_g, bb))
    lighter, darker = max(l1, l2), min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


def flatten_dtcg_tokens(data: dict[str, Any]) -> tuple[dict[str, dict[str, Any]], list[str]]:
    """Flatten W3C DTCG JSON and resolve {alias.path} references with cycle checks."""
    flat: dict[str, dict[str, Any]] = {}
    errors: list[str] = []

    def walk(node: dict[str, Any], prefix: list[str], inherited_type: str | None) -> None:
        cur_type = node.get("$type", inherited_type)
        if "$value" in node:
            key = ".".join(prefix)
            flat[key] = {"$value": node["$value"], "$type": cur_type}
            return
        for k, v in node.items():
            if k.startswith("$") or not isinstance(v, dict):
                continue
            walk(v, [*prefix, k], cur_type)

    walk(data, [], None)

    def resolve(key: str, stack: set[str]) -> Any:
        val = flat[key]["$value"]
        if isinstance(val, str):
            m = ALIAS_RE.match(val.strip())
            if m:
                target = m.group(1)
                if target in stack:
                    errors.append(f"Circular alias: {key} -> {target}")
                    return val
                if target not in flat:
                    errors.append(f"Broken alias: {key} -> {target}")
                    return val
                return resolve(target, stack | {key})
        return val

    resolved: dict[str, dict[str, Any]] = {}
    for k, meta in flat.items():
        if not meta["$type"]:
            errors.append(f"Missing $type (and no inherited group $type) on token: {k}")
        resolved[k] = {"$type": meta["$type"], "$value": resolve(k, set())}
    return resolved, errors


def parse_css_vars(css_text: str) -> dict[str, str]:
    """Extract and resolve CSS custom properties (--name: value;)."""
    raw = {m.group(1): m.group(2).strip() for m in CSS_VAR_RE.finditer(css_text)}

    def resolve_var(name: str, seen: set[str]) -> str:
        val = raw[name]
        m = VAR_REF_RE.fullmatch(val)
        if m:
            target, fallback = m.group(1), m.group(2)
            if target in seen:
                return val
            if target in raw:
                return resolve_var(target, seen | {name})
            if fallback:
                return fallback.strip()
        return val

    return {k: resolve_var(k, set()) for k in raw}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate DTCG/CSS tokens and compute WCAG contrast.")
    parser.add_argument("--file", type=Path, help="Path to W3C DTCG JSON token file.")
    parser.add_argument("--pairs", type=Path, help="Optional JSON list of {fg, bg, min_ratio} contrast checks.")
    parser.add_argument("--css", type=Path, help="Path to CSS file with custom properties.")
    parser.add_argument("--fg", help="Foreground CSS variable or color literal.")
    parser.add_argument("--bg", help="Background CSS variable or color literal.")
    parser.add_argument("--min-ratio", type=float, default=4.5, help="Minimum required WCAG ratio (default: 4.5).")
    parser.add_argument("--json", action="store_true", help="Emit JSON output (default).")
    args = parser.parse_args(argv)

    if not args.file and not args.css and not (args.fg and args.bg):
        parser.error("Provide --file, --css, or --fg/--bg.")

    exit_code = 0
    results: list[dict[str, Any]] = []
    errors: list[str] = []
    resolved_tokens: dict[str, dict[str, Any]] = {}
    css_vars: dict[str, str] = {}

    if args.file:
        data = json.loads(args.file.read_text(encoding="utf-8"))
        resolved_tokens, dtcg_errors = flatten_dtcg_tokens(data)
        errors.extend(dtcg_errors)

    if args.css:
        css_vars = parse_css_vars(args.css.read_text(encoding="utf-8"))

    def lookup_color(key: str) -> Any:
        if key in resolved_tokens:
            return resolved_tokens[key]["$value"]
        if key in css_vars:
            return css_vars[key]
        if not key.startswith("--") and f"--{key}" in css_vars:
            return css_vars[f"--{key}"]
        return key

    if args.pairs:
        pairs = json.loads(args.pairs.read_text(encoding="utf-8"))
        for pair in pairs:
            fg_key, bg_key = pair["fg"], pair["bg"]
            req = float(pair.get("min_ratio", args.min_ratio))
            ratio = round(contrast_ratio(lookup_color(fg_key), lookup_color(bg_key)), 2)
            passed = ratio >= req
            if not passed:
                exit_code = 1
            results.append({"fg": fg_key, "bg": bg_key, "ratio": ratio, "min_ratio": req, "pass": passed})

    if args.fg and args.bg:
        ratio = round(contrast_ratio(lookup_color(args.fg), lookup_color(args.bg)), 2)
        passed = ratio >= args.min_ratio
        if not passed:
            exit_code = 1
        results.append({"fg": args.fg, "bg": args.bg, "ratio": ratio, "min_ratio": args.min_ratio, "pass": passed})

    if errors:
        exit_code = 1

    print(json.dumps({"token_count": len(resolved_tokens) or len(css_vars), "errors": errors, "contrast_checks": results}, indent=2))
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
