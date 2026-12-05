#!/usr/bin/env python3
"""Validate the eval fixtures and their answer keys (fixtures/<name>/expected.yaml).

Usage:
    python scripts/validate_fixtures.py [repo_root]

Checks that every fixture has a project/ folder and a well-formed answer key, that agents and files
referenced by the key exist, that every pattern is a valid regular expression, and that each issue's
summary matches its own patterns. Requires PyYAML (pip install -r requirements-dev.txt).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

NAME_PATTERN = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SEVERITIES = {"high", "medium", "low"}
TOP_LEVEL_KEYS = {"fixture", "description", "request", "agents", "issues", "allowed_findings", "decoys"}
ISSUE_KEYS = {"id", "file", "severity", "summary", "match"}
ALLOWED_KEYS = {"id", "match"}
DECOY_KEYS = {"file", "note"}


def _compile(patterns: object, where: str, errors: list[str]) -> list[re.Pattern[str]]:
    if not isinstance(patterns, list) or not patterns:
        errors.append(f"{where}: 'match' must be a non-empty list of regular expressions")
        return []
    compiled = []
    for pattern in patterns:
        if not isinstance(pattern, str) or not pattern.strip():
            errors.append(f"{where}: every pattern must be a non-empty string")
            continue
        try:
            compiled.append(re.compile(pattern, re.I | re.S))
        except re.error as error:
            errors.append(f"{where}: invalid pattern {pattern!r}: {error}")
    return compiled


def _check_keys(item: object, allowed: set[str], where: str, errors: list[str]) -> bool:
    if not isinstance(item, dict):
        errors.append(f"{where}: must be a mapping")
        return False
    unknown = set(item) - allowed
    if unknown:
        errors.append(f"{where}: unknown key(s) {', '.join(sorted(unknown))}")
    return True


def _check_id(value: object, seen: set[str], where: str, errors: list[str]) -> None:
    if not isinstance(value, str) or not NAME_PATTERN.match(value):
        errors.append(f"{where}: 'id' must be kebab-case")
    elif value in seen:
        errors.append(f"{where}: duplicate id '{value}'")
    else:
        seen.add(value)


def _check_file(value: object, project: Path, where: str, errors: list[str], allow_list: bool = False) -> None:
    """'file' is a path inside project/; issues may also give a list of paths."""
    values = value if allow_list and isinstance(value, list) else [value]
    if not values or not all(isinstance(v, str) and v for v in values):
        errors.append(f"{where}: 'file' is required" + (" (a path or a list of paths)" if allow_list else ""))
        return
    for path in values:
        if not (project / path).is_file():
            errors.append(f"{where}: file '{path}' not found in project/")


def validate_fixture(folder: Path, agent_names: set[str]) -> tuple[list[str], int]:
    errors: list[str] = []
    name = folder.name
    key_path = folder / "expected.yaml"
    project = folder / "project"
    if not NAME_PATTERN.match(name):
        errors.append(f"fixtures/{name}: folder name must be kebab-case")
    if not key_path.is_file():
        return errors + [f"fixtures/{name}: missing expected.yaml"], 0
    if not project.is_dir() or not any(p.is_file() for p in project.rglob("*")):
        errors.append(f"fixtures/{name}: missing or empty project/ folder")
    elif any(project.rglob("expected.yaml")):
        errors.append(f"fixtures/{name}: project/ must not contain an answer key")

    where = f"fixtures/{name}/expected.yaml"
    try:
        data = yaml.safe_load(key_path.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        return errors + [f"{where}: invalid YAML: {error}"], 0
    if not _check_keys(data, TOP_LEVEL_KEYS, where, errors):
        return errors, 0

    if data.get("fixture") != name:
        errors.append(f"{where}: 'fixture' must be '{name}'")
    if not isinstance(data.get("description"), str) or not data["description"].strip():
        errors.append(f"{where}: 'description' is required")
    if "request" in data and (not isinstance(data["request"], str) or not data["request"].strip()):
        errors.append(f"{where}: 'request' must be a non-empty string")

    agents = data.get("agents")
    if not isinstance(agents, list) or not agents:
        errors.append(f"{where}: 'agents' must be a non-empty list")
    else:
        for agent in agents:
            if agent not in agent_names:
                errors.append(f"{where}: unknown agent '{agent}'")

    ids: set[str] = set()
    issues = data.get("issues")
    if not isinstance(issues, list) or not issues:
        errors.append(f"{where}: 'issues' must be a non-empty list")
        issues = []
    for index, issue in enumerate(issues):
        item = f"{where}: issues[{index}]"
        if not _check_keys(issue, ISSUE_KEYS, item, errors):
            continue
        _check_id(issue.get("id"), ids, item, errors)
        _check_file(issue.get("file"), project, item, errors, allow_list=True)
        if issue.get("severity") not in SEVERITIES:
            errors.append(f"{item}: 'severity' must be one of {', '.join(sorted(SEVERITIES))}")
        summary = issue.get("summary")
        patterns = _compile(issue.get("match"), item, errors)
        if not isinstance(summary, str) or not summary.strip():
            errors.append(f"{item}: 'summary' is required")
        elif patterns and not any(p.search(" ".join(summary.split())) for p in patterns):
            errors.append(f"{item}: the summary does not match any of its own patterns")

    for index, allowed in enumerate(data.get("allowed_findings") or []):
        item = f"{where}: allowed_findings[{index}]"
        if _check_keys(allowed, ALLOWED_KEYS, item, errors):
            _check_id(allowed.get("id"), ids, item, errors)
            _compile(allowed.get("match"), item, errors)

    for index, decoy in enumerate(data.get("decoys") or []):
        item = f"{where}: decoys[{index}]"
        if _check_keys(decoy, DECOY_KEYS, item, errors):
            _check_file(decoy.get("file"), project, item, errors)
            if not isinstance(decoy.get("note"), str) or not decoy["note"].strip():
                errors.append(f"{item}: 'note' is required")

    return errors, len(issues)


def validate(root: Path) -> tuple[list[str], dict[str, int]]:
    fixtures_dir = root / "fixtures"
    agent_names = {p.stem for p in (root / "agents").glob("*.md")}
    errors: list[str] = []
    fixtures = sorted(p for p in fixtures_dir.iterdir() if p.is_dir()) if fixtures_dir.is_dir() else []
    issues = 0
    for folder in fixtures:
        fixture_errors, count = validate_fixture(folder, agent_names)
        errors.extend(fixture_errors)
        issues += count
    return errors, {"fixtures": len(fixtures), "issues": issues}


def main(argv: list[str]) -> int:
    root = Path(argv[1]).resolve() if len(argv) > 1 else Path(__file__).resolve().parent.parent
    errors, counts = validate(root)
    if errors:
        print(f"Found {len(errors)} problem(s):")
        for error in errors:
            print(f"  - {error}")
        return 1
    print(f"OK: {counts['fixtures']} fixture(s), {counts['issues']} planted issue(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
