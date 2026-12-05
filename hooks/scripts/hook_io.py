"""Shared helpers for the data-engineering-agents hooks. Standard library only."""
from __future__ import annotations

import json
import os
import sys
from typing import Any

PREFIX = "[data-engineering-agents]"


def read_event(stream=None) -> dict[str, Any]:
    """Read the hook event (JSON) from stdin. Returns {} when it is missing or invalid."""
    raw = (stream or sys.stdin.buffer).read()
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8", errors="replace")
    try:
        data = json.loads(raw)
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def setting(name: str, default: str, allowed: tuple[str, ...]) -> str:
    """Read an environment setting, falling back to the default for unknown values."""
    value = os.environ.get(name, "").strip().lower()
    return value if value in allowed else default


def strings_in(value: Any) -> list[str]:
    """Every string inside a JSON value."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [s for item in value.values() for s in strings_in(item)]
    if isinstance(value, list):
        return [s for item in value for s in strings_in(item)]
    return []


def pre_tool_use(decision: str, reason: str) -> dict[str, Any]:
    """A PreToolUse answer: 'ask' prompts the user, 'deny' blocks and tells the assistant why."""
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": decision,
            "permissionDecisionReason": f"{PREFIX} {reason}",
        }
    }


def emit(answer: dict[str, Any] | None) -> int:
    """Print the answer (if any) as JSON and return the exit code. Hooks always exit 0."""
    if answer:
        print(json.dumps(answer))
    return 0
