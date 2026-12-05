import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "evals"))

from run_eval import (  # noqa: E402
    DEFAULT_REQUEST,
    build_command,
    build_prompt,
    models_used,
    rescore,
    results_folder,
    summary_text,
)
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
        self.assertIn("| f1 | a1 | 100% | - | 0 | 0 | pass | 0.50 | 60 |", text)
        self.assertIn("| f2 | a2 | 50% | d | 3 | 0 | fail | 0.25 | 30 |", text)
        self.assertIn("error: timeout after 900s", text)
        self.assertIn("Overall recall: 3/4 (75%); false positives: 3; runs passed: 1/3", text)
        self.assertIn("Total cost: 0.75 USD", text)
        self.assertNotIn("## Spread", text)

    def test_summary_names_the_models_that_answered(self):
        result = {"fixture": "f1", "agent": "a1", "model": "opus", "models": ["claude-opus-5-5"],
                  "score": None, "error": "x"}
        self.assertIn("Model: opus (claude-opus-5-5)", summary_text([result]))

    def test_repeated_runs_show_the_spread(self):
        def score(missed, false_positives):
            return {"recall": (2 - len(missed)) / 2, "missed": missed,
                    "false_positives": [{"title": "x"}] * false_positives,
                    "passed": not missed and false_positives <= 2,
                    "matched": {name: 0 for name in ("a", "b") if name not in missed}, "issues": 2}
        results = [
            {"fixture": "f1", "agent": "a1", "model": "haiku", "run": 1, "score": score([], 0)},
            {"fixture": "f1", "agent": "a1", "model": "haiku", "run": 2, "score": score(["b"], 3)},
            {"fixture": "f1", "agent": "a1", "model": "haiku", "run": 3, "score": None, "error": "timeout"},
        ]
        text = summary_text(results)
        self.assertIn("| f1 | a1 | 2 | 50% | b | 3 | 0 | fail |", text)
        self.assertIn("| 1 | 2/2 | 0 | 1/1 | 0 |", text)
        self.assertIn("| 2 | 1/2 | 3 | 0/1 | 0 |", text)
        self.assertIn("| 3 | 0/0 | 0 | 0/1 | 1 |", text)
        self.assertIn("| f1 | a1 | 3 | 50% | b (1) | 0-3 | 1/3 |", text)


class ResultsFolderTest(unittest.TestCase):
    def test_folders_are_named_by_model_and_never_shared(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = results_folder("opus", results_root=Path(tmp))
            second = results_folder("opus", results_root=Path(tmp))
            odd = results_folder("claude-opus-5-5[1m]", results_root=Path(tmp))
            self.assertTrue(first.name.endswith("-opus"))
            self.assertNotEqual(first, second)
            self.assertTrue(second.is_dir())
            self.assertTrue(odd.name.endswith("-claude-opus-5-5_1m_"))


class ModelsUsedTest(unittest.TestCase):
    def test_most_expensive_model_first(self):
        output = {"modelUsage": {"claude-haiku-5-5": {"costUSD": 0.001}, "claude-opus-5-5": {"costUSD": 0.2}}}
        self.assertEqual(models_used(output), ["claude-opus-5-5", "claude-haiku-5-5"])

    def test_missing_usage(self):
        self.assertEqual(models_used({}), [])


class RescoreTest(unittest.TestCase):
    def test_saved_answers_are_scored_with_the_current_keys(self):
        key = load_answer_key(REPO_ROOT / "fixtures" / "join-fanout-scd2" / "expected.yaml")
        findings = [{"file": issue.files[0], "title": issue.id, "description": issue.summary} for issue in key.issues]
        answer = "Review done.\n\n```json\n" + json.dumps({"findings": findings}) + "\n```\n"
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "old-run"
            source.mkdir()
            saved = {"fixture": "join-fanout-scd2", "agent": "data-modeler", "model": "sonnet", "run": 2,
                     "models": ["claude-sonnet-5-5"], "answer": answer, "cost_usd": 0.1, "duration_s": 50,
                     "score": {"recall": 0.0}}
            (source / "join-fanout-scd2__data-modeler__2.json").write_text(json.dumps(saved), encoding="utf-8")
            (source / "summary.md").write_text("old summary", encoding="utf-8")

            folder, results = rescore(source, results_root=Path(tmp) / "results")

            self.assertEqual(len(results), 1)
            self.assertEqual(results[0]["score"]["recall"], 1.0)
            self.assertEqual(results[0]["rescored_from"], "old-run")
            self.assertEqual(results[0]["cost_usd"], 0.1)
            self.assertEqual(results[0]["run"], 2)
            self.assertEqual(results[0]["models"], ["claude-sonnet-5-5"])
            self.assertTrue((folder / "summary.md").is_file())
            self.assertTrue((folder / "join-fanout-scd2__data-modeler__2.json").is_file())


if __name__ == "__main__":
    unittest.main()
