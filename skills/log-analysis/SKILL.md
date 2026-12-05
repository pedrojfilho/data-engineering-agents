---
name: log-analysis
description: How to analyse logs for data platforms - finding the first error, normalizing and grouping error messages, KQL queries for Azure Log Analytics (including Databricks diagnostic logs), Google Cloud Logging filters, Databricks system tables, Airflow task logs and CLI, and turning recurring errors into known-error patterns. Use when investigating failures from logs, building daily failure reports, or looking for incident patterns.
---

# Log Analysis

## When to use

- Investigating a failure from logs.
- Reviewing the last 24 hours of failures across many jobs or DAGs.
- Looking for patterns in recurring incidents.

## Principles

- **First error wins**: later errors are often consequences (retries, downstream tasks, cleanup).
- **Normalize before grouping**: replace ids, numbers, timestamps and paths so the same error groups together.
- **Correlate by run**: job run id, DAG run id, task id, correlation id; one failure can produce dozens of lines.
- **Never paste secrets or personal data** from logs into tickets or reports.

## Azure Log Analytics (KQL)

Table and column names depend on your diagnostic settings; inspect first with `<Table> | take 10`.

### Databricks job failures (diagnostic logs)
```kql
DatabricksJobs
| where TimeGenerated > ago(24h)
| where ActionName == "runFailed"
| extend p = parse_json(RequestParams)
| project TimeGenerated, JobId = tostring(p.jobId), RunId = tostring(p.runId), Response
| order by TimeGenerated desc
```

### Group errors by normalized message
```kql
<YourErrorTable>
| where TimeGenerated > ago(24h) and Level == "Error"
| extend Pattern = replace_regex(Message, @"[0-9a-fA-F-]{8,}|\d+", "<N>")
| summarize Count = count(), First = min(TimeGenerated), Last = max(TimeGenerated) by Pattern
| top 20 by Count
```

### Trend per day
```kql
<YourErrorTable>
| where TimeGenerated > ago(30d) and Level == "Error"
| summarize Errors = count() by bin(TimeGenerated, 1d)
| render timechart
```

## Google Cloud Logging

```
resource.type="bigquery_project"
severity>=ERROR
timestamp>="2026-01-01T00:00:00Z"
```

Cloud Composer task logs are under `resource.type="cloud_composer_environment"`; filter by `labels."workflow"` (DAG id) and `labels."task-id"`.

## Databricks system tables

See the `databricks-troubleshooting` skill for `system.lakeflow.job_run_timeline` queries. Audit logs (`system.access.audit`) show who did what, including permission changes.

## Airflow

```bash
airflow dags list-runs -d <dag_id>                         # recent runs and states
airflow tasks states-for-dag-run <dag_id> <run_id>         # state of each task
```

Task logs show the operator's output; for Databricks operators they link to the job run, where the real error is.

## From logs to known errors

Keep a catalog of known error patterns so new failures are classified automatically:

```yaml
- id: KE-001
  pattern: "INSUFFICIENT_PERMISSIONS|PERMISSION_DENIED"
  category: access
  likely_cause: run-as identity lacks a privilege in the target catalog
  action: check grants on the path; request the grant through the access process
- id: KE-002
  pattern: "ConcurrentAppendException"
  category: concurrency
  likely_cause: overlapping writers on the same table
  action: rerun; if recurrent, serialize the writers
```

Build the catalog from history (for example the last 12 months of failures), review it regularly, and keep "unknown" as an explicit category that always needs a human.

## Checklist

- [ ] First error identified per run.
- [ ] Messages normalized and grouped.
- [ ] Failures correlated by run and task.
- [ ] Known patterns classified; unknowns flagged.
- [ ] No secrets or personal data copied from logs.

## References

- KQL overview: https://learn.microsoft.com/kusto/query/
- Azure Databricks audit and diagnostic log reference: https://learn.microsoft.com/azure/databricks/admin/account-settings/audit-logs
- Cloud Logging query language: https://cloud.google.com/logging/docs/view/logging-query-language
