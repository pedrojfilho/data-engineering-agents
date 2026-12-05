#!/usr/bin/env python3
"""PostToolUse hook: lint SQL and Python files after they are written or edited.

- `.py` files: `ruff check`, when ruff is installed (it reads the project's own config).
- `.sql` files: `sqlfluff lint`, when sqlfluff is installed and the project has a sqlfluff
  configuration (.sqlfluff, or a [sqlfluff] section in pyproject.toml, setup.cfg or
  tox.ini), because sqlfluff needs at least the dialect to be configured.

Problems are reported back to the assistant next to the tool result. Nothing is changed and a
missing linter is not an error.

Settings (environment variables):
  DE_AGENTS_LINT           on (default) | off
  DE_AGENTS_LINT_TIMEOUT   seconds before a linter is abandoned (default 60)
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parent))

from hook_io import PREFIX, emit, read_event, setting  # noqa: E402

MAX_LINES = 40
SQLFLUFF_SECTIONS = {"pyproject.toml": "[tool.sqlfluff", "setup.cfg": "[sqlfluff", "tox.ini": "[sqlfluff"}


def find_sqlfluff_config(path: Path) -> Path | None:
    """The nearest sqlfluff configuration, searching up to the repository root."""
    for folder in [path.parent, *path.parent.parents]:
        candidate = folder / ".sqlfluff"
        if candidate.is_file():
            return candidate
        for name, section in SQLFLUFF_SECTIONS.items():
            candidate = folder / name
            try:
                if candidate.is_file() and section in candidate.read_text(encoding="utf-8", errors="replace"):
                    return candidate
            except OSError:
                continue
        if (folder / ".git").exists():
            break
    return None


def lint_command(path: Path, which: Callable[[str], str | None] = shutil.which) -> list[str] | None:
    """The linter command for a file, or None when there is nothing to run."""
    suffix = path.suffix.lower()
    if suffix == ".py":
        ruff = which("ruff")
        return [ruff, "check", "--output-format", "concise", str(path)] if ruff else None
    if suffix == ".sql":
        sqlfluff = which("sqlfluff")
        if sqlfluff and find_sqlfluff_config(path):
            return [sqlfluff, "lint", "--nocolor", str(path)]
    return None


def trim(output: str) -> str:
    lines = [line for line in output.strip().splitlines() if line.strip()]
    if len(lines) > MAX_LINES:
        lines = lines[:MAX_LINES] + [f"... {len(lines) - MAX_LINES} more line(s)"]
    return "\n".join(lines)


def lint(path: Path, cwd: str | None, run=subprocess.run, which=shutil.which) -> dict | None:
    command = lint_command(path, which)
    if not command:
        return None
    try:
        timeout = float(os.environ.get("DE_AGENTS_LINT_TIMEOUT", "60"))
    except ValueError:
        timeout = 60.0
    try:
        result = run(command, cwd=cwd or None, capture_output=True, text=True,
                     encoding="utf-8", errors="replace", timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode != 1:  # 0: clean; anything else: the linter itself failed
        return None
    tool = Path(command[0]).stem
    report = trim((result.stdout or "") + "\n" + (result.stderr or ""))
    return {
        "decision": "block",
        "reason": (
            f"{PREFIX} {tool} found problems in {path.name} after this edit:\n{report}\n"
            "Fix the ones this edit introduced. Leave existing ones alone unless the user asked."
        ),
    }


def decide(event: dict) -> dict | None:
    if setting("DE_AGENTS_LINT", "on", ("on", "off")) == "off":
        return None
    tool_input = event.get("tool_input") or {}
    file_path = tool_input.get("file_path") if isinstance(tool_input, dict) else None
    if not file_path:
        return None
    path = Path(str(file_path))
    if not path.is_absolute() and event.get("cwd"):
        path = Path(str(event["cwd"])) / path
    if not path.is_file():
        return None
    return lint(path, event.get("cwd"))


def main() -> int:
    return emit(decide(read_event()))


if __name__ == "__main__":
    sys.exit(main())
