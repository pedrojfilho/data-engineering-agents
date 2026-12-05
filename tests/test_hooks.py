import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = REPO_ROOT / "hooks" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import detect_secrets  # noqa: E402
import guard_production_sql as guard  # noqa: E402
import lint_after_edit as lint  # noqa: E402
from hook_io import read_event  # noqa: E402

# Fake credentials are assembled at runtime so that no secret-like literal sits in the repository.
AWS_KEY = "AKIA" + "Q7" * 8
DATABRICKS_TOKEN = "dapi" + "0a" * 16
GITHUB_TOKEN = "ghp_" + "aB3" * 12
PRIVATE_KEY = "-----BEGIN " + "RSA PRIVATE KEY-----\n" + "MIIE" * 10 + "\n-----END " + "RSA PRIVATE KEY-----"
STRONG_VALUE = "Xk9" + "mPq2Lw7Z"


def assign(key: str, value: str) -> str:
    return key + ' = "' + value + '"'


def bash(command: str, cwd: str | None = None) -> dict:
    return {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": cwd}


def decision(answer: dict | None) -> str | None:
    return answer["hookSpecificOutput"]["permissionDecision"] if answer else None


def reason(answer: dict) -> str:
    return answer["hookSpecificOutput"]["permissionDecisionReason"]


class CleanEnvironment(unittest.TestCase):
    """Each test starts without DE_AGENTS_* settings."""

    def setUp(self):
        clean = {k: v for k, v in os.environ.items() if not k.startswith("DE_AGENTS_")}
        patcher = mock.patch.dict(os.environ, clean, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)


class GuardProductionSqlTest(CleanEnvironment):
    def test_drop_on_production_asks(self):
        answer = guard.decide(bash('bq query --use_legacy_sql=false "DROP TABLE prod_sales.orders"'))
        self.assertEqual(decision(answer), "ask")
        self.assertIn("DROP", reason(answer))

    def test_same_statement_outside_production_passes(self):
        self.assertIsNone(guard.decide(bash('bq query --use_legacy_sql=false "DROP TABLE qa_sales.orders"')))

    def test_reading_production_passes(self):
        self.assertIsNone(guard.decide(bash('bq query "SELECT count(*) FROM prod_sales.orders"')))

    def test_searching_code_passes(self):
        self.assertIsNone(guard.decide(bash('grep -rn "DELETE FROM" models/prod')))

    def test_product_is_not_production(self):
        command = 'databricks api post /api/2.0/sql/statements --json "DELETE FROM sales.product_orders"'
        self.assertIsNone(guard.decide(bash(command)))

    def test_dbt_on_production_target(self):
        self.assertEqual(decision(guard.decide(bash("dbt build --target prod --full-refresh"))), "ask")
        self.assertIsNone(guard.decide(bash("dbt build --target dev --full-refresh")))

    def test_bundle_deploy(self):
        self.assertEqual(decision(guard.decide(bash("databricks bundle deploy -t prod"))), "ask")
        self.assertIsNone(guard.decide(bash("databricks bundle deploy -t dev")))
        self.assertIsNone(guard.decide(bash("databricks bundle validate -t prod")))

    def test_sql_file_passed_to_a_client_is_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "cleanup.sql").write_text("TRUNCATE TABLE prod.sales.orders;\n", encoding="utf-8")
            answer = guard.decide(bash("snowsql -f cleanup.sql", cwd=tmp))
        self.assertEqual(decision(answer), "ask")
        self.assertIn("TRUNCATE", reason(answer))

    def test_mcp_tool_input(self):
        event = {"tool_name": "mcp__warehouse__execute_sql",
                 "tool_input": {"statement": "MERGE INTO prod.gold.sales t USING updates u ON t.id = u.id"}}
        self.assertEqual(decision(guard.decide(event)), "ask")

    def test_other_tools_are_ignored(self):
        event = {"tool_name": "Write", "tool_input": {"file_path": "x.sql", "content": "DROP TABLE prod.x"}}
        self.assertIsNone(guard.decide(event))

    def test_deny_mode(self):
        os.environ["DE_AGENTS_SQL_GUARD"] = "deny"
        answer = guard.decide(bash('snow sql -q "DELETE FROM prod_db.sales.orders WHERE 1=1"'))
        self.assertEqual(decision(answer), "deny")
        self.assertIn("Do not run it", reason(answer))

    def test_off(self):
        os.environ["DE_AGENTS_SQL_GUARD"] = "off"
        self.assertIsNone(guard.decide(bash("databricks bundle destroy -t prod")))

    def test_scope_all_guards_every_environment(self):
        os.environ["DE_AGENTS_SQL_GUARD_SCOPE"] = "all"
        self.assertEqual(decision(guard.decide(bash('psql -c "DROP SCHEMA qa_sales CASCADE"'))), "ask")

    def test_custom_production_pattern(self):
        os.environ["DE_AGENTS_PROD_PATTERN"] = r"\blive_"
        self.assertEqual(decision(guard.decide(bash('psql -c "DROP TABLE live_sales.orders"'))), "ask")
        self.assertIsNone(guard.decide(bash('psql -c "DROP TABLE prod_sales.orders"')))


