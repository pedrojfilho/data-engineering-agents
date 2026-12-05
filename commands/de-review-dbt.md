---
description: Review a dbt project or a set of dbt models - structure, references, incremental logic, SCD, macros, tests, contracts, environment resolution and modeling - consolidated into one report.
argument-hint: "[dbt project path, model folder or model names]"
---

# Review dbt

Target: $ARGUMENTS (if empty, the dbt models changed on the current branch compared with `main`; if none, ask).

## Steps

1. **Context.** Find `dbt_project.yml`. Read `DATA_PLATFORM.md` if it exists. Identify the adapter, the targets per environment, the layers and naming used by the project, and the models in scope with their parents and children (`dbt ls --select +model+`).

2. **Review in parallel.** Launch at the same time:
   - `dbt-engineer`: structure, references, incremental logic, macros, tests, contracts, environments.
   - `data-quality-engineer`: grain, keys and missing tests for the models in scope.
   - `data-modeler`: only for marts or other consumer-facing models.

3. **Consolidate**: remove duplicates, sort by severity, keep each finding as severity, where (`file:line`), problem, fix.

## Report format

```
## dbt review: <scope>

**Verdict**: ready | ready with fixes | not ready

### Findings
...
### Missing tests (ready to paste)
...
### Validation plan
dbt build --select <models>+ --target <qa target>
...
```

Do not change any file during the review. Offer to apply the fixes after the report.
