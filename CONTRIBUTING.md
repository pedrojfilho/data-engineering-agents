# Contributing

Thanks for helping data engineers work better with AI agents!

## Ground rules

1. **Synthetic data only.** Never commit code, logs, table names, credentials or data from a real company or client. Fixtures must be invented.
2. **One change per PR.** A new agent, a new skill or a fix. Small PRs get reviewed faster.
3. **Every new agent needs a test.** List it in the `agents` of a fixture with planted issues it should find (see [`fixtures/README.md`](fixtures/README.md) and [`evals/README.md`](evals/README.md)).
4. **English for agents and skills**, so they work for everyone. Docs may also have a Portuguese version.
5. **Generic, not project-specific.** Agents must not hard-code any company's conventions. Project-specific facts come from the user's `DATA_PLATFORM.md` (see the `project-context` skill).
6. **Agents follow the working method.** Each agent has a `## How you work` section with the six steps of the `working-method` skill.

## Adding an agent

1. Create `agents/<agent-name>.md` starting with this frontmatter:

   ```markdown
   ---
   name: agent-name
   description: What the agent does and when to use it.
   tools: Read, Grep, Glob
   model: sonnet
   ---
   ```

2. The `name` must match the file name (kebab-case). `model` is one of `sonnet`, `opus`, `haiku`, `inherit`.
3. Write a `description` that says **when** to use the agent (it is how the assistant decides to call it).
4. Give it only the `tools` it needs. Reviewers usually need `Read, Grep, Glob` only.
5. Point to related skills with the sentence ``Use the skill `skill-name` for reference patterns.`` The validator checks that those skills exist.

## Adding a skill

1. Create `skills/<skill-name>/SKILL.md` starting with this frontmatter:

   ```markdown
   ---
   name: skill-name
   description: What knowledge the skill provides and when to load it.
   ---
   ```

2. The `name` must match the folder name.

## Adding a command

1. Create `commands/<command-name>.md` (kebab-case, prefixed with `de-`) with a `description` and an optional `argument-hint` in the frontmatter.
2. Use `$ARGUMENTS` for what the user types after the command, and say which agents to call.

## Adding a fixture

1. Create `fixtures/<fixture-name>/project/` with a small synthetic project and its `DATA_PLATFORM.md`.
2. Write `fixtures/<fixture-name>/expected.yaml` with the planted issues, allowed findings and decoys, plus a `request` when the agent is asked for something other than a review.
3. Keep hints out of the project files: no comments that point at the planted issues.
4. Run the agent on it with `python evals/run_eval.py --fixture <fixture-name>` and adjust the patterns if the agent describes an issue in words they do not cover.

## Adding a hook

1. Put the script in `hooks/scripts/` (Python, standard library only) and register it in `hooks/hooks.json` with the command `sh "${CLAUDE_PLUGIN_ROOT}/hooks/run-python.sh" "${CLAUDE_PLUGIN_ROOT}/hooks/scripts/<script>.py"`.
2. A hook reads the event as JSON on stdin, answers with JSON on stdout and always exits 0. It must never break a session: ignore input it does not understand and skip when a tool it needs is missing.
3. Give it an environment variable to turn it off, document it in [`hooks/README.md`](hooks/README.md) and test it in `tests/test_hooks.py`. Never write realistic credentials in tests: assemble fake values at run time, or the secret scan will (rightly) fail.

## Adding a rule

1. Create `rules/<rule-name>.md` with a `# ` title. Add `paths:` frontmatter with globs only when the rule is about certain files (SQL, Python, dbt); without it, the rule loads in every session, so keep it short.
2. Write conventions a team can adopt or change, not facts about a project, and keep them consistent with the skills that cover the same topic.
3. List it in the table of [`rules/README.md`](rules/README.md); the structure validator checks the frontmatter, the title and the listing.

## Before opening a PR

```bash
pip install -r requirements-dev.txt
python scripts/validate_structure.py
python scripts/validate_fixtures.py
python -m unittest discover -s tests
```

CI runs the same checks plus a secret scan on every pull request.

## Branches and commits

- Branch from `main`: `feat/<topic>`, `fix/<topic>`, `docs/<topic>`.
- Use clear commit messages in the imperative: `Add dbt-reviewer agent`.
