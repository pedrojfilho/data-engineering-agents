#!/usr/bin/env python3
"""Validate the repository structure: plugin manifests, agents, skills, commands, hooks and rules.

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


def validate_command(path: Path, root: Path) -> list[str]:
    rel = path.relative_to(root)
    meta = parse_frontmatter(path.read_text(encoding="utf-8"))
    if meta is None:
        return [f"{rel}: missing or unclosed frontmatter (--- ... ---)"]
    errors: list[str] = []
    if not NAME_PATTERN.match(path.stem):
        errors.append(f"{rel}: file name '{path.stem}' must be kebab-case")
    if len(meta.get("description", "")) < 20:
        errors.append(f"{rel}: 'description' missing or too short (min 20 chars)")
    return errors


SKILL_REFERENCE = re.compile(r"Use the skills? (.+?) for reference")
BACKTICKED = re.compile(r"`([^`]+)`")


def validate_skill_references(agent: Path, root: Path, skill_names: set[str]) -> list[str]:
    """Agents point to skills with the sentence 'Use the skill(s) `a` and `b` for reference'."""
    errors: list[str] = []
    for match in SKILL_REFERENCE.finditer(agent.read_text(encoding="utf-8")):
        for name in BACKTICKED.findall(match.group(1)):
            if name not in skill_names:
                errors.append(f"{agent.relative_to(root)}: references unknown skill '{name}'")
    return errors


AGENT_REFERENCES = (
    re.compile(r"^\s*- `([a-z0-9-]+)`:", re.M),      # "- `agent-name`: what it does"
    re.compile(r"the `([a-z0-9-]+)` agent"),           # "to the `agent-name` agent"
)


def validate_agent_references(command: Path, root: Path, agent_names: set[str]) -> list[str]:
    """Commands delegate to agents by name; every name they use must exist."""
    text = command.read_text(encoding="utf-8")
    referenced = {name for pattern in AGENT_REFERENCES for name in pattern.findall(text)}
    return [
        f"{command.relative_to(root)}: references unknown agent '{name}'"
        for name in sorted(referenced - agent_names)
    ]


HOOK_EVENTS = {
    "PreToolUse", "PostToolUse", "PostToolUseFailure", "PermissionRequest", "UserPromptSubmit",
    "Notification", "Stop", "SubagentStart", "SubagentStop", "PreCompact", "SessionStart", "SessionEnd",
}
PLAIN_MATCHER = re.compile(r"^[A-Za-z0-9_\- ,|]*$")
PLUGIN_PATH = re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}/([^\s\"']+)")


def validate_hooks(root: Path) -> tuple[list[str], int]:
    """hooks/hooks.json: known events, valid matchers, command handlers whose scripts exist."""
    path = root / "hooks" / "hooks.json"
    if not path.exists():
        return [], 0
    rel = path.relative_to(root)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"{rel}: invalid JSON ({exc})"], 0
    events = data.get("hooks") if isinstance(data, dict) else None
    if not isinstance(events, dict):
        return [f"{rel}: missing 'hooks' object"], 0
    errors: list[str] = []
    handlers = 0
    for event, groups in events.items():
        if event not in HOOK_EVENTS:
            errors.append(f"{rel}: unknown hook event '{event}'")
            continue
        if not isinstance(groups, list):
            errors.append(f"{rel}: '{event}' must be a list")
            continue
        for group in groups:
            matcher = group.get("matcher", "") if isinstance(group, dict) else ""
            if not isinstance(group, dict) or not isinstance(group.get("hooks"), list):
                errors.append(f"{rel}: every '{event}' entry needs a 'hooks' list")
                continue
            if not PLAIN_MATCHER.match(matcher):
                try:
                    re.compile(matcher)
                except re.error as exc:
                    errors.append(f"{rel}: invalid matcher '{matcher}' ({exc})")
            for handler in group["hooks"]:
                handlers += 1
                if not isinstance(handler, dict) or handler.get("type") != "command":
                    continue
                command = handler.get("command")
                if not isinstance(command, str) or not command.strip():
                    errors.append(f"{rel}: '{event}' handler without a command")
                    continue
                for target in PLUGIN_PATH.findall(command):
                    if not (root / target).is_file():
                        errors.append(f"{rel}: '{event}' runs missing file '{target}'")
    return errors, handlers


RULE_KEYS = {"paths"}


def validate_rule(path: Path, root: Path, readme: str) -> list[str]:
    """A rule is Markdown with a title and, optionally, frontmatter holding only `paths` (a list of globs)."""
    errors: list[str] = []
    rel = path.relative_to(root).as_posix()
    if not NAME_PATTERN.match(path.stem):
        errors.append(f"{rel}: file name must be kebab-case")
    lines = path.read_text(encoding="utf-8").lstrip("﻿").splitlines()
    body = lines
    if lines and lines[0].strip() == "---":
        end = next((i for i, line in enumerate(lines[1:], 1) if line.strip() == "---"), None)
        if end is None:
            return errors + [f"{rel}: frontmatter is not closed"]
        block = [line for line in lines[1:end] if line.strip() and not line.lstrip().startswith("#")]
        keys = [line.split(":", 1)[0].strip() for line in block if not line[0].isspace() and ":" in line]
        unknown = sorted(set(keys) - RULE_KEYS)
        if unknown:
            errors.append(f"{rel}: unknown frontmatter key(s) {', '.join(unknown)}; only 'paths' is read")
        if "paths" not in keys:
            errors.append(f"{rel}: frontmatter without 'paths' (remove it to load the rule always)")
        else:
            inline = next(line.split(":", 1)[1].strip() for line in block if line.startswith("paths"))
            items = [line.strip()[1:].strip() for line in block if line.strip().startswith("-")]
            globs = [g.strip().strip('"').strip("'") for g in (items or inline.split(","))]
            if not [g for g in globs if g]:
                errors.append(f"{rel}: 'paths' must list at least one glob")
        body = lines[end + 1:]
    if not any(line.startswith("# ") for line in body):
        errors.append(f"{rel}: missing a '# ' title")
    if f"({path.name})" not in readme:
        errors.append(f"{rel}: not listed in rules/README.md")
    return errors


def _list_markdown(folder: Path) -> list[Path]:
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.glob("*.md") if p.name not in IGNORED_FILES)


def validate(root: Path) -> tuple[list[str], dict[str, int]]:
    errors = validate_manifests(root)
    agents = _list_markdown(root / "agents")
    commands = _list_markdown(root / "commands")
    skills = sorted(
        p for p in (root / "skills").iterdir() if p.is_dir()
    ) if (root / "skills").is_dir() else []
    skill_names = {s.name for s in skills}
    for agent in agents:
        errors.extend(validate_agent(agent, root))
        errors.extend(validate_skill_references(agent, root, skill_names))
    for skill in skills:
        errors.extend(validate_skill(skill, root))
    agent_names = {a.stem for a in agents}
    for command in commands:
        errors.extend(validate_command(command, root))
        errors.extend(validate_agent_references(command, root, agent_names))
    hook_errors, hooks = validate_hooks(root)
    errors.extend(hook_errors)
    rules = _list_markdown(root / "rules")
    readme_path = root / "rules" / "README.md"
    readme = readme_path.read_text(encoding="utf-8") if readme_path.is_file() else ""
    for rule in rules:
        errors.extend(validate_rule(rule, root, readme))
    return errors, {"agents": len(agents), "skills": len(skills), "commands": len(commands), "hooks": hooks,
                    "rules": len(rules)}


def main(argv: list[str]) -> int:
    root = Path(argv[1]).resolve() if len(argv) > 1 else Path(__file__).resolve().parent.parent
    errors, counts = validate(root)
    if errors:
        print(f"Found {len(errors)} problem(s):")
        for error in errors:
            print(f"  - {error}")
        return 1
    print(
        f"OK: manifests valid, {counts['agents']} agent(s), "
        f"{counts['skills']} skill(s), {counts['commands']} command(s), {counts['hooks']} hook(s), "
        f"{counts['rules']} rule(s)."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
