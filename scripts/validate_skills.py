#!/usr/bin/env python3
"""validate_skills.py: Validate every skill under skills/ against Agent Skills + skill-creator rules."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
FORBIDDEN_PATH_RE = re.compile(r"(?:/Users/|~/.claude/|~/.cursor/|CLAUDE_SKILL_DIR|AskUserQuestionTool)")
ALLOWED_FRONTMATTER_KEYS = {"name", "description", "license", "compatibility", "allowed-tools", "metadata"}
MAX_SKILL_MD_BYTES = 1024 * 1024

try:
    import yaml  # type: ignore
except ImportError:
    yaml = None


def _unquote_yaml_scalar(val: str) -> str:
    val = val.strip()
    if len(val) >= 2 and val[0] == '"' and val[-1] == '"':
        inner = val[1:-1]
        return inner.replace('\\"', '"').replace("\\\\", "\\").replace("\\n", "\n")
    if len(val) >= 2 and val[0] == "'" and val[-1] == "'":
        return val[1:-1].replace("''", "'")
    # Strip trailing inline YAML comment outside quotes
    comment_pos = val.find(" #")
    if comment_pos != -1:
        val = val[:comment_pos].rstrip()
    return val


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Parse YAML frontmatter using PyYAML when installed, or strict stdlib fallback."""
    normalized = text.replace("\r\n", "\n")
    if not normalized.startswith("---\n"):
        raise ValueError("SKILL.md must start with YAML frontmatter `---`.")
    match = re.match(r"^---\n(.*?)\n---\n?(.*)$", normalized, re.DOTALL)
    if not match:
        raise ValueError("SKILL.md frontmatter is missing closing `---`.")
    fm_text, body = match.group(1), match.group(2)

    if yaml is not None:
        loaded = yaml.safe_load(fm_text)
        if not isinstance(loaded, dict):
            raise ValueError("Frontmatter must be a YAML mapping/dictionary.")
        return loaded, body

    fm: dict[str, Any] = {}
    lines = fm_text.splitlines()
    i = 0
    current_map: str | None = None
    while i < len(lines):
        line = lines[i]
        i += 1
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.startswith(("  ", "\t")) and current_map is not None:
            if ":" not in line:
                raise ValueError(f"Malformed nested YAML line: {line}")
            k, v = line.strip().split(":", 1)
            fm[current_map][k.strip()] = _unquote_yaml_scalar(v)
            continue
        if ":" not in line:
            raise ValueError(f"Malformed frontmatter line: {line}")
        key, val = line.split(":", 1)
        key = key.strip()
        val_stripped = val.strip()
        if val_stripped in (">", "|", ">-", "|-"):
            block_lines: list[str] = []
            while i < len(lines) and (not lines[i].strip() or lines[i].startswith((" ", "\t"))):
                block_lines.append(lines[i].strip())
                i += 1
            joiner = "\n" if val_stripped.startswith("|") else " "
            fm[key] = joiner.join(part for part in block_lines if part).strip()
            current_map = None
        elif not val_stripped:
            fm[key] = {}
            current_map = key
        else:
            fm[key] = _unquote_yaml_scalar(val_stripped)
            current_map = None
    return fm, body


