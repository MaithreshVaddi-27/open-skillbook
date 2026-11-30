#!/usr/bin/env python3
"""validate_skills.py: Validate every skill under skills/ against the Agent Skills standard."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
FORBIDDEN_PATH_RE = re.compile(r"(?:/Users/|~/.claude/|~/.cursor/|AskUserQuestionTool)")


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Parse minimal YAML frontmatter without external dependencies."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("SKILL.md must start with YAML frontmatter `---`.")
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        raise ValueError("SKILL.md frontmatter is missing closing `---`.")

    fm: dict[str, str] = {}
    for line in lines[1:end_idx]:
        if not line.strip() or line.lstrip().startswith("#") or line.startswith((" ", "\t")):
            continue
        if ":" not in line:
            raise ValueError(f"Malformed frontmatter line: {line}")
        key, val = line.split(":", 1)
        fm[key.strip()] = val.strip().strip("\"'")
    body = "\n".join(lines[end_idx + 1 :])
    return fm, body


def validate_skill(skill_dir: Path) -> list[str]:
    """Return a list of validation errors for a single skill directory."""
    errors: list[str] = []
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        return [f"{skill_dir.name}: Missing required SKILL.md"]

    raw = skill_md.read_text(encoding="utf-8")
    try:
        fm, body = parse_frontmatter(raw)
    except ValueError as exc:
        return [f"{skill_dir.name}: {exc}"]

    name = fm.get("name", "")
    desc = fm.get("description", "")
    if not name:
        errors.append(f"{skill_dir.name}: Missing `name` in frontmatter")
    else:
        if len(name) > 64 or not NAME_RE.match(name):
            errors.append(f"{skill_dir.name}: Invalid `name` `{name}` (must be <=64 chars, lowercase alphanumeric + single hyphens)")
        if name != skill_dir.name:
            errors.append(f"{skill_dir.name}: Frontmatter `name` (`{name}`) must match directory name")

    if not desc:
        errors.append(f"{skill_dir.name}: Missing `description` in frontmatter")
    elif len(desc) > 1024:
        errors.append(f"{skill_dir.name}: `description` exceeds 1024 chars ({len(desc)})")
    elif "use when" not in desc.lower():
        errors.append(f"{skill_dir.name}: `description` should state when to trigger (`Use when...`)")

    compat = fm.get("compatibility", "")
    if compat and len(compat) > 500:
        errors.append(f"{skill_dir.name}: `compatibility` exceeds 500 chars ({len(compat)})")

    if len(raw.splitlines()) > 500:
        errors.append(f"{skill_dir.name}: SKILL.md exceeds 500-line progressive disclosure guideline ({len(raw.splitlines())} lines)")

    if FORBIDDEN_PATH_RE.search(raw):
        errors.append(f"{skill_dir.name}: Found hardcoded user path or proprietary tool identifier in SKILL.md")

    # Verify relative Markdown links and backticked local paths inside SKILL.md
    for target in LINK_RE.findall(body):
        if target.startswith(("http://", "https://", "#")):
            continue
        if not (skill_dir / target.split("#", 1)[0]).exists():
            errors.append(f"{skill_dir.name}: Broken relative link `{target}`")

    for ref_match in re.findall(r"`((?:references|scripts|assets)/[^`\s]+)`", body):
        if "*" in ref_match or "?" in ref_match:
            continue
        if not (skill_dir / ref_match).exists():
            errors.append(f"{skill_dir.name}: Referenced path `{ref_match}` does not exist")

    return errors


def main() -> int:
    if not SKILLS_DIR.is_dir():
        print(f"ERROR: Missing skills directory at {SKILLS_DIR}", file=sys.stderr)
        return 1
    skill_dirs = sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir())
    if not skill_dirs:
        print("ERROR: No skill directories found under skills/", file=sys.stderr)
        return 1

    all_errors: list[str] = []
    for sdir in skill_dirs:
        errs = validate_skill(sdir)
        if errs:
            all_errors.extend(errs)
        else:
            print(f"PASS: {sdir.name}")

    if all_errors:
        for err in all_errors:
            print(f"FAIL: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
