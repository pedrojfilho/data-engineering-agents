---
description: Full multi-agent review of a data pipeline - correctness, data quality, security and deployment - consolidated into one prioritized report.
argument-hint: "[path to the pipeline, job or project folder]"
---

# Review a data pipeline

Target: $ARGUMENTS (if empty, use the files changed on the current branch compared with `main`; if there are none, ask which pipeline to review).

## Steps

1. **Scope.** List the files that make up the pipeline: notebooks or Python/SQL sources, dbt models, job or bundle definitions, CI/CD files, grants. Summarize in 3-5 lines what the pipeline does (sources → layers → targets, orchestrator, schedule).

2. **Review in parallel.** Launch these agents at the same time, each with the scope summary and the file list:
   - `senior-data-engineer`: correctness, idempotency, incremental logic, performance.
   - `data-quality-engineer`: grain, keys and missing validations.
   - `governance-security`: grants, secrets and sensitive data.
   - `platform-engineer`: only if bundle, job, cluster or CI/CD files are in scope.

3. **Consolidate.** Merge the findings into one report:
   - Remove duplicates (keep the most specific one).
   - Sort by severity: critical → high → medium → low.
   - Keep each finding as: severity, where (`file:line`), problem, fix.

## Report format

```
## Pipeline review: <name>

**Summary**: <what the pipeline does, in 2 lines>
**Verdict**: ready | ready with fixes | not ready

### Critical / High
...
### Medium / Low
...
### Missing data quality checks
...
### What is already good
...
### Top 3 actions
1. ...
```

Do not change any file during the review. Offer to apply the fixes after the report.