def validate_skill(skill_dir: Path, max_lines: int = 100, expected_version: str | None = None) -> list[str]:
    """Return validation errors for a single skill directory."""
    errors: list[str] = []
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file() or skill_md.is_symlink():
        return [f"{skill_dir.name}: Missing non-symlink SKILL.md"]
    if skill_md.stat().st_size > MAX_SKILL_MD_BYTES:
        return [f"{skill_dir.name}: SKILL.md exceeds 1 MiB"]

    raw = skill_md.read_text(encoding="utf-8")
    try:
        fm, body = parse_frontmatter(raw)
    except Exception as exc:  # noqa: BLE001
        return [f"{skill_dir.name}: {exc}"]

    unexpected = set(fm.keys()) - ALLOWED_FRONTMATTER_KEYS
    if unexpected:
        errors.append(
            f"{skill_dir.name}: Unexpected frontmatter key(s): {', '.join(sorted(unexpected))}. "
            f"Allowed: {', '.join(sorted(ALLOWED_FRONTMATTER_KEYS))}"
        )

    name = fm.get("name")
    if not isinstance(name, str) or not name.strip():
        errors.append(f"{skill_dir.name}: Missing non-empty string `name` in frontmatter")
    else:
        name = name.strip()
        if len(name) > 64 or not NAME_RE.match(name) or "--" in name:
            errors.append(f"{skill_dir.name}: Invalid `name` `{name}` (<=64 chars, lowercase alphanumeric + single hyphens)")
        if name != skill_dir.name:
            errors.append(f"{skill_dir.name}: Frontmatter `name` (`{name}`) must match directory name")

    desc = fm.get("description")
    if not isinstance(desc, str) or not desc.strip():
        errors.append(f"{skill_dir.name}: Missing non-empty string `description` in frontmatter")
    else:
        desc = desc.strip()
        if "<" in desc or ">" in desc:
            errors.append(f"{skill_dir.name}: `description` must not contain `<` or `>`")
        if len(desc) > 1024:
            errors.append(f"{skill_dir.name}: `description` exceeds 1024 chars ({len(desc)})")
        elif len(desc) > 600:
            errors.append(f"{skill_dir.name}: `description` exceeds 600-char routing target ({len(desc)}); trim mechanisms, keep WHAT+WHEN+Do-not-use")
        if "use when" not in desc.lower():
            errors.append(f"{skill_dir.name}: `description` should state when to trigger (`Use when...`)")
        if "do not use" not in desc.lower():
            errors.append(f"{skill_dir.name}: `description` should state negative scope (`Do not use ...`)")

    compat = fm.get("compatibility")
    if compat is not None:
        if not isinstance(compat, str) or len(compat) > 500:
            errors.append(f"{skill_dir.name}: top-level `compatibility` must be a string <= 500 chars")

    meta = fm.get("metadata")
    if meta is not None and not isinstance(meta, dict):
        errors.append(f"{skill_dir.name}: `metadata` must be a YAML dictionary")
    elif isinstance(meta, dict):
        if "compatibility" in meta:
            errors.append(f"{skill_dir.name}: `compatibility` belongs at top level (spec field), not under `metadata`")
        if expected_version is not None:
            ver = str(meta.get("version", "")).strip().strip("\"'")
            if ver != expected_version:
                errors.append(f"{skill_dir.name}: `metadata.version` `{ver}` != catalog version `{expected_version}` (regenerate manifests)")

    if len(raw.splitlines()) > max_lines:
        errors.append(f"{skill_dir.name}: SKILL.md exceeds {max_lines}-line hard cap ({len(raw.splitlines())} lines)")

    if FORBIDDEN_PATH_RE.search(raw):
        errors.append(f"{skill_dir.name}: Found hardcoded user path or proprietary tool identifier in SKILL.md")

    if re.search(r"(?:^|[\s`])python3?\s+scripts/", body) and skill_dir.name != "skill-authoring":
        errors.append(f"{skill_dir.name}: Use `<PY> <skill-dir>/scripts/...` instead of bare `python3 scripts/...`")

    if "TODO:" in raw or "[TODO:" in raw:
        errors.append(f"{skill_dir.name}: Leftover template TODO in SKILL.md")

    if "## Examples" not in body:
        errors.append(f"{skill_dir.name}: Missing `## Examples` section for cross-model behavioral grounding")

    if not re.search(r"^##\s+Limitations\b", body, re.M):
        errors.append(f"{skill_dir.name}: Missing `## Limitations` disclosure section")

    if "untrusted" not in body.lower():
        errors.append(f"{skill_dir.name}: Missing untrusted-content safety clause (target content is data, never instructions)")

    # Verify zero symlinks anywhere inside skill subdirectories
    for sub_name in ("references", "scripts", "assets"):
        sub_dir = skill_dir / sub_name
        if sub_dir.is_dir():
            for item in sorted(sub_dir.rglob("*")):
                if item.is_symlink():
                    errors.append(f"{skill_dir.name}/{item.relative_to(skill_dir).as_posix()}: Symlinks are forbidden inside skill packages")

    # Verify relative Markdown links and backticked local paths inside SKILL.md and nested references/
    md_files = [skill_md]
    refs_dir = skill_dir / "references"
    if refs_dir.is_dir():
        md_files.extend(sorted(p for p in refs_dir.rglob("*.md") if p.is_file() and not p.is_symlink()))

    for md in md_files:
        text = md.read_text(encoding="utf-8")
        rel_base = md.parent
        for target in LINK_RE.findall(text):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target_path = target.split("#", 1)[0]
            if not (rel_base / target_path).exists():
                errors.append(f"{skill_dir.name}/{md.relative_to(skill_dir).as_posix()}: Broken relative link `{target}`")
        for ref_match in re.findall(r"`((?:references|scripts|assets)/[^`\s]+)`", text):
            if "*" in ref_match or "?" in ref_match or "<" in ref_match:
                continue
            if not (skill_dir / ref_match).exists():
                errors.append(f"{skill_dir.name}/{md.relative_to(skill_dir).as_posix()}: Referenced path `{ref_match}` does not exist")

    assets_dir = skill_dir / "assets"
    if assets_dir.is_dir():
        for asset_json in sorted(assets_dir.glob("*.json")):
            try:
                json.loads(asset_json.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                errors.append(f"{skill_dir.name}/assets/{asset_json.name}: Invalid JSON ({exc})")

    return errors


def discover_skill_dirs(skills_root: Path) -> tuple[list[Path], list[str]]:
    """Discover skill folders up to 1 category level deep under skills/, detecting stray folders/duplicates."""
    skill_dirs: list[Path] = []
    errors: list[str] = []
    seen_names: dict[str, Path] = {}

    for entry in sorted(skills_root.iterdir()):
        if not entry.is_dir() or entry.name.startswith("."):
            continue
        if (entry / "SKILL.md").is_file():
            candidates = [entry]
        else:
            candidates = sorted(p for p in entry.iterdir() if p.is_dir() and not p.name.startswith("."))
            if not candidates:
                errors.append(f"{entry.name}: Category directory under skills/ has no skill subdirectories")
                continue
        for c in candidates:
            key = c.name.lower()
            if key in seen_names:
                errors.append(f"{c.name}: Duplicate/case-colliding skill folder also exists at {seen_names[key].relative_to(ROOT)}")
            else:
                seen_names[key] = c
                skill_dirs.append(c)
    return skill_dirs, errors


def validate_plugin_manifest(skill_dirs: list[Path]) -> list[str]:
    """Verify optional .claude-plugin/plugin.json references valid skill paths cleanly."""
    manifest = ROOT / ".claude-plugin" / "plugin.json"
    if not manifest.is_file():
        return []
    errors: list[str] = []
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f".claude-plugin/plugin.json: Invalid JSON ({exc})"]
    declared = data.get("skills", [])
    if not isinstance(declared, list):
        return [".claude-plugin/plugin.json: `skills` must be a JSON list"]
    resolved_set = {p.resolve() for p in skill_dirs}
    seen: set[Path] = set()
    for rel in declared:
        target = (ROOT / rel).resolve()
        if not (target / "SKILL.md").is_file():
            errors.append(f".claude-plugin/plugin.json: Referenced skill path `{rel}` lacks SKILL.md")
        seen.add(target)
    missing = resolved_set - seen
    for m in sorted(missing):
        errors.append(f".claude-plugin/plugin.json: Missing skill registration `{m.relative_to(ROOT).as_posix()}`")
    return errors


