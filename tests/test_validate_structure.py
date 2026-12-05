import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from validate_structure import parse_frontmatter, validate  # noqa: E402

GOOD_AGENT = """---
name: sample-reviewer
description: Reviews sample pipelines for correctness and cost issues.
tools: Read, Grep, Glob
model: sonnet
---

# Sample reviewer
"""

GOOD_SKILL = """---
name: sample-skill
description: Patterns for a sample topic, used in tests only.
---

# Sample skill
"""

GOOD_COMMAND = """---
description: Runs a sample review used in tests only.
argument-hint: "[path]"
---

# Sample command
"""


class RepoFixture:
    def __init__(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        plugin = self.root / ".claude-plugin"
        plugin.mkdir()
        (plugin / "plugin.json").write_text(
            json.dumps({"name": "x", "version": "0.1.0", "description": "d"}), encoding="utf-8"
        )
        (plugin / "marketplace.json").write_text(
            json.dumps({"name": "x", "owner": {"name": "o"}, "plugins": []}), encoding="utf-8"
        )
        (self.root / "agents").mkdir()
        (self.root / "skills").mkdir()
        (self.root / "commands").mkdir()

    def add_command(self, filename: str, content: str) -> None:
        (self.root / "commands" / filename).write_text(content, encoding="utf-8")

    def add_agent(self, filename: str, content: str) -> None:
        (self.root / "agents" / filename).write_text(content, encoding="utf-8")

    def add_skill(self, folder: str, content: str | None) -> None:
        skill_dir = self.root / "skills" / folder
        skill_dir.mkdir()
        if content is not None:
            (skill_dir / "SKILL.md").write_text(content, encoding="utf-8")

    def cleanup(self) -> None:
        self._tmp.cleanup()


class ParseFrontmatterTest(unittest.TestCase):
    def test_parses_keys(self):
        meta = parse_frontmatter(GOOD_AGENT)
        self.assertEqual(meta["name"], "sample-reviewer")
        self.assertEqual(meta["model"], "sonnet")

    def test_missing_frontmatter(self):
        self.assertIsNone(parse_frontmatter("# no frontmatter"))

    def test_unclosed_frontmatter(self):
        self.assertIsNone(parse_frontmatter("---\nname: x\n"))


class ValidateTest(unittest.TestCase):
    def setUp(self):
        self.repo = RepoFixture()

    def tearDown(self):
        self.repo.cleanup()

    def test_empty_repo_is_valid(self):
        errors, counts = validate(self.repo.root)
        self.assertEqual(errors, [])
        self.assertEqual(counts, {"agents": 0, "skills": 0, "commands": 0, "hooks": 0, "rules": 0})

    def test_valid_agent_and_skill(self):
        self.repo.add_agent("sample-reviewer.md", GOOD_AGENT)
        self.repo.add_skill("sample-skill", GOOD_SKILL)
        errors, counts = validate(self.repo.root)
        self.assertEqual(errors, [])
        self.assertEqual(counts, {"agents": 1, "skills": 1, "commands": 0, "hooks": 0, "rules": 0})

    def test_agent_readme_is_ignored(self):
        self.repo.add_agent("README.md", "# Agents")
        errors, _ = validate(self.repo.root)
        self.assertEqual(errors, [])

    def test_agent_name_must_match_file(self):
        self.repo.add_agent("other-name.md", GOOD_AGENT)
        errors, _ = validate(self.repo.root)
        self.assertTrue(any("must match file name" in e for e in errors))

    def test_agent_unknown_tool_and_model(self):
        bad = GOOD_AGENT.replace("Read, Grep, Glob", "Read, Teleport").replace("sonnet", "gpt")
        self.repo.add_agent("sample-reviewer.md", bad)
        errors, _ = validate(self.repo.root)
        self.assertTrue(any("unknown tools" in e for e in errors))
        self.assertTrue(any("model 'gpt'" in e for e in errors))

    def test_agent_short_description(self):
        bad = GOOD_AGENT.replace(
            "Reviews sample pipelines for correctness and cost issues.", "Short"
        )
        self.repo.add_agent("sample-reviewer.md", bad)
        errors, _ = validate(self.repo.root)
        self.assertTrue(any("description" in e for e in errors))

    def test_skill_without_skill_md(self):
        self.repo.add_skill("empty-skill", None)
        errors, _ = validate(self.repo.root)
        self.assertTrue(any("missing SKILL.md" in e for e in errors))

    def test_skill_name_must_match_folder(self):
        self.repo.add_skill("another-skill", GOOD_SKILL)
        errors, _ = validate(self.repo.root)
        self.assertTrue(any("must match folder name" in e for e in errors))

    def test_invalid_manifest_json(self):
        (self.repo.root / ".claude-plugin" / "plugin.json").write_text("{bad", encoding="utf-8")
        errors, _ = validate(self.repo.root)
        self.assertTrue(any("invalid JSON" in e for e in errors))

    def test_valid_command(self):
        self.repo.add_command("de-sample.md", GOOD_COMMAND)
        errors, counts = validate(self.repo.root)
        self.assertEqual(errors, [])
        self.assertEqual(counts["commands"], 1)

    def test_command_without_description(self):
        self.repo.add_command("de-sample.md", "---\nargument-hint: x\n---\n# Sample")
        errors, _ = validate(self.repo.root)
        self.assertTrue(any("description" in e for e in errors))

    def test_command_name_must_be_kebab_case(self):
        self.repo.add_command("De_Sample.md", GOOD_COMMAND)
        errors, _ = validate(self.repo.root)
        self.assertTrue(any("kebab-case" in e for e in errors))

    def test_command_references_existing_agent(self):
        self.repo.add_agent("sample-reviewer.md", GOOD_AGENT)
        self.repo.add_command(
            "de-sample.md",
            GOOD_COMMAND + "\n- `sample-reviewer`: reviews.\nDelegate to the `sample-reviewer` agent.\n",
        )
        errors, _ = validate(self.repo.root)
        self.assertEqual(errors, [])

    def test_command_references_unknown_agent(self):
        self.repo.add_agent("sample-reviewer.md", GOOD_AGENT)
        self.repo.add_command(
            "de-sample.md", GOOD_COMMAND + "\n- `ghost-reviewer`: reviews.\nAsk the `other-ghost` agent.\n"
        )
        errors, _ = validate(self.repo.root)
        self.assertEqual(
            sorted(e.split("'")[1] for e in errors), ["ghost-reviewer", "other-ghost"]
        )

    def test_agent_references_existing_skill(self):
        self.repo.add_skill("sample-skill", GOOD_SKILL)
        self.repo.add_agent(
            "sample-reviewer.md", GOOD_AGENT + "\n- Use the skill `sample-skill` for reference patterns.\n"
        )
        errors, _ = validate(self.repo.root)
        self.assertEqual(errors, [])

    def test_agent_references_unknown_skill(self):
        self.repo.add_skill("sample-skill", GOOD_SKILL)
        self.repo.add_agent(
            "sample-reviewer.md",
            GOOD_AGENT + "\n- Use the skills `sample-skill` and `ghost-skill` for reference patterns.\n",
        )
        errors, _ = validate(self.repo.root)
        self.assertEqual(len(errors), 1)
        self.assertIn("unknown skill 'ghost-skill'", errors[0])


class ValidateHooksTest(unittest.TestCase):
    def setUp(self):
        self.repo = RepoFixture()
        (self.repo.root / "hooks" / "scripts").mkdir(parents=True)
        (self.repo.root / "hooks" / "scripts" / "guard.py").write_text("", encoding="utf-8")

    def tearDown(self):
        self.repo.cleanup()

    def write_hooks(self, event="PreToolUse", matcher="Bash", script="hooks/scripts/guard.py"):
        config = {"hooks": {event: [{"matcher": matcher, "hooks": [
            {"type": "command", "command": f'python "${{CLAUDE_PLUGIN_ROOT}}/{script}"'}]}]}}
        (self.repo.root / "hooks" / "hooks.json").write_text(json.dumps(config), encoding="utf-8")

    def test_valid_hooks(self):
        self.write_hooks(matcher="^(Bash|mcp__.*)$")
        errors, counts = validate(self.repo.root)
        self.assertEqual(errors, [])
        self.assertEqual(counts["hooks"], 1)

    def test_missing_script(self):
        self.write_hooks(script="hooks/scripts/missing.py")
        errors, _ = validate(self.repo.root)
        self.assertTrue(any("missing file 'hooks/scripts/missing.py'" in e for e in errors))

    def test_unknown_event(self):
        self.write_hooks(event="BeforeToolUse")
        errors, _ = validate(self.repo.root)
        self.assertTrue(any("unknown hook event 'BeforeToolUse'" in e for e in errors))

    def test_invalid_matcher(self):
        self.write_hooks(matcher="^(Bash")
        errors, _ = validate(self.repo.root)
        self.assertTrue(any("invalid matcher" in e for e in errors))

    def test_invalid_json(self):
        (self.repo.root / "hooks" / "hooks.json").write_text("{bad", encoding="utf-8")
        errors, _ = validate(self.repo.root)
        self.assertTrue(any("invalid JSON" in e for e in errors))


SCOPED_RULE = '---\npaths:\n  - "**/*.sql"\n---\n\n# SQL style\n\n- Explicit join types.\n'


class ValidateRulesTest(unittest.TestCase):
    def setUp(self):
        self.repo = RepoFixture()
        (self.repo.root / "rules").mkdir()

    def tearDown(self):
        self.repo.cleanup()

    def add_rule(self, filename: str, content: str, listed: bool = True) -> None:
        (self.repo.root / "rules" / filename).write_text(content, encoding="utf-8")
        readme = self.repo.root / "rules" / "README.md"
        existing = readme.read_text(encoding="utf-8") if readme.is_file() else "# Rules\n"
        if listed:
            readme.write_text(existing + f"- [{filename}]({filename})\n", encoding="utf-8")

    def errors(self) -> list[str]:
        errors, _ = validate(self.repo.root)
        return errors

    def assertHasError(self, fragment: str):
        errors = self.errors()
        self.assertTrue(any(fragment in e for e in errors), f"'{fragment}' not in {errors}")

    def test_rule_loaded_always_and_scoped_rule_are_valid(self):
        self.add_rule("naming.md", "# Naming\n\n- snake_case.\n")
        self.add_rule("sql-style.md", SCOPED_RULE)
        errors, counts = validate(self.repo.root)
        self.assertEqual(errors, [])
        self.assertEqual(counts["rules"], 2)

    def test_inline_paths_are_accepted(self):
        self.add_rule("sql-style.md", '---\npaths: "**/*.sql, **/*.ddl"\n---\n\n# SQL style\n')
        self.assertEqual(self.errors(), [])

    def test_unknown_frontmatter_key(self):
        self.add_rule("sql-style.md", SCOPED_RULE.replace("paths:", "description: x\npaths:"))
        self.assertHasError("unknown frontmatter key(s) description")

    def test_frontmatter_without_paths(self):
        self.add_rule("sql-style.md", "---\n---\n\n# SQL style\n")
        self.assertHasError("frontmatter without 'paths'")

    def test_empty_paths(self):
        self.add_rule("sql-style.md", "---\npaths:\n---\n\n# SQL style\n")
        self.assertHasError("'paths' must list at least one glob")

    def test_unclosed_frontmatter(self):
        self.add_rule("sql-style.md", '---\npaths:\n  - "**/*.sql"\n# SQL style\n')
        self.assertHasError("frontmatter is not closed")

    def test_missing_title(self):
        self.add_rule("naming.md", "- snake_case.\n")
        self.assertHasError("missing a '# ' title")

    def test_rule_must_be_listed_in_readme(self):
        self.add_rule("naming.md", "# Naming\n", listed=False)
        self.assertHasError("not listed in rules/README.md")

    def test_file_name_must_be_kebab_case(self):
        self.add_rule("SQL_Style.md", "# SQL style\n")
        self.assertHasError("file name must be kebab-case")


if __name__ == "__main__":
    unittest.main()
