#!/usr/bin/env python3
"""PreToolUse hook: confirm destructive operations on production before they run.

It reads Bash commands (and the .sql files they pass to a client) and the input of MCP
tools. When a destructive SQL statement or command appears together with a reference to
production, it asks the user to confirm. Everything else passes untouched.

Settings (environment variables):
  DE_AGENTS_SQL_GUARD         ask (default) | deny | off
  DE_AGENTS_SQL_GUARD_SCOPE   prod (default) | all  ('all' guards every environment)
  DE_AGENTS_PROD_PATTERN      regular expression that identifies production
                              (default: prod, prd or production as a word or part of a name)
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from hook_io import emit, pre_tool_use, read_event, setting, strings_in  # noqa: E402

DEFAULT_PROD_PATTERN = r"(?<![a-z0-9])(?:prod|prd|production)(?![a-z0-9])"

_NAME = r"[\w`\"\[\].-]+"
DESTRUCTIVE_SQL = [
    ("DROP", r"\bdrop\s+(?:table|view|materialized\s+view|schema|database|catalog|volume|function|stage|share)\b"),
    ("TRUNCATE", rf"\btruncate\s+(?:table\s+)?{_NAME}"),
    ("DELETE", r"\bdelete\s+from\b"),
    ("UPDATE", rf"\bupdate\s+{_NAME}\s+set\b"),
    ("MERGE", r"\bmerge\s+into\b"),
    ("INSERT OVERWRITE", r"\binsert\s+overwrite\b"),
    ("REPLACE WHERE", r"\breplace\s+where\b"),
    ("CREATE OR REPLACE", r"\bcreate\s+or\s+replace\s+(?:table|schema|database|catalog)\b"),
    ("ALTER ... DROP/RENAME", r"\balter\s+(?:table|schema|database|view)\b[^;]*?\b(?:drop|rename)\b"),
    ("RESTORE", r"\brestore\s+table\b"),
    ("VACUUM", r"\bvacuum\s+" + _NAME),
    ("GRANT/REVOKE", r"\b(?:grant|revoke)\s+[\w\s,]+?\s+on\s+"),
]

DESTRUCTIVE_COMMANDS = [
    ("bq rm", r"\bbq\s+(?:--?\S+\s+)*rm\b"),
    ("bq load/cp replacing data", r"\bbq\s+(?:load|cp)\b[^|;&\n]*\s(?:--replace|-f|--force)\b"),
    ("gcloud storage / gsutil rm", r"\b(?:gsutil(?:\s+-m)?|gcloud\s+storage)\s+rm\b"),
    ("databricks fs rm", r"\b(?:databricks\s+fs|dbfs)\s+rm\b"),
    ("databricks delete", r"\bdatabricks\s+(?:jobs|pipelines|tables|schemas|catalogs|volumes|clusters|warehouses|repos|workspace)\s+delete\b"),
    ("databricks bundle deploy/run/destroy", r"\bdatabricks\s+bundle\s+(?:deploy|run|destroy)\b"),
    ("dbt run/build/seed/snapshot/run-operation", r"\bdbt\s+(?:run|build|seed|snapshot|run-operation)\b"),
    ("terraform apply/destroy", r"\bterraform\s+(?:apply|destroy)\b"),
    ("aws s3 rm/rb", r"\baws\s+s3\s+(?:rm|rb)\b"),
    ("az storage delete", r"\baz\s+storage\s+[\w-]+\s+delete(?:-batch)?\b"),
    ("airflow dags delete / tasks clear", r"\bairflow\s+(?:dags\s+delete|tasks\s+clear)\b"),
]

# SQL text in a Bash command only matters when something can run it.
SQL_CLIENT = re.compile(
    r"(?:^|[\s;&|(])(?:bq|snowsql|snow|databricks|dbsqlcli|psql|sqlcmd|beeline|spark-sql|"
    r"spark-submit|trino|presto|duckdb|mysql|sqlplus|bteq|dbt|python[0-9.]*|py|curl|az|gcloud|aws)(?=\s|$)",
    re.I,
)
SQL_FILE = re.compile(r"[^\s'\"<>|;&=]+\.sql\b", re.I)
MAX_SQL_FILE_BYTES = 512 * 1024


def _compile(rules: list[tuple[str, str]]) -> list[tuple[str, re.Pattern[str]]]:
    return [(name, re.compile(pattern, re.I | re.S)) for name, pattern in rules]


SQL_RULES = _compile(DESTRUCTIVE_SQL)
COMMAND_RULES = _compile(DESTRUCTIVE_COMMANDS)


def prod_pattern() -> re.Pattern[str]:
    custom = os.environ.get("DE_AGENTS_PROD_PATTERN", "").strip()
    if custom:
        try:
            return re.compile(custom, re.I)
        except re.error:
            pass
    return re.compile(DEFAULT_PROD_PATTERN, re.I)


def referenced_sql_files(command: str, cwd: str | None) -> str:
    """Contents of the .sql files a command mentions, when they exist and are small."""
    base = Path(cwd) if cwd else Path.cwd()
    parts = []
    for token in SQL_FILE.findall(command):
        path = Path(token).expanduser()
        if not path.is_absolute():
            path = base / path
        try:
            if path.is_file() and path.stat().st_size <= MAX_SQL_FILE_BYTES:
                parts.append(path.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            continue
    return "\n".join(parts)


def find_operations(tool_name: str, tool_input: dict, cwd: str | None) -> tuple[list[str], str]:
    """Destructive operations found in a tool call, and the text that was inspected."""
    if tool_name == "Bash":
        command = str(tool_input.get("command", ""))
        text = command + "\n" + referenced_sql_files(command, cwd)
        found = [name for name, rule in COMMAND_RULES if rule.search(command)]
        if SQL_CLIENT.search(command):
            found += [name for name, rule in SQL_RULES if rule.search(text)]
        return found, text
    if tool_name.startswith("mcp__"):
        text = "\n".join(strings_in(tool_input))
        return [name for name, rule in SQL_RULES if rule.search(text)], text
    return [], ""


def decide(event: dict) -> dict | None:
    mode = setting("DE_AGENTS_SQL_GUARD", "ask", ("ask", "deny", "off"))
    if mode == "off":
        return None
    tool_input = event.get("tool_input") or {}
    if not isinstance(tool_input, dict):
        return None
    operations, text = find_operations(str(event.get("tool_name", "")), tool_input, event.get("cwd"))
    if not operations:
        return None

    scope = setting("DE_AGENTS_SQL_GUARD_SCOPE", "prod", ("prod", "all"))
    target = ""
    if scope == "prod":
        match = prod_pattern().search(text)
        if not match:
            return None
        target = f" on what looks like production ('{match.group(0)}')"

    what = ", ".join(dict.fromkeys(operations))
    if mode == "deny":
        return pre_tool_use(
            "deny",
            f"Blocked: {what}{target}. Do not run it. Show the statement or command to the user "
            "and let them run it, or run it in a lower environment.",
        )
    return pre_tool_use(
        "ask",
        f"Destructive operation: {what}{target}. Confirm only if you mean to change this environment.",
    )


def main() -> int:
    return emit(decide(read_event()))


if __name__ == "__main__":
    sys.exit(main())
