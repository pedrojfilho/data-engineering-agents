---
name: project-context
description: How agents learn a project's real context - platform, cloud, orchestrator, transformation tool, CI/CD, architecture, governance, environments, configuration conventions, wrappers and monitoring - from a DATA_PLATFORM.md file and the repository itself, without inventing anything. Use at the start of any task in a project, and to create or update DATA_PLATFORM.md.
---

# Project Context

Generic advice is cheap. Useful advice respects **how this project actually works**: its naming, its wrappers, its environments and its procedures. Agents must learn those from the project, never invent them.

## Where agents look, in order

1. `DATA_PLATFORM.md` at the repository root (the format is below).
2. Team rules in `.claude/rules/` (and `CLAUDE.md`), when the project has them: conventions the team adopted for naming, layers, SQL and Python style, deployment and quality. The plugin offers defaults in its `rules/` folder.
3. The repository itself:

| Look for | Tells you |
|---|---|
| `dbt_project.yml`, `packages.yml`, `models/`, `macros/` | dbt layers, naming, macros, target-dependent logic |
| `profiles.yml` **templates** or CI variables (never real secrets) | Adapter and how targets map to environments |
| `dags/`, DAG config YAML, `include/`, `airflow_settings.yaml`, `Dockerfile` (Astronomer) | Orchestrator, DAG structure, config-driven DAG factories |
| `databricks.yml`, `resources/` | Bundle targets, job names, catalogs per environment |
| `azure-pipelines*.yml`, `.github/workflows/`, `cloudbuild.yaml` | CI/CD stages, environments, approvals |
| `terraform/` | Infrastructure, grants, environments |
| Wrapper scripts or notebooks that call dbt or jobs | Parameters, date handling, how the environment is resolved |
| `README.md`, `docs/` | Procedures and conventions |

4. The user. When something cannot be found, ask, or write it down as `TO CONFIRM`.

When sources disagree, **what the project actually does wins over a default**: a team rule that the code does not follow is either outdated or not adopted yet. Follow the code base, point out the difference, and suggest updating the rule or the code; do not rewrite working code only to match a rule.

## DATA_PLATFORM.md format

```markdown
# Data Platform Context

## Stack
| Area | Value |
|---|---|
| Platform | Databricks |
| Cloud | Microsoft Azure |
| Orchestration | Airflow on Astronomer |
| Transformation | dbt (dbt-databricks) |
| CI/CD | Azure DevOps (YAML pipelines) |
| Architecture | Medallion: bronze, silver, gold |
| Governance | Unity Catalog |
| Environments | QA, PROD |
| Configuration | YAML per DAG + wrapper notebooks |
| Monitoring | Azure Log Analytics |

## Environments
| Env | Workspace | Catalog pattern | Deployed by | Approval |
|---|---|---|---|---|
| QA | adb-qa (example) | `<domain>_<layer>_qa` | Azure DevOps stage QA | PR approval |
| PROD | adb-prod (example) | `<domain>_<layer>_prod` | Azure DevOps stage PROD | Release approval |

## Naming conventions
- Catalogs / schemas / tables:
- DAG ids:
- Databricks job names:
- Branches and PR titles:

## Repository map
- DAGs:
- DAG configuration YAML:
- dbt project:
- Wrappers:
- Pipelines:

## Wrappers and entry points
| Wrapper | What it does | Parameters | How it resolves the environment |
|---|---|---|---|

## Deployment procedure
1. ...

## Monitoring and incidents
- Where logs are:
- Alerts and channels:
- Incident process:

## Known pitfalls
- ...

## Owners
| Area | Team |
|---|---|
```

## Rules for the file

- Unknown values are written as `TO CONFIRM`, never guessed.
- No secrets, tokens, connection strings or personal data. Team names, not people.
- Keep it in the repository and change it through PRs, like code.
- Agents must re-read it at the start of each task; it may have changed.

## Checklist

- [ ] `DATA_PLATFORM.md` read, or its absence noted.
- [ ] Team rules (`.claude/rules/`, `CLAUDE.md`) taken into account; conflicts with the code base pointed out.
- [ ] Platform, environments and naming confirmed from files, not assumed.
- [ ] Wrappers and config-driven patterns identified before proposing code.
- [ ] Unknowns listed as `TO CONFIRM` and asked.
