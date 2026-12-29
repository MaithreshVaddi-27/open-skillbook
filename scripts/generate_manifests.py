#!/usr/bin/env python3
"""generate_manifests.py: Regenerate distribution manifests from the skills tree.

Single source of truth = skills/<category>/<skill>/SKILL.md files + the catalog
version in .claude-plugin/plugin.json. Run after adding/removing/renaming a skill
or bumping the catalog version:

  python3 scripts/generate_manifests.py           # rewrite manifests + per-skill versions
  python3 scripts/generate_manifests.py --check   # fail if on-disk manifests drift

Generates:
- .claude-plugin/plugin.json (Claude Code plugin skill list, catalog version)
- skills/<category>/<skill>/agents/openai.yaml (Codex/ChatGPT interface metadata)
- docs/CATALOG.md (generated discovery catalog with role packs, script modes, depths, and tasks)
- per-skill metadata.version in SKILL.md frontmatter (set to the catalog version)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"
PLUGIN_PATH = ROOT / ".claude-plugin" / "plugin.json"
CATALOG_JSON_PATH = ROOT / "catalog.json"
CATALOG_DOC_PATH = ROOT / "docs" / "CATALOG.md"
CATEGORY_ORDER = ["ui-ux", "web", "rag", "backend", "security", "engineering"]
FRONTMATTER_RE = re.compile(r"^(---\n)(.*?)(\n---\n?)", re.DOTALL)

if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))
from validate_skills import parse_frontmatter  # noqa: E402


def discover_skills() -> list[tuple[str, Path]]:
    skills: list[tuple[str, Path]] = []
    present_cats = sorted(p.name for p in SKILLS_DIR.iterdir() if p.is_dir() and not p.name.startswith("."))
    ordered_cats = [c for c in CATEGORY_ORDER if c in present_cats] + [c for c in present_cats if c not in CATEGORY_ORDER]
    for cat in ordered_cats:
        cat_dir = SKILLS_DIR / cat
        for skill_md in sorted(cat_dir.glob("*/SKILL.md")):
            skills.append((cat, skill_md.parent))
    return skills


def skill_description(skill_dir: Path) -> str:
    text = skill_dir.joinpath("SKILL.md").read_text(encoding="utf-8")
    try:
        fm, _ = parse_frontmatter(text)
    except Exception:  # noqa: BLE001
        return ""
    desc = fm.get("description")
    return " ".join(desc.split()) if isinstance(desc, str) else ""


def display_name(skill_name: str) -> str:
    return " ".join(part.capitalize() for part in skill_name.split("-"))


def short_description(description: str) -> str:
    first = description.split(". ", 1)[0].rstrip(".")
    return (first[:117] + "...") if len(first) > 120 else first


def openai_yaml(skill_dir: Path) -> str:
    desc = skill_description(skill_dir)
    return (
        "interface:\n"
        f"  display_name: {json.dumps(display_name(skill_dir.name), ensure_ascii=False)}\n"
        f"  short_description: {json.dumps(short_description(desc), ensure_ascii=False)}\n"
    )


def plugin_manifest(version: str, plugin: dict, skills: list[tuple[str, Path]]) -> dict:
    return {
        "$schema": plugin.get("$schema", "https://anthropic.com/claude-code/plugin.schema.json"),
        "name": plugin.get("name", "open-skillbook"),
        "version": version,
        "description": plugin.get("description", ""),
        "author": plugin.get("author", {}),
        "repository": plugin.get("repository", ""),
        "license": plugin.get("license", "MIT"),
        "skills": [f"./skills/{cat}/{d.name}" for cat, d in skills],
    }


def set_skill_version(skill_dir: Path, version: str) -> bool:
    """Rewrite metadata.version strictly inside YAML frontmatter; return True if changed."""
    path = skill_dir / "SKILL.md"
    raw = path.read_text(encoding="utf-8")
    normalized = raw.replace("\r\n", "\n")
    fm_match = FRONTMATTER_RE.match(normalized)
    if not fm_match:
        raise ValueError(f"{path}: missing YAML frontmatter")
    open_d, fm_body, close_d = fm_match.groups()
    new_fm, count = re.subn(
        r'^(\s*version:\s*)"[^"]*"',
        rf'\g<1>"{version}"',
        fm_body,
        count=1,
        flags=re.MULTILINE,
    )
    if count == 0:
        raise ValueError(f"{path}: no metadata.version line in frontmatter to update")
    new_text = open_d + new_fm + close_d + normalized[fm_match.end():]
    if new_text != normalized:
        path.write_text(new_text, encoding="utf-8")
        return True
    return False


def render_catalog_doc(version: str, skills: list[tuple[str, Path]]) -> str:
    """Render docs/CATALOG.md from SKILL.md frontmatter, catalog.json, and evals/tasks/."""
    cat_data = json.loads(CATALOG_JSON_PATH.read_text(encoding="utf-8")) if CATALOG_JSON_PATH.is_file() else {}
    packs: dict = cat_data.get("packs", {})
    modes: dict = cat_data.get("auditor_modes", {})
    auto_scan = set(modes.get("auto_scan", []))
    targeted_cli = set(modes.get("targeted_cli", []))

    skill_to_pack: dict[str, str] = {}
    for pname, pinfo in packs.items():
        for sname in pinfo.get("skills", []):
            skill_to_pack[sname] = pname

    tasks_by_skill: dict[str, list[str]] = {}
    tasks_dir = ROOT / "evals" / "tasks"
    if tasks_dir.is_dir():
        for tj in sorted(tasks_dir.glob("*/*/task.json")):
            meta = json.loads(tj.read_text(encoding="utf-8"))
            sk = meta.get("skill") or tj.parent.parent.name
            tasks_by_skill.setdefault(sk, []).append(meta.get("id", tj.parent.name))

    rows: list[str] = []
    desc_total = 0
    auto_count = 0
    targeted_count = 0
    manual_count = 0
    for cat, sdir in skills:
        desc = skill_description(sdir)
        desc_total += len(desc)
        scripts = sorted(p.relative_to(ROOT).as_posix() for p in (sdir / "scripts").glob("*.py")) if (sdir / "scripts").is_dir() else []
        if not scripts:
            mode_label = "manual-only"
            manual_count += 1
        else:
            labels = []
            for sp in scripts:
                if sp in auto_scan:
                    labels.append("auto-scan")
                    auto_count += 1
                elif sp in targeted_cli:
                    labels.append("targeted-cli")
                    targeted_count += 1
                else:
                    labels.append("unclassified")
            mode_label = ", ".join(dict.fromkeys(labels))
        refs = sorted((sdir / "references").rglob("*.md")) if (sdir / "references").is_dir() else []
        ref_words = sum(len(r.read_text(encoding="utf-8").split()) for r in refs)
        task_ids = tasks_by_skill.get(sdir.name, [])
        task_cell = ", ".join(f"`{t}`" for t in task_ids) if task_ids else "—"
        pack = skill_to_pack.get(sdir.name, "—")
        rows.append(
            f"| [`{sdir.name}`](../skills/{cat}/{sdir.name}/SKILL.md) | `{cat}` | `{pack}` "
            f"| {mode_label} | {len(desc)} | {len(refs)} / {ref_words}W | {task_cell} |"
        )

    avg_desc = round(desc_total / max(1, len(skills)), 1)
    lines = [
        "# Skill Discovery Catalog (Generated)",
        "",
        "<!-- Generated by scripts/generate_manifests.py — do not hand-edit. -->",
        "",
        f"- **Catalog version:** `{version}` · **Skills:** `{len(skills)}` · **Stdlib helpers:** `{auto_count + targeted_count}` (`{auto_count}` auto-scan, `{targeted_count}` targeted-cli, `{manual_count}` manual-only skills)",
        f"- **L1 description footprint:** `{desc_total:,}` chars (`{avg_desc}` avg chars/skill)",
        f"- **Verifier-backed fixture tasks:** `{sum(len(v) for v in tasks_by_skill.values())}`",
        "",
        "## Install by Role Pack (`catalog.json`)",
        "",
        "Install a focused pack instead of loading all skills into every session:",
        "",
    ]
    for pname, pinfo in packs.items():
        p_skills = pinfo.get("skills", [])
        flags = " ".join(f"--skill {s}" for s in p_skills)
        lines.extend([
            f"### `{pname}` ({len(p_skills)} skills)",
            "",
            pinfo.get("description", ""),
            "",
            "```bash",
            f"npx skills add MaithreshVaddi-27/open-skillbook {flags}",
            "```",
            "",
        ])
    lines.extend([
        "## Full Skill Matrix",
        "",
        "| Skill | Category | Pack | Script Mode | L1 Chars | Refs (Files / Words) | Verifier Task |",
        "| :--- | :--- | :--- | :--- | :---: | :---: | :--- |",
        *rows,
        "",
    ])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Regenerate plugin manifest and per-skill adapter metadata.")
    parser.add_argument("--check", action="store_true", help="Verify on-disk manifests match generated ones; write nothing.")
    parser.add_argument("--version", help="Catalog version to stamp (default: version already in plugin.json).")
    args = parser.parse_args(argv)

    if not PLUGIN_PATH.is_file():
        print(f"ERROR: Missing {PLUGIN_PATH}", file=sys.stderr)
        return 2
    plugin = json.loads(PLUGIN_PATH.read_text(encoding="utf-8"))
    version = args.version or str(plugin.get("version", ""))
    if not version:
        print("ERROR: No catalog version (plugin.json version or --version required).", file=sys.stderr)
        return 2

    skills = discover_skills()
    expected_plugin = plugin_manifest(version, plugin, skills)
    expected_plugin_text = json.dumps(expected_plugin, indent=2) + "\n"
    drift: list[str] = []

    if PLUGIN_PATH.read_text(encoding="utf-8") != expected_plugin_text:
        drift.append(".claude-plugin/plugin.json")

    version_drift: list[str] = []
    for _cat, skill_dir in skills:
        text = (skill_dir / "SKILL.md").read_text(encoding="utf-8").replace("\r\n", "\n")
        fm_match = FRONTMATTER_RE.match(text)
        fm_body = fm_match.group(2) if fm_match else ""
        m = re.search(r'^\s*version:\s*"([^"]*)"', fm_body, re.MULTILINE)
        if not m or m.group(1) != version:
            version_drift.append(skill_dir.name)
        yaml_path = skill_dir / "agents" / "openai.yaml"
        expected_yaml = openai_yaml(skill_dir)
        if not yaml_path.is_file() or yaml_path.read_text(encoding="utf-8") != expected_yaml:
            drift.append(f"skills/{_cat}/{skill_dir.name}/agents/openai.yaml")

    expected_catalog_doc = render_catalog_doc(version, skills)
    if CATALOG_JSON_PATH.is_file() and (
        not CATALOG_DOC_PATH.is_file() or CATALOG_DOC_PATH.read_text(encoding="utf-8") != expected_catalog_doc
    ):
        drift.append("docs/CATALOG.md")

    if args.check:
        problems = drift + [f"{name} metadata.version" for name in version_drift]
        if problems:
            print(f"DRIFT: {len(problems)} generated file(s) out of sync:", file=sys.stderr)
            for problem in problems:
                print(f"  {problem}", file=sys.stderr)
            return 1
        print(f"OK: manifests in sync for {len(skills)} skills at version {version}.")
        return 0

    PLUGIN_PATH.write_text(expected_plugin_text, encoding="utf-8")
    changed_versions = 0
    for _cat, skill_dir in skills:
        if set_skill_version(skill_dir, version):
            changed_versions += 1
        yaml_path = skill_dir / "agents" / "openai.yaml"
        yaml_path.parent.mkdir(parents=True, exist_ok=True)
        yaml_path.write_text(openai_yaml(skill_dir), encoding="utf-8")
    if CATALOG_JSON_PATH.is_file():
        CATALOG_DOC_PATH.parent.mkdir(parents=True, exist_ok=True)
        CATALOG_DOC_PATH.write_text(expected_catalog_doc, encoding="utf-8")
    print(f"Generated manifests for {len(skills)} skills at version {version} ({changed_versions} skill version(s) updated).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