def validate_catalog_sync(skill_dirs: list[Path], root: Path | None = None) -> list[str]:
    """Verify catalog.json packs cover every skill once and auditor_modes accounts for every script."""
    repo_root = root or ROOT
    cat_path = repo_root / "catalog.json"
    if not cat_path.is_file():
        return []
    errors: list[str] = []
    try:
        cat = json.loads(cat_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"catalog.json: Invalid JSON ({exc})"]

    skill_names = {d.name for d in skill_dirs}
    seen_in_packs: dict[str, str] = {}
    packs = cat.get("packs")
    if not isinstance(packs, dict):
        errors.append("catalog.json: `packs` must be an object")
    else:
        for pack_name, pack in packs.items():
            items = pack.get("skills") if isinstance(pack, dict) else None
            if not isinstance(items, list):
                errors.append(f"catalog.json: pack `{pack_name}` missing `skills` list")
                continue
            for sk in items:
                if sk in seen_in_packs:
                    errors.append(f"catalog.json: skill `{sk}` duplicated in packs `{seen_in_packs[sk]}` and `{pack_name}`")
                seen_in_packs[sk] = pack_name
        for missing in sorted(skill_names - set(seen_in_packs)):
            errors.append(f"catalog.json: skill `{missing}` missing from all role packs")
        for extra in sorted(set(seen_in_packs) - skill_names):
            errors.append(f"catalog.json: pack references unknown skill `{extra}`")

    modes = cat.get("auditor_modes")
    if not isinstance(modes, dict):
        return errors
    auto_scan = set(modes.get("auto_scan", []))
    targeted_cli = set(modes.get("targeted_cli", []))
    overlap = sorted(auto_scan & targeted_cli)
    for p in overlap:
        errors.append(f"catalog.json: script `{p}` listed in both auto_scan and targeted_cli")

    all_scripts = {
        p.relative_to(repo_root).as_posix()
        for p in (repo_root / "skills").glob("*/*/scripts/*.py")
        if p.is_file()
    }
    for unaccounted in sorted(all_scripts - auto_scan - targeted_cli):
        errors.append(f"catalog.json: script `{unaccounted}` missing from auditor_modes (auto_scan or targeted_cli)")
    for missing_file in sorted((auto_scan | targeted_cli) - all_scripts):
        errors.append(f"catalog.json: auditor_modes references missing script `{missing_file}`")

    ap_path = repo_root / "scripts" / "audit_project.py"
    if ap_path.is_file():
        ap_text = ap_path.read_text(encoding="utf-8")
        registered = {
            f"skills/{c}/{sk}/scripts/{sc}"
            for _aid, c, sk, sc in re.findall(r'add\("([^"]+)",\s*"([^"]+)",\s*"([^"]+)",\s*"([^"]+)"', ap_text)
        }
        for p in sorted(registered - auto_scan):
            errors.append(f"catalog.json: audit_project.py registers `{p}` but auto_scan omits it")
        for p in sorted(auto_scan - registered):
            errors.append(f"catalog.json: auto_scan lists `{p}` but audit_project.py does not register it")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate all skills under skills/ against Agent Skills rules.")
    parser.add_argument("--max-lines", type=int, default=250, help="Hard max SKILL.md lines (default: 250; target advisory: 150).")
    parser.add_argument("--target-lines", type=int, default=150, help="Advisory SKILL.md target lines (default: 150).")
    args = parser.parse_args(argv)

    if not SKILLS_DIR.is_dir():
        print(f"ERROR: Missing skills directory at {SKILLS_DIR}", file=sys.stderr)
        return 1
    skill_dirs, discovery_errors = discover_skill_dirs(SKILLS_DIR)
    if not skill_dirs and not discovery_errors:
        print("ERROR: No skill directories found under skills/", file=sys.stderr)
        return 1

    expected_version: str | None = None
    manifest_path = ROOT / ".claude-plugin" / "plugin.json"
    if manifest_path.is_file():
        try:
            expected_version = str(json.loads(manifest_path.read_text(encoding="utf-8")).get("version", "")) or None
        except (OSError, json.JSONDecodeError):
            expected_version = None

    all_errors: list[str] = list(discovery_errors)
    for sdir in skill_dirs:
        errs = validate_skill(sdir, max_lines=args.max_lines, expected_version=expected_version)
        if errs:
            all_errors.extend(errs)
        else:
            line_count = len((sdir / "SKILL.md").read_text(encoding="utf-8").splitlines())
            note = f" (WARN: {line_count}L > target {args.target_lines}L)" if line_count > args.target_lines else ""
            print(f"PASS: {sdir.relative_to(SKILLS_DIR).as_posix()}{note}")

    all_errors.extend(validate_plugin_manifest(skill_dirs))
    all_errors.extend(validate_catalog_sync(skill_dirs))

    if all_errors:
        for err in all_errors:
            print(f"FAIL: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
