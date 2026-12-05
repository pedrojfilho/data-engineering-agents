import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from validate_fixtures import validate  # noqa: E402

GOOD_KEY = """fixture: sample-fixture
description: A sample fixture used in tests only.
agents:
  - sample-agent
issues:
  - id: collect-to-driver
    file: jobs/job.py
    severity: high
    summary: collect() brings the whole table to the driver.
    match:
      - 'collect'
      - 'driver'
allowed_findings:
  - id: logging
    match: ['logging']
decoys:
  - file: jobs/job.py
    note: The broadcast join is intended.
"""


class FixtureRepo:
    def __init__(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "agents").mkdir()
        (self.root / "agents" / "sample-agent.md").write_text("---\nname: sample-agent\n---\n")

    def add_fixture(self, name: str = "sample-fixture", key: str | None = GOOD_KEY,
                    files: dict[str, str] | None = None) -> Path:
        folder = self.root / "fixtures" / name
        project = folder / "project"
        for relative, content in (files if files is not None else {"jobs/job.py": "rows = df.collect()\n"}).items():
            path = project / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
        if key is not None:
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "expected.yaml").write_text(key)
        return folder

    def cleanup(self) -> None:
        self._tmp.cleanup()


class ValidateFixturesTest(unittest.TestCase):
    def setUp(self):
        self.repo = FixtureRepo()

    def tearDown(self):
        self.repo.cleanup()

    def errors(self) -> list[str]:
        errors, _ = validate(self.repo.root)
        return errors

    def assertHasError(self, fragment: str):
        errors = self.errors()
        self.assertTrue(any(fragment in e for e in errors), f"'{fragment}' not in {errors}")

    def test_good_fixture_passes(self):
        self.repo.add_fixture()
        errors, counts = validate(self.repo.root)
        self.assertEqual(errors, [])
        self.assertEqual(counts, {"fixtures": 1, "issues": 1})

    def test_missing_answer_key(self):
        self.repo.add_fixture(key=None)
        self.assertHasError("missing expected.yaml")

    def test_fixture_name_must_match_folder(self):
        self.repo.add_fixture(name="other-name")
        self.assertHasError("'fixture' must be 'other-name'")

    def test_unknown_agent(self):
        self.repo.add_fixture(key=GOOD_KEY.replace("- sample-agent", "- ghost-agent"))
        self.assertHasError("unknown agent 'ghost-agent'")

    def test_issue_file_must_exist(self):
        self.repo.add_fixture(key=GOOD_KEY.replace("file: jobs/job.py\n    severity", "file: jobs/missing.py\n    severity"))
        self.assertHasError("file 'jobs/missing.py' not found")

    def test_issue_may_list_several_files(self):
        self.repo.add_fixture(
            key=GOOD_KEY.replace("file: jobs/job.py\n    severity", "file: [jobs/job.py, jobs/other.py]\n    severity"),
            files={"jobs/job.py": "rows = df.collect()\n", "jobs/other.py": "x = 1\n"})
        self.assertEqual(self.errors(), [])

    def test_every_listed_file_must_exist(self):
        self.repo.add_fixture(
            key=GOOD_KEY.replace("file: jobs/job.py\n    severity", "file: [jobs/job.py, jobs/gone.py]\n    severity"))
        self.assertHasError("file 'jobs/gone.py' not found")

    def test_invalid_pattern(self):
        self.repo.add_fixture(key=GOOD_KEY.replace("- 'driver'", "- 'driver('"))
        self.assertHasError("invalid pattern")

    def test_summary_must_match_its_patterns(self):
        self.repo.add_fixture(key=GOOD_KEY.replace(
            "summary: collect() brings the whole table to the driver.",
            "summary: The job is slow."))
        self.assertHasError("summary does not match")

    def test_invalid_severity(self):
        self.repo.add_fixture(key=GOOD_KEY.replace("severity: high", "severity: critical"))
        self.assertHasError("'severity' must be one of")

    def test_duplicate_ids(self):
        self.repo.add_fixture(key=GOOD_KEY.replace("- id: logging", "- id: collect-to-driver"))
        self.assertHasError("duplicate id 'collect-to-driver'")

    def test_unknown_key_is_reported(self):
        self.repo.add_fixture(key=GOOD_KEY + "expected_recall: 0.9\n")
        self.assertHasError("unknown key(s) expected_recall")

    def test_request_is_optional_text(self):
        self.repo.add_fixture(key=GOOD_KEY + "request: Investigate the failed run of the job.\n")
        self.assertEqual(self.errors(), [])

    def test_empty_request_is_reported(self):
        self.repo.add_fixture(key=GOOD_KEY + "request: ''\n")
        self.assertHasError("'request' must be a non-empty string")

    def test_answer_key_must_not_be_inside_project(self):
        self.repo.add_fixture(files={"jobs/job.py": "x = 1\n", "expected.yaml": "leak"})
        self.assertHasError("must not contain an answer key")

    def test_empty_project(self):
        self.repo.add_fixture(files={})
        self.assertHasError("missing or empty project/")


if __name__ == "__main__":
    unittest.main()
