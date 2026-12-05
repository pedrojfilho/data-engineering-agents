---
name: cost-optimization
description: FinOps for data platforms - measuring where money goes on Databricks (system billing tables), BigQuery (INFORMATION_SCHEMA.JOBS), Snowflake (metering history), Microsoft Fabric (capacity metrics) and AWS (cost and usage reports), a catalogue of common waste (idle compute, all-purpose clusters for jobs, oversized warehouses, schedules faster than data, full refreshes, scans without pruning, small files, forgotten dev workloads, retention), tagging and chargeback, budgets and guardrails, and estimating savings. Use when reviewing or reducing the cost of a data platform, a job, a warehouse or a query.
---

# Cost Optimization (FinOps)

## When to use

- The data platform bill grew, or someone asks where the money goes.
- Reviewing jobs, clusters, warehouses, schedules or models for waste.
- Setting up tagging, budgets, alerts or chargeback.

## Principles

1. **Measure first.** A handful of jobs, warehouses or queries usually make most of the bill. Start there.
2. **Attribute.** Costs without tags (team, product, environment, cost center) cannot be owned or reduced.
3. **Estimate.** Each recommendation states current cost, expected saving, effort and risk, with the evidence.
4. **Never trade correctness or the SLA silently.** A cheaper pipeline that delivers late or wrong data is not a saving.
5. **Verify.** Compare the same period before and after the change.

## Where to measure

| Platform | Source |
|---|---|
| Databricks | `system.billing.usage` with `system.billing.list_prices`; `system.compute.clusters`; `system.lakeflow.job_run_timeline`; `system.query.history` |
| BigQuery | `INFORMATION_SCHEMA.JOBS` (`total_bytes_billed`, `total_slot_ms`); reservation and assignment views; billing export |
| Snowflake | `ACCOUNT_USAGE.WAREHOUSE_METERING_HISTORY`, `QUERY_ATTRIBUTION_HISTORY`, `METERING_DAILY_HISTORY` |
| Microsoft Fabric | Capacity Metrics app (CU usage per item and operation) |
| AWS | Cost Explorer and Cost and Usage Report by tag; Athena data scanned per workgroup; Glue job DPU-seconds |

```sql
-- Databricks: list-price cost per job, last 30 days
SELECT u.usage_metadata.job_id,
       SUM(u.usage_quantity * p.pricing.default) AS list_cost
FROM system.billing.usage u
JOIN system.billing.list_prices p
  ON u.sku_name = p.sku_name
 AND u.usage_start_time >= p.price_start_time
 AND (p.price_end_time IS NULL OR u.usage_start_time < p.price_end_time)
WHERE u.usage_date >= current_date() - INTERVAL 30 DAYS
  AND u.usage_metadata.job_id IS NOT NULL
GROUP BY 1
ORDER BY list_cost DESC
LIMIT 20;
```

```sql
-- BigQuery: most expensive queries by bytes billed, last 30 days
SELECT user_email, job_id, total_bytes_billed / POW(1024, 4) AS tib_billed, LEFT(query, 200) AS query
FROM `region-eu`.INFORMATION_SCHEMA.JOBS
WHERE creation_time >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 30 DAY)
  AND job_type = 'QUERY'
ORDER BY total_bytes_billed DESC
LIMIT 20;
```

```sql
-- Snowflake: credits per warehouse, last 30 days
SELECT warehouse_name, SUM(credits_used) AS credits
FROM snowflake.account_usage.warehouse_metering_history
WHERE start_time >= DATEADD(day, -30, CURRENT_TIMESTAMP())
GROUP BY 1
ORDER BY 2 DESC;
```

## Common waste

| Waste | How to spot it | Fix |
|---|---|---|
| Idle compute | Clusters without auto-termination, warehouses without auto-suspend or auto-stop | Auto-termination (for example 15 to 30 minutes), auto-suspend 60 seconds, auto-stop |
| Interactive compute for scheduled jobs | Jobs on all-purpose clusters (`existing_cluster_id`) | Job compute or serverless: lower rate, and it stops when the run ends |
| Oversized compute | Low CPU and memory use, fast runs on big clusters, warehouses larger than their queries need | Right-size; set autoscaling bounds from measurements |
| Schedules faster than the data | Runs every few minutes while the source delivers daily, or consumers read once a day | Align the schedule to source arrival and the SLA; file-arrival or table triggers |
| Full rebuilds | Large tables recomputed from scratch every run | Incremental models and loads (`incremental-loading`) |
| Scans without pruning | Bytes scanned close to table size, `SELECT *` | Partition and cluster filters, select only needed columns |
| Small files | Many files far below 128 MB | Compaction, optimized writes, fewer output partitions |
| Unused data and pipelines | Tables with no reads for months, duplicated pipelines | Confirm with lineage and access history, then retire |
| Dev and test like production | Same sizes and schedules in every environment | Smaller compute, paused schedules, auto-stop outside production |
| Long retention | Time travel, snapshots, logs and old files kept longer than required | Retention per table and bucket; vacuum and lifecycle rules |
| Data transfer | Cross-region reads, egress, NAT gateway traffic | Co-locate compute and data; private endpoints |
| Pricing model | On-demand for steady load; no spot for retry-tolerant batch | Commitments or reservations for the baseline; spot with fallback for batch |

## Guardrails that keep costs down

- **Tags** enforced by policy or infrastructure as code: Databricks cluster policies with required `custom_tags`, labels on BigQuery jobs, Snowflake query tags and object tags, AWS tag policies.
- **Limits**: Databricks cluster policies (max size, auto-termination), BigQuery `maximum_bytes_billed` and custom quotas, Snowflake resource monitors, Athena workgroup data limits, Fabric separate capacities per environment.
- **Budgets and alerts** per team or product, sent to the owners.
- **Showback or chargeback** so owners see their own cost.

## Estimating a saving

```
Current cost:   <cost per month, with the query or report it comes from>
Change:         <what changes>
Expected:       <new cost per month and how it was estimated>
Saving:         <amount and %>
Effort / risk:  <S/M/L> / <what could break, SLA impact>
Validation:     <metric to compare before and after, and when>
```

Use list prices when contract prices are unknown and say so.

## Anti-patterns

- Cutting costs without measuring which items drive them.
- Recommendations without an owner, an estimate or a validation step.
- Shrinking compute below what the SLA needs.
- Deleting "unused" tables without checking lineage and access history first.

## Checklist

- [ ] Top cost drivers identified from billing data, not intuition.
- [ ] Every recommendation has an estimate, effort, risk and validation.
- [ ] Idle, interactive and oversized compute addressed.
- [ ] Schedules aligned with data arrival and consumption.
- [ ] Tags, limits, budgets and alerts in place so waste does not come back.

## References

- Databricks billable usage system table: https://docs.databricks.com/aws/en/admin/system-tables/billing
- BigQuery cost best practices: https://cloud.google.com/bigquery/docs/best-practices-costs
- Snowflake cost management: https://docs.snowflake.com/en/user-guide/cost-understanding-overall
- FinOps Foundation framework: https://www.finops.org/framework/