class DetectSecretsTest(CleanEnvironment):
    def write(self, content: str) -> dict:
        return {"tool_name": "Write", "tool_input": {"file_path": "/repo/jobs/load.py", "content": content}}

    def test_cloud_key_in_a_file_is_denied_and_masked(self):
        answer = detect_secrets.decide(self.write("import os\n" + assign("key", AWS_KEY) + "\n"))
        self.assertEqual(decision(answer), "deny")
        self.assertIn("AWS access key ID", reason(answer))
        self.assertIn("load.py, line 2", reason(answer))
        self.assertNotIn(AWS_KEY, reason(answer))

    def test_token_in_an_edit(self):
        event = {"tool_name": "Edit", "tool_input": {"file_path": "/repo/conf.yml", "old_string": "x",
                                                     "new_string": "token: " + DATABRICKS_TOKEN}}
        self.assertEqual(decision(detect_secrets.decide(event)), "deny")

    def test_token_in_a_multi_edit(self):
        event = {"tool_name": "MultiEdit", "tool_input": {"file_path": "/repo/ci.sh", "edits": [
            {"old_string": "a", "new_string": "b"}, {"old_string": "c", "new_string": GITHUB_TOKEN}]}}
        self.assertEqual(decision(detect_secrets.decide(event)), "deny")

    def test_token_in_a_command(self):
        answer = detect_secrets.decide(bash("export DATABRICKS_TOKEN=" + DATABRICKS_TOKEN))
        self.assertEqual(decision(answer), "deny")
        self.assertIn("the command", reason(answer))

    def test_private_key(self):
        self.assertEqual(decision(detect_secrets.decide(self.write(PRIVATE_KEY))), "deny")

    def test_hard_coded_password_asks(self):
        self.assertEqual(decision(detect_secrets.decide(self.write(assign("password", STRONG_VALUE)))), "ask")

    def test_password_in_connection_url_asks(self):
        url = "postgresql://etl_user:" + STRONG_VALUE + "@db.internal:5432/sales"
        self.assertEqual(decision(detect_secrets.decide(self.write(assign("url", url)))), "ask")

    def test_references_and_placeholders_pass(self):
        for content in (
            assign("password", "${DB_PASSWORD}"),
            "password: \"{{ env_var('DB_PASSWORD') }}\"",
            assign("password", "changeme123"),
            "url = \"postgresql://etl_user:${PASSWORD}@db.internal/sales\"",
            'token = dbutils.secrets.get(scope="etl", key="api-token")',
        ):
            with self.subTest(content=content):
                self.assertIsNone(detect_secrets.decide(self.write(content)))

    def test_ask_mode_never_denies(self):
        os.environ["DE_AGENTS_SECRET_GUARD"] = "ask"
        self.assertEqual(decision(detect_secrets.decide(self.write(AWS_KEY))), "ask")

    def test_off(self):
        os.environ["DE_AGENTS_SECRET_GUARD"] = "off"
        self.assertIsNone(detect_secrets.decide(self.write(AWS_KEY)))


def fake_which(available: set[str]):
    return lambda name: f"/usr/bin/{name}" if name in available else None


