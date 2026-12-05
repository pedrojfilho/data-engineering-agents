"""Score an agent's findings against a fixture's answer key (expected.yaml).

A finding matches a planted issue when it points to the same file (or names no file) and its text
matches one of the issue's regular expressions. Findings and issues are paired one to one with a
maximum bipartite matching, so one finding never counts for two issues.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

import yaml

RECALL_TARGET = 0.8
MAX_FALSE_POSITIVES = 2
SEVERITIES = {"high", "medium", "low"}

_JSON_BLOCK = re.compile(r"```json\s*(.*?)```", re.S | re.I)
_TEXT_FIELDS = ("title", "description", "evidence", "recommendation", "fix", "impact")


@dataclass
class Issue:
    id: str
    file: str | list[str]
    severity: str
    summary: str
    patterns: list[re.Pattern[str]]

    @property
    def files(self) -> list[str]:
        """The files where the issue can be reported (one, or several when it shows in more than one)."""
        return [self.file] if isinstance(self.file, str) else list(self.file)


@dataclass
class AnswerKey:
    fixture: str
    agents: list[str]
    issues: list[Issue]
    allowed: list[tuple[str, list[re.Pattern[str]]]] = field(default_factory=list)
    request: str | None = None


def compile_patterns(patterns: list[str]) -> list[re.Pattern[str]]:
    return [re.compile(p, re.I | re.S) for p in patterns]


def load_answer_key(path: Path) -> AnswerKey:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    issues = [
        Issue(
            id=item["id"],
            file=item["file"],
            severity=item["severity"],
            summary=" ".join(str(item["summary"]).split()),
            patterns=compile_patterns(item["match"]),
        )
        for item in data["issues"]
    ]
    allowed = [
        (item["id"], compile_patterns(item["match"]))
        for item in data.get("allowed_findings") or []
    ]
    request = " ".join(str(data["request"]).split()) if data.get("request") else None
    return AnswerKey(fixture=data["fixture"], agents=list(data["agents"]), issues=issues, allowed=allowed,
                     request=request)


def extract_findings(text: str) -> list[dict[str, Any]]:
    """Return the findings from an agent's answer.

    Accepts the last ```json block of the text, or the whole text as JSON. The JSON may be a list of
    findings or an object with a "findings" list. Raises ValueError when no findings JSON is found.
    """
    candidates = _JSON_BLOCK.findall(text)
    candidates = list(reversed(candidates)) + [text]
    for candidate in candidates:
        try:
            data = json.loads(candidate.strip())
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict) and isinstance(data.get("findings"), list):
            data = data["findings"]
        if isinstance(data, list) and all(isinstance(item, dict) for item in data):
            return data
    raise ValueError("no findings JSON found in the agent's answer")


def finding_text(finding: dict[str, Any]) -> str:
    parts = [str(finding.get(name, "")) for name in _TEXT_FIELDS]
    return "\n".join(part for part in parts if part)


_LINE_SUFFIX = re.compile(r":\d+(-\d+)?$")


def _normalize_path(value: str) -> str:
    path = _LINE_SUFFIX.sub("", value.strip().replace("\\", "/"))
    while path.startswith("./"):
        path = path[2:]
    return str(PurePosixPath(path)).lower()


def same_file(finding: dict[str, Any], issue: Issue) -> bool:
    """True when the finding names no file, or a path that ends with one of the issue's files."""
    reported = finding.get("file")
    if not reported:
        return True
    reported_path = _normalize_path(str(reported))
    for expected in issue.files:
        expected_path = _normalize_path(expected)
        if (
            reported_path == expected_path
            or reported_path.endswith("/" + expected_path)
            or expected_path.endswith("/" + reported_path)
        ):
            return True
    return False


def matches_issue(finding: dict[str, Any], issue: Issue) -> bool:
    if not same_file(finding, issue):
        return False
    text = finding_text(finding)
    return any(pattern.search(text) for pattern in issue.patterns)


def is_allowed(finding: dict[str, Any], key: AnswerKey) -> str | None:
    text = finding_text(finding)
    for allowed_id, patterns in key.allowed:
        if any(pattern.search(text) for pattern in patterns):
            return allowed_id
    return None


def _title_names(finding: dict[str, Any], issue: Issue) -> bool:
    title = str(finding.get("title") or "")
    return same_file(finding, issue) and any(pattern.search(title) for pattern in issue.patterns)


def _duplicate_of(finding: dict[str, Any], key: AnswerKey) -> str | None:
    for issue in key.issues:
        if _title_names(finding, issue):
            return issue.id
    return None


def _max_matching(edges: list[list[int]], order: list[int] | None = None) -> dict[int, int]:
    """Kuhn's algorithm: returns {issue_index: finding_index}.

    Findings are tried in `order` and each finding tries its issues in the order of `edges`, taking a
    free issue before moving another finding, so earlier choices are kept when several maximum
    matchings exist.
    """
    issue_to_finding: dict[int, int] = {}

    def try_assign(finding: int, seen: set[int]) -> bool:
        for issue in edges[finding]:
            if issue not in issue_to_finding and issue not in seen:
                seen.add(issue)
                issue_to_finding[issue] = finding
                return True
        for issue in edges[finding]:
            if issue in seen:
                continue
            seen.add(issue)
            if try_assign(issue_to_finding[issue], seen):
                issue_to_finding[issue] = finding
                return True
        return False

    for finding in order if order is not None else range(len(edges)):
        try_assign(finding, set())
    return issue_to_finding


def score(findings: list[dict[str, Any]], key: AnswerKey,
          recall_target: float = RECALL_TARGET,
          max_false_positives: int = MAX_FALSE_POSITIVES) -> dict[str, Any]:
    edges, title_hits = [], []
    for finding in findings:
        candidates = [i for i, issue in enumerate(key.issues) if matches_issue(finding, issue)]
        in_title = {i for i in candidates if _title_names(finding, key.issues[i])}
        # Prefer the issue the title names over issues only mentioned in the description.
        edges.append(sorted(candidates, key=lambda i: i not in in_title))
        title_hits.append(bool(in_title))
    # Findings whose title names an issue go first, so they get the credit when several could.
    order = sorted(range(len(findings)), key=lambda f: not title_hits[f])
    pairs = _max_matching(edges, order)
    matched_findings = set(pairs.values())

    allowed, duplicates, false_positives = [], [], []
    for index, finding in enumerate(findings):
        if index in matched_findings:
            continue
        entry = {"finding": index, "title": finding.get("title", "")}
        duplicate_of = _duplicate_of(finding, key)
        if duplicate_of:
            # The title names a planted issue already matched by another finding: the same problem reported
            # again (once per file, or split in two), which is not a false positive. Only the title counts,
            # because descriptions often mention other problems in passing.
            duplicates.append({**entry, "duplicate_of": duplicate_of})
            continue
        allowed_id = is_allowed(finding, key)
        if allowed_id:
            allowed.append({**entry, "allowed": allowed_id})
        else:
            false_positives.append(entry)

    recall = len(pairs) / len(key.issues) if key.issues else 1.0
    return {
        "fixture": key.fixture,
        "issues": len(key.issues),
        "findings": len(findings),
        "matched": [
            {"issue": key.issues[i].id, "finding": f, "title": findings[f].get("title", "")}
            for i, f in sorted(pairs.items())
        ],
        "missed": [issue.id for i, issue in enumerate(key.issues) if i not in pairs],
        "allowed": allowed,
        "duplicates": duplicates,
        "false_positives": false_positives,
        "recall": round(recall, 3),
        "passed": recall >= recall_target and len(false_positives) <= max_false_positives,
    }
