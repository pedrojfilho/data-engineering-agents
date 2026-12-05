import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "evals"))

from run_eval import DEFAULT_REQUEST, build_command, build_prompt, summary_text  # noqa: E402
from scoring import load_answer_key  # noqa: E402


class BuildPromptTest(unittest.TestCase):
    def test_default_request_is_a_review(self):
        prompt = build_prompt()
        self.assertTrue(prompt.startswith(DEFAULT_REQUEST))
        self.assertIn('{"findings"', prompt)

    def test_fixture_request_replaces_the_default(self):
        prompt = build_prompt("Investigate the failed run of the job.")
        self.assertTrue(prompt.startswith("Investigate the failed run of the job."))
        self.assertNotIn(DEFAULT_REQUEST, prompt)
        self.assertIn('{"findings"', prompt)

    def test_command_passes_the_prompt(self):
        command = build_command("claude", "dataops-sre", None, 40, "the prompt")
        self.assertEqual(command[command.index("-p") + 1], "the prompt")

    def test_every_fixture_request_builds_a_prompt(self):
        for key_path in sorted((REPO_ROOT / "fixtures").glob("*/expected.yaml")):
            with self.subTest(fixture=key_path.parent.name):
                request = load_answer_key(key_path).request
                prompt = build_prompt(request)
                self.assertTrue(prompt.startswith(request or DEFAULT_REQUEST))


class SummaryTest(unittest.TestCase):
    def test_summary_totals_recall_passes_and_cost(self):
        passed = {"recall": 1.0, "missed": [], "false_positives": [], "passed": True,
                  "matched": {"a": 0, "b": 1}, "issues": 2}
        failed = {"recall": 0.5, "missed": ["d"], "false_positives": [{"title": "x"}] * 3, "passed": False,
                  "matched": {"c": 0}, "issues": 2}
        results = [
            {"fixture": "f1", "agent": "a1", "model": "sonnet", "score": passed, "cost_usd": 0.5, "duration_s": 60},
            {"fixture": "f2", "agent": "a2", "model": "sonnet", "score": failed, "cost_usd": 0.25, "duration_s": 30},
            {"fixture": "f3", "agent": "a3", "model": "sonnet", "score": None, "error": "timeout after 900s"},
        ]
        text = summary_text(results)
        self.assertIn("Model: sonnet", text)
        self.assertIn("| f1 | a1 | 100% | - | 0 | pass | 0.50 | 60 |", text)
        self.assertIn("| f2 | a2 | 50% | d | 3 | fail | 0.25 | 30 |", text)
        self.assertIn("error: timeout after 900s", text)
        self.assertIn("Overall recall: 3/4 (75%); false positives: 3; runs passed: 1/3", text)
        self.assertIn("Total cost: 0.75 USD", text)


if __name__ == "__main__":
    unittest.main()
