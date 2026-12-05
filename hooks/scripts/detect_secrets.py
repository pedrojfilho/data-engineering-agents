#!/usr/bin/env python3
"""PreToolUse hook: stop secrets from being written to files or used in commands.

It reads what Write, Edit, MultiEdit and NotebookEdit are about to put in a file, and
Bash commands. Credentials with a recognizable format (cloud keys, tokens, private keys)
are blocked; hard-coded passwords and secrets in assignments or connection URLs ask the
user first. The secret itself is never repeated in the message.

Settings (environment variables):
  DE_AGENTS_SECRET_GUARD   on (default) | ask (never block, only ask) | off
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from hook_io import emit, pre_tool_use, read_event, setting  # noqa: E402

# (name, pattern, decision). The pattern's first group, if any, is the secret value.
RULES = [
    ("AWS access key ID", r"\b((?:AKIA|ASIA)[A-Z0-9]{16})\b", "deny"),
    ("private key", r"(-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----)", "deny"),
    ("Databricks access token", r"\b(dapi[0-9a-f]{32}(?:-\d+)?)\b", "deny"),
    ("GitHub token", r"\b(gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{50,})\b", "deny"),
    ("Slack token", r"\b(xox[abprs]-[A-Za-z0-9-]{10,})", "deny"),
    ("Google API key", r"\b(AIza[0-9A-Za-z_\-]{35})(?![0-9A-Za-z_\-])", "deny"),
    ("Azure storage account key", r"AccountKey=([A-Za-z0-9+/]{80,}={0,2})", "deny"),
    ("Azure SAS signature", r"[?&]sig=([A-Za-z0-9%+/]{30,}={0,2})", "deny"),
    ("password in a connection URL", r"\b[a-z][a-z0-9+.-]*://[^\s/:@'\"]+:([^\s/@'\"]{4,})@", "ask"),
    (
        "hard-coded password or secret",
        r"(?i)\b(?:password|passwd|client_secret|secret_key|api_key|apikey|access_key|auth_token|"
        r"private_key|secret)\b[\"']?\s*[:=]\s*[\"']([^\"'\s]{8,})[\"']",
        "ask",
    ),
]
COMPILED = [(name, re.compile(pattern), decision) for name, pattern, decision in RULES]

# Values that are references or examples, not secrets.
PLACEHOLDER_CHARS = ("{", "}", "$", "<", ">", "%(", "%s", "***", "...", "(")
PLACEHOLDER_WORDS = (
    "example", "sample", "dummy", "placeholder", "changeme", "change_me", "redacted",
    "your_", "your-", "xxxx", "fake", "test", "secret_name", "env_var", "getenv",
    "os.environ", "dbutils", "secrets.",
)


def is_placeholder(value: str) -> bool:
    lowered = value.lower()
    return any(c in value for c in PLACEHOLDER_CHARS) or any(w in lowered for w in PLACEHOLDER_WORDS)


def mask(value: str) -> str:
    return value[:4] + "*" * min(8, max(len(value) - 4, 0))


def texts_to_check(tool_name: str, tool_input: dict) -> list[tuple[str, str]]:
    """(label, text) pairs: what the tool is about to write or run."""
    target = str(tool_input.get("file_path") or tool_input.get("notebook_path") or "")
    if tool_name == "Bash":
        return [("command", str(tool_input.get("command", "")))]
    if tool_name == "Write":
        return [(target, str(tool_input.get("content", "")))]
    if tool_name == "Edit":
        return [(target, str(tool_input.get("new_string", "")))]
    if tool_name == "MultiEdit":
        edits = tool_input.get("edits") or []
        return [(target, str(e.get("new_string", ""))) for e in edits if isinstance(e, dict)]
    if tool_name == "NotebookEdit":
        return [(target, str(tool_input.get("new_source", "")))]
    return []


def find_secrets(text: str) -> list[tuple[str, str, int, str]]:
    """(rule, decision, line number, masked value) for every secret found."""
    found = []
    for name, rule, decision in COMPILED:
        for match in rule.finditer(text):
            value = match.group(1) if rule.groups else match.group(0)
            if decision == "ask" and is_placeholder(value):
                continue
            line = text.count("\n", 0, match.start()) + 1
            found.append((name, decision, line, mask(value)))
    return found


def decide(event: dict) -> dict | None:
    mode = setting("DE_AGENTS_SECRET_GUARD", "on", ("on", "ask", "off"))
    if mode == "off":
        return None
    tool_input = event.get("tool_input") or {}
    if not isinstance(tool_input, dict):
        return None

    findings = []
    for label, text in texts_to_check(str(event.get("tool_name", "")), tool_input):
        for name, decision, line, masked in find_secrets(text):
            where = f"{Path(label).name}, line {line}" if label != "command" else "the command"
            findings.append((decision, f"{name} ({masked}) in {where}"))
    if not findings:
        return None

    decision = "deny" if mode == "on" and any(d == "deny" for d, _ in findings) else "ask"
    listed = "; ".join(dict.fromkeys(text for _, text in findings))
    if decision == "deny":
        return pre_tool_use(
            "deny",
            f"Possible secret: {listed}. Do not write or run credentials. Use a reference instead "
            "(secret scope, Key Vault, Secret Manager, environment variable or CI secret) and "
            "let the user handle the real value.",
        )
    return pre_tool_use(
        "ask",
        f"Possible hard-coded secret: {listed}. Confirm only if this is not a real credential.",
    )


def main() -> int:
    return emit(decide(read_event()))


if __name__ == "__main__":
    sys.exit(main())