class LintAfterEditTest(CleanEnvironment):
    def setUp(self):
        super().setUp()
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        (self.root / ".git").mkdir()
        (self.root / "models").mkdir()
        self.sql = self.root / "models" / "orders.sql"
        self.sql.write_text("select 1\n", encoding="utf-8")
        self.py = self.root / "job.py"
        self.py.write_text("import os\n", encoding="utf-8")

    def test_python_uses_ruff_when_installed(self):
        command = lint.lint_command(self.py, fake_which({"ruff"}))
        self.assertEqual(command[:2], ["/usr/bin/ruff", "check"])
        self.assertIsNone(lint.lint_command(self.py, fake_which(set())))

    def test_sql_needs_a_sqlfluff_config(self):
        self.assertIsNone(lint.lint_command(self.sql, fake_which({"sqlfluff"})))
        (self.root / "pyproject.toml").write_text("[tool.sqlfluff.core]\ndialect = \"databricks\"\n")
        self.assertEqual(lint.lint_command(self.sql, fake_which({"sqlfluff"}))[:2], ["/usr/bin/sqlfluff", "lint"])

    def test_config_search_stops_at_the_repository_root(self):
        self.assertIsNone(lint.find_sqlfluff_config(self.sql))
        (self.root / "models" / ".sqlfluff").write_text("[sqlfluff]\ndialect = bigquery\n")
        self.assertEqual(lint.find_sqlfluff_config(self.sql), self.root / "models" / ".sqlfluff")

    def test_problems_are_reported_to_the_assistant(self):
        run = mock.Mock(return_value=SimpleNamespace(returncode=1, stdout="job.py:1:8: F401 unused import", stderr=""))
        answer = lint.lint(self.py, str(self.root), run=run, which=fake_which({"ruff"}))
        self.assertEqual(answer["decision"], "block")
        self.assertIn("ruff found problems in job.py", answer["reason"])
        self.assertIn("F401", answer["reason"])

    def test_clean_file_and_linter_failures_are_silent(self):
        for code in (0, 2):
            run = mock.Mock(return_value=SimpleNamespace(returncode=code, stdout="x", stderr=""))
            with self.subTest(returncode=code):
                self.assertIsNone(lint.lint(self.py, None, run=run, which=fake_which({"ruff"})))

    def test_long_reports_are_trimmed(self):
        trimmed = lint.trim("\n".join(f"line {i}" for i in range(100)))
        self.assertEqual(len(trimmed.splitlines()), lint.MAX_LINES + 1)
        self.assertIn("60 more line(s)", trimmed)

    def test_missing_file_or_disabled(self):
        self.assertIsNone(lint.decide({"tool_name": "Write", "tool_input": {"file_path": str(self.root / "gone.py")}}))
        os.environ["DE_AGENTS_LINT"] = "off"
        self.assertIsNone(lint.decide({"tool_name": "Write", "tool_input": {"file_path": str(self.py)}}))


class HookProcessTest(unittest.TestCase):
    """The scripts as the assistant runs them: JSON on stdin, JSON on stdout, always exit 0."""

    def run_script(self, script: str, stdin: str, via_wrapper: bool = False) -> subprocess.CompletedProcess:
        command = [sys.executable, str(SCRIPTS / script)]
        if via_wrapper:
            command = [shutil.which("sh"), str(REPO_ROOT / "hooks" / "run-python.sh"), str(SCRIPTS / script)]
        env = {k: v for k, v in os.environ.items() if not k.startswith("DE_AGENTS_")}
        return subprocess.run(command, input=stdin, capture_output=True, text=True, env=env, timeout=60)

    def test_guard_answers_with_json(self):
        result = self.run_script("guard_production_sql.py", json.dumps(bash("databricks bundle destroy -t prod")))
        self.assertEqual(result.returncode, 0)
        self.assertEqual(decision(json.loads(result.stdout)), "ask")

    def test_invalid_input_is_ignored(self):
        for script in ("guard_production_sql.py", "detect_secrets.py", "lint_after_edit.py"):
            with self.subTest(script=script):
                result = self.run_script(script, "not json")
                self.assertEqual((result.returncode, result.stdout), (0, ""))

    @unittest.skipUnless(shutil.which("sh"), "needs a POSIX shell")
    def test_wrapper_finds_python(self):
        result = self.run_script("guard_production_sql.py", json.dumps(bash("terraform destroy -var-file=prod.tfvars")),
                                 via_wrapper=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(decision(json.loads(result.stdout)), "ask")

    def test_read_event_accepts_utf8_bytes(self):
        event = read_event(io.BytesIO(json.dumps({"tool_name": "Bash", "x": "café"}).encode("utf-8")))
        self.assertEqual(event["tool_name"], "Bash")


class HooksConfigTest(unittest.TestCase):
    def setUp(self):
        self.config = json.loads((REPO_ROOT / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]

    def matcher_for(self, event: str, script: str) -> re.Pattern:
        for group in self.config[event]:
            if any(script in h["command"] for h in group["hooks"]):
                return re.compile(group["matcher"])
        self.fail(f"{script} not configured for {event}")

    def test_guard_runs_on_bash_and_mcp_tools_only(self):
        matcher = self.matcher_for("PreToolUse", "guard_production_sql.py")
        for tool, expected in (("Bash", True), ("mcp__warehouse__execute_sql", True),
                               ("BashOutput", False), ("Write", False)):
            with self.subTest(tool=tool):
                self.assertEqual(bool(matcher.search(tool)), expected)

    def test_secrets_and_lint_cover_file_edits(self):
        secrets = self.matcher_for("PreToolUse", "detect_secrets.py")
        lint_matcher = self.matcher_for("PostToolUse", "lint_after_edit.py")
        for tool in ("Write", "Edit", "MultiEdit"):
            with self.subTest(tool=tool):
                self.assertTrue(secrets.search(tool))
                self.assertTrue(lint_matcher.search(tool))
        self.assertTrue(secrets.search("Bash"))
        self.assertFalse(lint_matcher.search("Read"))


if __name__ == "__main__":
    unittest.main()
