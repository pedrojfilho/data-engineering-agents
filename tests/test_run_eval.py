import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "evals"))

from run_eval import DEFAULT_REQUEST, build_command, build_prompt  # noqa: E402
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


if __name__ == "__main__":
    unittest.main()
