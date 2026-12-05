---
description: Propose data quality checks for a table, dbt model or pipeline, ready to paste in the project's own framework.
argument-hint: "[table name, model file or pipeline path]"
---

# Propose data quality checks

Target: $ARGUMENTS (if empty, ask which table, model or pipeline to validate).

## Steps

1. **Detect the framework** used in the project, in this order: dbt (`schema.yml` / `*.yml` with `models:`), Delta Live Tables / Lakeflow expectations, Great Expectations or Soda, custom SQL or PySpark validators. If none is found, propose plain SQL assertions.

2. **Delegate** to the `data-quality-engineer` agent with the target and the detected framework. Ask it to:
   - state the grain and business key of each table (ask the user if they cannot be inferred);
   - list existing checks;
   - propose the missing checks, each marked `error` or `warn`.

3. **Present** the result:

```
## Data quality checks: <target>

**Grain**: one row per <...>    **Business key**: <...>

### Existing checks
...
### Proposed checks (<framework>)
<ready-to-paste code>
### Why these checks
- <check>: <what failure it catches>
```

Do not write to the project files until the user approves. Then add the checks in the right place (for dbt, the model's YAML file).
