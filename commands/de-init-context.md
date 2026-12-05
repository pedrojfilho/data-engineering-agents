---
description: Draft or update DATA_PLATFORM.md by reading the repository - stack, environments, naming, repository map, wrappers, deployment and monitoring - marking anything not found as TO CONFIRM instead of guessing.
argument-hint: "[optional: repository path]"
---

# Create or update the project context

Target: $ARGUMENTS (if empty, the current repository).

## Steps

1. If `DATA_PLATFORM.md` exists, read it: this run updates it instead of replacing it.

2. **Scan the repository** as described in the `project-context` skill: dbt project and macros, DAGs and their config YAML, bundle and job definitions, CI/CD pipelines, Terraform, wrapper scripts or notebooks, README and docs. Do not open files that hold real credentials (for example a real `profiles.yml` or `.env`).

3. **Fill the template** from the `project-context` skill with what the files show. For every value, keep a short note of the file it came from. Anything not found is written as `TO CONFIRM`.

4. **Show the draft** to the user with:
   - the values found and their source files;
   - the list of `TO CONFIRM` items as questions.

5. Write `DATA_PLATFORM.md` only after the user confirms or corrects the draft. Never include secrets, tokens, connection strings or personal names.

6. **Team rules**: if the project has no `.claude/rules/`, mention that the plugin offers default rules for naming, layers, SQL and PySpark style, dbt, deployment, data quality and security (the `rules/` folder of [data-engineering-agents](https://github.com/pedrojfilho/data-engineering-agents/tree/main/rules)). List the conventions found in step 2 that differ from those defaults, so the team can adapt the rules before copying them. Do not create rule files unless the user asks.
