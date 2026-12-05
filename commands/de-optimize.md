---
description: Performance and cost review of a job, pipeline, warehouse or platform - finds what is slow or expensive, ranks fixes by expected gain, effort and risk, and states how to measure the result.
argument-hint: "[job, pipeline, folder or 'platform'] [goal: speed | cost | both]"
---

# Optimize performance and cost

Scope: $ARGUMENTS (if empty, ask what to look at and whether the goal is speed, cost or both).

## Steps

1. **Context.** Read `DATA_PLATFORM.md` if it exists. Collect, and ask for what is missing (never invent it):
   - platform, environment and the component in scope (job, pipeline, warehouse, whole platform);
   - the goal: an SLA that is missed, a bill that grew, or a review before production;
   - available evidence: run durations, Spark UI or query profile figures, billing or usage data, table sizes.

2. **Route** to the agents that fit the scope, in parallel when more than one applies:
   - `spark-performance-tuner`: Spark jobs, notebooks or Spark SQL that are slow or fail with memory errors.
   - `finops-optimizer`: cost of jobs, clusters, warehouses, schedules and environments; tagging and budgets.
   - `streaming-engineer`: streaming jobs, triggers and always-on compute.
   - `senior-data-engineer`: slow SQL on BigQuery, Snowflake, Redshift or Fabric warehouses, and incremental loading.
   - `dbt-engineer`: slow or expensive dbt models (materializations, incremental strategies).

3. **Consolidate** into one ranked list. Remove duplicates; for each action keep the evidence, the expected gain (time or money, with how it was estimated), the effort, the risk to correctness and SLA, and how to verify it.

## Report format

```
## Optimization review: <scope>

**Goal**: <speed | cost | both> - <SLA or budget, if known>
**Main drivers**: <the few stages, jobs, warehouses or queries that matter most>

| # | Action | Where | Expected gain | Effort | Risk | How to verify |

### Details
<evidence and change for each action>

### Guardrails to keep it fixed
<tags, policies, limits, alerts, tests>
```

Do not change any file, job, cluster or warehouse during the review. Offer to prepare the changes after the report.
