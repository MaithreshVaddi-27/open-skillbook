#!/usr/bin/env python3
"""audit_regex_and_parsing.py: Static auditor for ReDoS regexes, dynamic patterns, and unsafe parsers.

Uses Python AST on .py files and comment-stripped JS/TS checks to catch:
- P0: Dynamic regex compilation (`re.compile(var)`, `new RegExp(var)`) without `re.escape` / escaping
- P0: Nested quantifiers inside regex literals (e.g., `(a+)+`, `([a-z]+)*`, `(a|a?)+`) causing exponential ReDoS
- P0: Unsafe YAML/XML deserialization calls (`yaml.load` without SafeLoader, stdlib XML without DTD/defusedxml guard)
- P1: Multiple greedy `.*` / `.+` wildcards in one regex (quadratic/cubic backtracking risk)
- P1: Regex compilation inside loops (`for` / `while`)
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

RE_FUNCS = {"compile", "match", "fullmatch", "search", "findall", "finditer", "split", "sub", "subn"}
UNSAFE_XML_MODS = {
    "xml.etree.ElementTree",
    "xml.etree.cElementTree",
    "xml.dom.minidom",
    "xml.dom.pulldom",
    "xml.sax",
    "lxml.etree",
}


@dataclass
class RegexParseFinding:
    severity: str
    rule: str
    location: str
    message: str


def _is_quantifier_start(pattern: str, idx: int) -> tuple[bool, int]:
    n = len(pattern)
    if idx >= n:
        return False, idx
    ch = pattern[idx]
    if ch in {"*", "+"}:
        return True, idx + 1
    if ch == "{":
        m = re.match(r"\{\d+,\s*\d*\}", pattern[idx:])
        if m:
            inner = m.group(0)[1:-1]
            lo_s, hi_s = [p.strip() for p in inner.split(",", 1)]
            if hi_s == "" or int(hi_s) > 1 or int(lo_s) > 1:
                return True, idx + len(m.group(0))
    return False, idx


def _group_is_safe_lexer_or_delimited(group_body: str) -> bool:
    """Allow disjoint delimited repetitions like `(?:-[a-z0-9]+)` or `(?:/[^/]+)` or `(?:''|[^'])`."""
    body = group_body
    if body.startswith("?:"):
        body = body[2:]
    if not body:
        return False
    # Disjoint negated-class lexer branch, e.g. `''|[^']` or `""|[^"]`
    if "|" in body and "[^" in body and "+" not in body and "*" not in body:
        return True
    # Single fixed delimiter literal followed by a character class or escaped class (not containing the delimiter)
    delim = body[0]
    if delim in {"-", "/", ":", ",", ".", ";", "=", "&"} and len(body) > 2:
        rest = re.sub(r"[A-Za-z0-9]-[A-Za-z0-9]", "", body[1:])
        if delim not in rest and ("[" in body[1:] or "\\" in body[1:]):
            return True
    return False


def _has_nested_quantifier(pattern: str) -> bool:
    """Detect groups containing a quantifier or ambiguous alternation followed by an outer quantifier."""
    if not pattern or len(pattern) > 2000:
        return False
    i = 0
    n = len(pattern)
    in_char_class = False
    # Each stack item: [start_idx, has_quantifier, has_alt, is_lookaround]
    stack: list[list[object]] = []

    while i < n:
        ch = pattern[i]
        if ch == "\\":
            i += 2
            continue
        if in_char_class:
            if ch == "]":
                in_char_class = False
            i += 1
            continue
        if ch == "[":
            in_char_class = True
            i += 1
            continue
        if ch == "(":
            is_la = (
                pattern.startswith("(?=", i)
                or pattern.startswith("(?!", i)
                or pattern.startswith("(?<=", i)
                or pattern.startswith("(?<!", i)
            )
            stack.append([i + 1, False, False, is_la])
            i += 1
            continue
        if ch == ")":
            if stack:
                start_idx, has_q, has_alt, is_la = stack.pop()
                body = pattern[int(start_idx) : i]  # type: ignore[arg-type]
                i += 1
                outer_q, next_i = _is_quantifier_start(pattern, i)
                if outer_q and not is_la:
                    if (has_q or has_alt) and not _group_is_safe_lexer_or_delimited(body):
                        return True
                if stack and (outer_q or has_q):
                    stack[-1][1] = True
                i = next_i if outer_q else i
                continue
            i += 1
            continue

        if stack:
            if ch in {"*", "+"}:
                stack[-1][1] = True
            elif ch == "{":
                is_q, _ = _is_quantifier_start(pattern, i)
                if is_q:
                    stack[-1][1] = True
            elif ch == "|":
                stack[-1][2] = True
        i += 1
    return False


def _has_multi_wildcards(pattern: str) -> bool:
    """Detect multiple greedy .* or .+ wildcards outside character classes."""
    if not pattern:
        return False
    cleaned: list[str] = []
    i = 0
    in_cc = False
    n = len(pattern)
    while i < n:
        ch = pattern[i]
        if ch == "\\":
            i += 2
            continue
        if in_cc:
            if ch == "]":
                in_cc = False
            i += 1
            continue
        if ch == "[":
            in_cc = True
            i += 1
            continue
        cleaned.append(ch)
        i += 1
    body = "".join(cleaned)
    greedy_count = len(re.findall(r"\.[*+](?!\?)", body))
    anchored = body.startswith("^") and body.endswith("$")
    return greedy_count >= 3 or (greedy_count >= 2 and anchored)


def _extract_str_literal(node: ast.AST) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def _is_escaped_regex_expr(node: ast.AST) -> bool:
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
        return node.func.attr == "escape"
    if isinstance(node, ast.JoinedStr):
        fvals = [v.value for v in node.values if isinstance(v, ast.FormattedValue)]
        return bool(fvals) and all(
            _is_escaped_regex_expr(fv) or (isinstance(fv, ast.Name) and fv.id.isupper())
            for fv in fvals
        )
    return False


def _uses_only_constants_or_safe_loop_vars(node: ast.AST, safe_names: set[str]) -> bool:
    """Return True if an f-string/concat regex only interpolates UPPER_CASE constants or fixed-literal loop vars."""
    for child in ast.walk(node):
        if isinstance(child, ast.Name):
            if not child.id.isupper() and child.id not in safe_names:
                return False
        elif isinstance(child, (ast.Attribute, ast.Subscript)):
            return False
    return True


def _check_pattern_str(pattern: str, location: str, findings: list[RegexParseFinding]) -> None:
    if _has_nested_quantifier(pattern):
        findings.append(
            RegexParseFinding(
                "P0",
                "nested-quantifier-redos",
                location,
                "Regex contains nested quantifiers or repeating alternation; rewrite to disjoint classes or linear engine.",
            )
        )
    elif _has_multi_wildcards(pattern):
        findings.append(
            RegexParseFinding(
                "P1",
                "multi-wildcard-backtracking",
                location,
                "Regex uses multiple greedy `.*`/`.+` wildcards risking O(n^2) backtracking; use negated classes or string splits.",
            )
        )


def scan_python(path: Path, rel: str) -> list[RegexParseFinding]:
    findings: list[RegexParseFinding] = []
    source = path.read_text(encoding="utf-8", errors="replace")
    try:
        tree = ast.parse(source, filename=rel)
    except SyntaxError:
        return findings

    xml_aliases: set[str] = set()
    yaml_aliases: set[str] = set()
    re_aliases: set[str] = set()

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                as_name = alias.asname or alias.name.split(".")[-1]
                if alias.name == "re":
                    re_aliases.add(as_name)
                if alias.name == "yaml":
                    yaml_aliases.add(as_name)
                if alias.name in UNSAFE_XML_MODS:
                    xml_aliases.add(as_name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            if node.module in UNSAFE_XML_MODS:
                for alias in node.names:
                    xml_aliases.add(alias.asname or alias.name)
            elif node.module == "yaml":
                for alias in node.names:
                    if alias.name == "load":
                        yaml_aliases.add(alias.asname or alias.name)

    class Visitor(ast.NodeVisitor):
        def __init__(self) -> None:
            self.loop_depth = 0
            self.fn_node: ast.AST | None = None
            self.module_upper_consts: set[str] = set()
            self.literal_loop_vars: set[str] = set()

        def _track_fn(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
            prev = self.fn_node
            self.fn_node = node
            self.generic_visit(node)
            self.fn_node = prev

        def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
            self._track_fn(node)

        def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
            self._track_fn(node)

        def visit_Assign(self, node: ast.Assign) -> None:
            if self.loop_depth == 0:
                for tgt in node.targets:
                    if isinstance(tgt, ast.Name) and tgt.id.isupper() and _extract_str_literal(node.value) is not None:
                        self.module_upper_consts.add(tgt.id)
            self.generic_visit(node)

        def visit_For(self, node: ast.For) -> None:
            added: list[str] = []
            if isinstance(node.target, ast.Name) and isinstance(node.iter, (ast.Tuple, ast.List, ast.Set)):
                if all(isinstance(el, ast.Constant) and isinstance(el.value, str) for el in node.iter.elts):
                    self.literal_loop_vars.add(node.target.id)
                    added.append(node.target.id)
            self.loop_depth += 1
            self.generic_visit(node)
            self.loop_depth -= 1
            for name in added:
                self.literal_loop_vars.discard(name)

        def visit_AsyncFor(self, node: ast.AsyncFor) -> None:
            self.loop_depth += 1
            self.generic_visit(node)
            self.loop_depth -= 1

        def visit_While(self, node: ast.While) -> None:
            self.loop_depth += 1
            self.generic_visit(node)
            self.loop_depth -= 1

        def _fn_has_dtd_guard(self) -> bool:
            if self.fn_node is None or not hasattr(ast, "get_source_segment"):
                return False
            seg = ast.get_source_segment(source, self.fn_node) or ""
            return "<!DOCTYPE" in seg.upper() and "<!ENTITY" in seg.upper()

        def visit_Call(self, node: ast.Call) -> None:
            loc = f"{rel}:{node.lineno}"
            # 1. `re.*` calls
            if (
                isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id in re_aliases
                and node.func.attr in RE_FUNCS
            ):
                if node.func.attr == "compile" and self.loop_depth > 0:
                    findings.append(
                        RegexParseFinding(
                            "P1",
                            "regex-compiled-inside-loop",
                            loc,
                            "re.compile() inside loop; hoist pattern compilation to module scope.",
                        )
                    )
                if node.args:
                    pat_arg = node.args[0]
                    lit = _extract_str_literal(pat_arg)
                    if lit is not None:
                        _check_pattern_str(lit, loc, findings)
                    elif isinstance(pat_arg, ast.Name) and pat_arg.id in self.module_upper_consts:
                        pass
                    elif not _is_escaped_regex_expr(pat_arg) and not _uses_only_constants_or_safe_loop_vars(
                        pat_arg, self.module_upper_consts | self.literal_loop_vars
                    ):
                        if node.func.attr in {"compile", "match", "fullmatch", "search", "findall"}:
                            findings.append(
                                RegexParseFinding(
                                    "P0",
                                    "dynamic-regex-without-escape",
                                    loc,
                                    "Dynamic pattern passed to re.* without re.escape(); risks ReDoS pattern injection.",
                                )
                            )

            # 2. `yaml.load(...)` without SafeLoader
            if isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name):
                if node.func.value.id in yaml_aliases and node.func.attr == "load":
                    has_safe_loader = any(
                        kw.arg == "Loader"
                        and (
                            (isinstance(kw.value, ast.Attribute) and "Safe" in kw.value.attr)
                            or (isinstance(kw.value, ast.Name) and "Safe" in kw.value.id)
                        )
                        for kw in node.keywords
                    )
                    if not has_safe_loader:
                        findings.append(
                            RegexParseFinding(
                                "P0",
                                "unsafe-yaml-load",
                                loc,
                                "yaml.load() without SafeLoader executes arbitrary YAML tags; use yaml.safe_load().",
                            )
                        )

            # 3. Unsafe stdlib XML parsing without explicit DTD/ENTITY rejection
            if not self._fn_has_dtd_guard():
                if isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name):
                    if node.func.value.id in xml_aliases and node.func.attr in {"fromstring", "parse", "parseString"}:
                        findings.append(
                            RegexParseFinding(
                                "P0",
                                "unsafe-xml-entity-parser",
                                loc,
                                f"{node.func.value.id}.{node.func.attr}() is vulnerable to XML entity expansion/XXE; use defusedxml.",
                            )
                        )
                elif isinstance(node.func, ast.Name) and node.func.id in xml_aliases and node.func.id in {"fromstring", "parse", "parseString"}:
                    findings.append(
                        RegexParseFinding(
                            "P0",
                            "unsafe-xml-entity-parser",
                            loc,
                            f"{node.func.id}() from stdlib XML module risks entity expansion/XXE; use defusedxml.",
                        )
                    )

            self.generic_visit(node)

    Visitor().visit(tree)
    return findings


def _strip_js_comments(source: str) -> str:
    source = re.sub(r"/\*[\s\S]*?\*/", lambda m: "\n" * m.group(0).count("\n"), source)
    return re.sub(r"(?m)(^|[^:\\])//.*$", r"\1", source)


def scan_js(path: Path, rel: str) -> list[RegexParseFinding]:
    findings: list[RegexParseFinding] = []
    lines = _strip_js_comments(path.read_text(encoding="utf-8", errors="replace")).splitlines()
    for idx, line in enumerate(lines, 1):
        loc = f"{rel}:{idx}"
        for m in re.finditer(r"\bnew\s+RegExp\s*\(\s*([^,\)\n]+)", line):
            arg = m.group(1).strip()
            if (arg.startswith('"') and arg.endswith('"')) or (arg.startswith("'") and arg.endswith("'")):
                _check_pattern_str(arg[1:-1], loc, findings)
            elif "escape" not in arg.lower():
                findings.append(
                    RegexParseFinding(
                        "P0",
                        "dynamic-regex-without-escape",
                        loc,
                        "Dynamic new RegExp(...) without escaping risks ReDoS injection; escape or use .includes().",
                    )
                )

        for m in re.finditer(r"(?:[=(,:\[]|\breturn\b)\s*/([^/\n]+(?:/[^/\n]+)*)/[gimsuyd]*", line):
            pat = m.group(1)
            if not pat.startswith("/"):
                _check_pattern_str(pat, loc, findings)
    return findings


def scan_target(target: Path) -> list[RegexParseFinding]:
    files = [target] if target.is_file() else _walk_files(target, SKIP_DIRS)
    findings: list[RegexParseFinding] = []
    for p in files:
        if p.is_dir() or p.is_symlink() or any(part in SKIP_DIRS for part in p.parts):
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
    ap = argparse.ArgumentParser(description="Audit regex patterns and parsers for ReDoS and unsafe deserialization.")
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
        print(f"Regex & Parsing Audit: {len(findings)} finding(s)")
    return 1 if blocking else 0


if __name__ == "__main__":
    sys.exit(main())
