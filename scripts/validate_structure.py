#!/usr/bin/env python3
"""Validate the repository structure: plugin manifests, agents and skills.

Usage:
    python scripts/validate_structure.py [repo_root]

Exits with code 1 and prints every problem found if the structure is invalid.
Standard library only, so it runs anywhere without installing dependencies.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ALLOWED_TOOLS = {
    "Read", "Write", "Edit", "Grep", "Glob", "Bash",
    "WebFetch", "WebSearch", "NotebookEdit", "TodoWrite",
}
ALLOWED_MODELS = {"sonnet", "opus", "haiku", "inherit"}
NAME_PATTERN = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
IGNORED_FILES = {"README.md"}


def parse_frontmatter(text: str) -> dict[str, str] | None:
    """Parse a simple `key: value` YAML frontmatter block. Returns None if absent."""
    lines = text.lstrip("﻿").splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    data: dict[str, str] = {}
    for line in lines[1:]:
        if line.strip() == "---":
            return data
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        data[key.strip()] = value.strip().strip('"').strip("'")
    return None  # frontmatter never closed


def validate_manifests(root: Path) -> list[str]:
    errors: list[str] = []
    plugin_dir = root / ".claude-plugin"
    for filename, required in (
        ("plugin.json", ("name", "version", "description")),
        ("marketplace.json", ("name", "owner", "plugins")),
    ):
        path = plugin_dir / filename
        if not path.exists():
            errors.append(f"{path.relative_to(root)}: missing")
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"{path.relative_to(root)}: invalid JSON ({exc})")
            continue
        for key in required:
            if key not in data:
                errors.append(f"{path.relative_to(root)}: missing '{key}'")
    return errors


def validate_agent(path: Path, root: Path) -> list[str]:
    rel = path.relative_to(root)
    meta = parse_frontmatter(path.read_text(encoding="utf-8"))
    if meta is None:
        return [f"{rel}: missing or unclosed frontmatter (--- ... ---)"]
    errors: list[str] = []
    name = meta.get("name", "")
    if not name:
        errors.append(f"{rel}: missing 'name'")
    elif name != path.stem:
        errors.append(f"{rel}: name '{name}' must match file name '{path.stem}'")
    elif not NAME_PATTERN.match(name):
        errors.append(f"{rel}: name '{name}' must be kebab-case")
    if len(meta.get("description", "")) < 20:
        errors.append(f"{rel}: 'description' missing or too short (min 20 chars)")
    tools = meta.get("tools")
    if tools:
        unknown = {t.strip() for t in tools.split(",") if t.strip()} - ALLOWED_TOOLS
        if unknown:
            errors.append(f"{rel}: unknown tools {sorted(unknown)}")
    model = meta.get("model")
    if model and model not in ALLOWED_MODELS:
        errors.append(f"{rel}: model '{model}' must be one of {sorted(ALLOWED_MODELS)}")
    return errors


def validate_skill(skill_dir: Path, root: Path) -> list[str]:
    skill_file = skill_dir / "SKILL.md"
    rel_dir = skill_dir.relative_to(root)
    if not skill_file.exists():
        return [f"{rel_dir}: missing SKILL.md"]
    meta = parse_frontmatter(skill_file.read_text(encoding="utf-8"))
    rel = skill_file.relative_to(root)
    if meta is None:
        return [f"{rel}: missing or unclosed frontmatter (--- ... ---)"]
    errors: list[str] = []
    name = meta.get("name", "")
    if name != skill_dir.name:
        errors.append(f"{rel}: name '{name}' must match folder name '{skill_dir.name}'")
    if len(meta.get("description", "")) < 20:
        errors.append(f"{rel}: 'description' missing or too short (min 20 chars)")
    return errors


def validate(root: Path) -> tuple[list[str], dict[str, int]]:
    errors = validate_manifests(root)
    agents = sorted(
        p for p in (root / "agents").glob("*.md") if p.name not in IGNORED_FILES
    ) if (root / "agents").is_dir() else []
    skills = sorted(
        p for p in (root / "skills").iterdir() if p.is_dir()
    ) if (root / "skills").is_dir() else []
    for agent in agents:
        errors.extend(validate_agent(agent, root))
    for skill in skills:
        errors.extend(validate_skill(skill, root))
    return errors, {"agents": len(agents), "skills": len(skills)}


def main(argv: list[str]) -> int:
    root = Path(argv[1]).resolve() if len(argv) > 1 else Path(__file__).resolve().parent.parent
    errors, counts = validate(root)
    if errors:
        print(f"Found {len(errors)} problem(s):")
        for error in errors:
            print(f"  - {error}")
        return 1
    print(f"OK: manifests valid, {counts['agents']} agent(s), {counts['skills']} skill(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
