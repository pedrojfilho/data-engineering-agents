import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "evals"))

from scoring import (  # noqa: E402
    AnswerKey,
    Issue,
    compile_patterns,
    extract_findings,
    load_answer_key,
    score,
)


def make_key(*issues: Issue, allowed=None) -> AnswerKey:
    return AnswerKey(fixture="sample", agents=["sample-agent"], issues=list(issues),
                     allowed=[(i, compile_patterns(p)) for i, p in (allowed or [])])


def make_issue(issue_id: str, file: str, *patterns: str) -> Issue:
    return Issue(id=issue_id, file=file, severity="high", summary=issue_id,
                 patterns=compile_patterns(list(patterns)))


def finding(title: str, file: str | None = "jobs/job.py", description: str = "") -> dict:
    data = {"title": title, "description": description}
    if file is not None:
        data["file"] = file
    return data


class ExtractFindingsTest(unittest.TestCase):
    def test_last_fenced_block_wins(self):
        text = (
            "Draft:\n```json\n{\"findings\": [{\"title\": \"old\"}]}\n```\n"
            "Final:\n```json\n{\"findings\": [{\"title\": \"new\"}]}\n```\n"
        )
        self.assertEqual(extract_findings(text), [{"title": "new"}])

    def test_plain_json_list(self):
        self.assertEqual(extract_findings(json.dumps([{"title": "a"}])), [{"title": "a"}])

    def test_invalid_block_falls_back_to_previous_one(self):
        text = "```json\n[{\"title\": \"ok\"}]\n```\n```json\nnot json\n```"
        self.assertEqual(extract_findings(text), [{"title": "ok"}])

    def test_no_json_raises(self):
        with self.assertRaises(ValueError):
            extract_findings("I found three problems but forgot the JSON.")


class MatchingTest(unittest.TestCase):
    def test_finding_in_another_file_does_not_match(self):
        key = make_key(make_issue("collect", "jobs/job.py", "collect"))
        result = score([finding("collect() on a large table", file="jobs/other.py")], key)
        self.assertEqual(result["missed"], ["collect"])
        self.assertEqual(len(result["false_positives"]), 1)

    def test_finding_without_file_can_match(self):
        key = make_key(make_issue("collect", "jobs/job.py", "collect"))
        result = score([finding("collect() on a large table", file=None)], key)
        self.assertEqual(result["recall"], 1.0)

    def test_absolute_windows_path_with_line_matches(self):
        key = make_key(make_issue("collect", "jobs/job.py", "collect"))
        reported = "C:\\Temp\\de-eval-x\\project\\jobs\\job.py:42"
        result = score([finding("collect() on a large table", file=reported)], key)
        self.assertEqual(result["recall"], 1.0)

    def test_issue_with_several_files_matches_any_of_them(self):
        issue = Issue(id="bronze-read", file=["pipelines/inventory.yml", "pipelines/revenue.sql"],
                      severity="high", summary="", patterns=compile_patterns(["bronze"]))
        key = make_key(issue)
        self.assertEqual(score([finding("gold reads bronze", file="pipelines/revenue.sql")], key)["recall"], 1.0)
        self.assertEqual(score([finding("gold reads bronze", file="bi/datasets.yml")], key)["recall"], 0.0)

    def test_patterns_are_case_insensitive_and_search_description(self):
        key = make_key(make_issue("skew", "jobs/job.py", "skew"))
        result = score([finding("Slow join", description="NULL keys cause SKEW")], key)
        self.assertEqual(result["recall"], 1.0)

    def test_one_finding_counts_for_one_issue_only(self):
        key = make_key(make_issue("a", "jobs/job.py", "join"), make_issue("b", "jobs/job.py", "join"))
        result = score([finding("bad join")], key)
        self.assertEqual(len(result["matched"]), 1)
        self.assertEqual(result["recall"], 0.5)

    def test_matching_is_maximal(self):
        key = make_key(make_issue("a", "jobs/job.py", "join", "fan-out"),
                       make_issue("b", "jobs/job.py", "join"))
        findings = [finding("join fan-out"), finding("join on the wrong key")]
        result = score(findings, key)
        self.assertEqual(result["recall"], 1.0)
        self.assertEqual(result["false_positives"], [])


