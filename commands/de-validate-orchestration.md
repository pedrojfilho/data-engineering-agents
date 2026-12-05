---
description: Validate DAGs or jobs before QA or PROD - definition, parameters, environment-specific references, dependencies against lineage, idempotency - and produce a dependency map and a pre-deployment checklist.
argument-hint: "[DAG file, DAG config YAML, job definition or folder] [environment: qa|prod]"
---

# Validate orchestration

Target: $ARGUMENTS (if empty, the DAGs and job definitions changed on the current branch compared with `main`; ask which environment is being prepared if it is not given).

## Steps

1. **Context.** Read `DATA_PLATFORM.md` if it exists. Identify the orchestrator and deployment (Airflow, Astronomer, Composer, Lakeflow Jobs), the environment config files, and how existing DAGs in the repository are structured.

2. **Delegate** to the `orchestration-engineer` agent to:
   - parse and check each DAG or job definition;
   - validate required parameters and environment-specific references (job names, connections, catalogs, tables) for the target environment;
   - build the dependency map with the `lineage-and-dependencies` skill and check that every input has a producer that runs before it or triggers it;
   - check idempotency and backfill safety.

3. If dbt models are run by these DAGs, ask the `dbt-engineer` agent to confirm the targets and variables the tasks pass to dbt.

## Report format

```
## Orchestration validation: <scope> → <environment>

### Dependency map
| Table | Producer | Trigger | Consumers |
<text diagram>

### Findings
| Severity | Where | Problem | Fix | How to confirm |

### Pre-deployment checklist (<environment>)
- [x] / [ ] ...
```

Read-only: never trigger, clear, pause or unpause runs. Do not change any file unless the user asks for the fixes.
