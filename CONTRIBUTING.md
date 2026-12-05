# Contributing

Thanks for helping data engineers work better with AI agents!

## Ground rules

1. **Synthetic data only.** Never commit code, logs, table names, credentials or data from a real company or client. Fixtures must be invented.
2. **One change per PR.** A new agent, a new skill or a fix. Small PRs get reviewed faster.
3. **Every agent needs a test.** From Phase 2 on, a new agent must come with a fixture and an eval (see [`docs/ROADMAP.md`](docs/ROADMAP.md)).
4. **English for agents and skills**, so they work for everyone. Docs may also have a Portuguese version.

## Adding an agent

1. Copy [`docs/templates/agent-template.md`](docs/templates/agent-template.md) to `agents/<agent-name>.md`.
2. The `name` in the frontmatter must match the file name.
3. Write a `description` that says **when** to use the agent (it is how the assistant decides to call it).
4. Give it only the `tools` it needs. Reviewers usually need `Read, Grep, Glob` only.

## Adding a skill

1. Copy [`docs/templates/skill-template.md`](docs/templates/skill-template.md) to `skills/<skill-name>/SKILL.md`.
2. The `name` in the frontmatter must match the folder name.

## Before opening a PR

```bash
python scripts/validate_structure.py
python -m unittest discover -s tests
```

CI runs the same checks plus a secret scan on every pull request.

## Branches and commits

- Branch from `main`: `feat/<topic>`, `fix/<topic>`, `docs/<topic>`.
- Use clear commit messages in the imperative: `Add dbt-reviewer agent`.