class ScoreTest(unittest.TestCase):
    def setUp(self):
        self.key = make_key(
            make_issue("a", "jobs/job.py", "alpha"),
            make_issue("b", "jobs/job.py", "beta"),
            make_issue("c", "jobs/job.py", "gamma"),
            make_issue("d", "jobs/job.py", "delta"),
            make_issue("e", "jobs/job.py", "epsilon"),
            allowed=[("logging", ["logging"])],
        )

    def test_allowed_findings_are_not_false_positives(self):
        findings = [finding(t) for t in ("alpha", "beta", "gamma", "delta", "epsilon", "add logging")]
        result = score(findings, self.key)
        self.assertEqual(result["false_positives"], [])
        self.assertEqual(result["allowed"][0]["allowed"], "logging")
        self.assertTrue(result["passed"])

    def test_same_issue_reported_twice_is_a_duplicate_not_a_false_positive(self):
        findings = [finding(t) for t in ("alpha", "beta", "gamma", "delta", "epsilon", "alpha again")]
        result = score(findings, self.key)
        self.assertEqual(result["false_positives"], [])
        self.assertEqual(result["duplicates"], [{"finding": 5, "title": "alpha again", "duplicate_of": "a"}])
        self.assertEqual(result["recall"], 1.0)

    def test_credit_goes_to_the_finding_whose_title_names_the_issue(self):
        findings = [finding(t) for t in ("beta", "gamma", "delta", "epsilon")]
        findings.insert(0, finding("Something else", description="mentions alpha in passing"))
        findings.append(finding("alpha"))
        result = score(findings, self.key)
        credited = {m["issue"]: m["title"] for m in result["matched"]}
        self.assertEqual(credited["a"], "alpha")
        self.assertEqual(result["recall"], 1.0)
        self.assertEqual([fp["title"] for fp in result["false_positives"]], ["Something else"])

    def test_duplicate_needs_the_issue_in_its_title(self):
        findings = [finding(t) for t in ("alpha", "beta", "gamma", "delta", "epsilon")]
        findings.append(finding("Unrelated problem", description="unlike alpha, this is something else"))
        result = score(findings, self.key)
        self.assertEqual(result["duplicates"], [])
        self.assertEqual(len(result["false_positives"]), 1)

    def test_duplicate_needs_the_issue_file(self):
        findings = [finding("alpha"), finding("alpha", file="jobs/other.py")]
        result = score(findings, self.key)
        self.assertEqual(result["duplicates"], [])
        self.assertEqual(len(result["false_positives"]), 1)

    def test_passes_at_80_percent_recall(self):
        result = score([finding(t) for t in ("alpha", "beta", "gamma", "delta")], self.key)
        self.assertEqual(result["recall"], 0.8)
        self.assertTrue(result["passed"])

    def test_fails_below_target_recall(self):
        result = score([finding(t) for t in ("alpha", "beta", "gamma")], self.key)
        self.assertFalse(result["passed"])
        self.assertEqual(result["missed"], ["d", "e"])

    def test_fails_with_too_many_false_positives(self):
        findings = [finding(t) for t in ("alpha", "beta", "gamma", "delta", "epsilon", "x", "y", "z")]
        result = score(findings, self.key)
        self.assertEqual(len(result["false_positives"]), 3)
        self.assertFalse(result["passed"])


class RealFixturesTest(unittest.TestCase):
    """An answer made of the planted issues' summaries must score perfectly on every fixture."""

    def test_reference_answers_score_perfectly(self):
        keys = sorted((REPO_ROOT / "fixtures").glob("*/expected.yaml"))
        self.assertTrue(keys, "no fixtures found")
        for path in keys:
            key = load_answer_key(path)
            findings = [{"file": i.files[-1], "title": i.id, "description": i.summary} for i in key.issues]
            with self.subTest(fixture=key.fixture):
                result = score(list(reversed(findings)), key)
                self.assertEqual(result["recall"], 1.0)
                self.assertEqual(result["false_positives"], [])


if __name__ == "__main__":
    unittest.main()
