---
name: microsoft-fabric
description: Microsoft Fabric data engineering patterns - OneLake, shortcuts and mirroring, Lakehouse vs Warehouse vs Eventhouse, the SQL analytics endpoint, medallion layout across workspaces, Spark notebooks and table maintenance, Data Factory pipelines and Dataflows Gen2, Direct Lake semantic models, capacity units and throttling, workspace roles and OneLake security, Git integration and deployment pipelines. Use when building, reviewing or debugging data solutions on Microsoft Fabric.
---

# Microsoft Fabric

## When to use

- Designing or reviewing a Fabric solution (workspaces, lakehouses, warehouses, pipelines).
- Something works in one Fabric workspace and not another, or data looks stale.
- Capacity is throttled, or a report is slow.
- Setting up environments, Git integration and deployment.

## Building blocks

| Item | What it is | Use for |
|---|---|---|
| **OneLake** | One data lake per tenant; tables stored as Delta Parquet | Single copy of data for every engine |
| **Lakehouse** | Delta tables and files, written with Spark | Bronze and silver; gold when Spark builds it |
| **SQL analytics endpoint** | Read-only T-SQL over a lakehouse's tables | Ad hoc SQL, views, SQL permissions over lakehouse data |
| **Warehouse** | T-SQL read and write, multi-table transactions | Gold built in SQL, teams that work in T-SQL |
| **Eventhouse / KQL database** | Real-time analytics on events and logs | Streaming and telemetry (Real-Time Intelligence) |
| **Notebooks, Spark job definitions** | Spark (PySpark, Spark SQL, Scala, R) | Ingestion and transformation code |
| **Data Factory pipelines** | Orchestration and copy activities | Scheduling, dependencies, copying from sources |
| **Dataflows Gen2** | Low-code Power Query transformations | Simple ingestion by analysts; watch the capacity cost |
| **Shortcuts** | Pointers to data in other lakehouses, ADLS Gen2, S3, GCS... | Using data without copying it |
| **Mirroring** | Continuous replication of databases into OneLake | Operational data (Azure SQL, Cosmos DB, Snowflake...) without building CDC |
| **Semantic model** | Power BI model; **Direct Lake** reads Delta tables directly | Reporting on gold without import refreshes |

## Medallion layout

- Common designs: one lakehouse per layer (`lh_bronze`, `lh_silver`, `lh_gold`), or one workspace per layer when ownership or access differs. Follow the project's convention from `DATA_PLATFORM.md`.
- Gold as a Lakehouse (Spark) or a Warehouse (T-SQL); Direct Lake semantic models on top of it.
- Shortcuts instead of copies between layers or domains; the shortcut's target permissions still apply.
- Keep tables healthy: Fabric writes **V-Order** optimized Parquet by default; schedule `OPTIMIZE` and `VACUUM` (or the lakehouse table maintenance) for tables with many small writes.

## Capacity and cost

- Everything runs on a **capacity** (F SKUs, measured in capacity units). Workspaces assigned to the same capacity compete for it.
- Fabric smooths usage over time and lets workloads burst. Sustained overuse leads to **throttling**: first delays for interactive work, then rejected requests, which can make unrelated jobs and reports fail.
- Use the **Capacity Metrics app** to find the items that consume the most (often Dataflows Gen2, unfiltered Spark jobs, or heavy report queries).
- Separate capacities for production and development avoid a dev experiment throttling production.
- F SKU capacities can be paused and resized in Azure; paused capacity means nothing in its workspaces runs.

## Security

- **Workspace roles** (Admin, Member, Contributor, Viewer) are broad: Contributors and above can read all data in the workspace's lakehouses through Spark and OneLake.
- Share single items with **item permissions** instead of adding people to workspaces.
- **SQL permissions** (`GRANT`, row-level security, column-level security, dynamic data masking) on a Warehouse or SQL analytics endpoint apply to SQL access only, not to Spark or direct OneLake reads. Use **OneLake security** roles where they are available to restrict folders and tables for every engine.
- Run pipelines and notebooks as **service principals or workspace identities** where supported, not as a person whose account may be disabled.
- Microsoft Purview for sensitivity labels, catalog and lineage.

## Environments and deployment

- One workspace per environment (dev, test, prod), each connected to **Git** (Azure DevOps or GitHub) for its branch, or promoted with **deployment pipelines**.
- After a deployment, check what each item points to: a notebook's default lakehouse, pipeline connections, semantic model data sources. Use deployment rules, variable libraries or parameters so test never reads or writes production items, and the other way round.
- Script promotion in CI/CD (for example with the `fabric-cicd` Python library or the Fabric REST APIs) when deployment pipelines are not enough.

## Common problems

| Symptom | Likely cause | Check |
|---|---|---|
| SQL query does not show rows Spark just wrote | SQL analytics endpoint metadata sync lag | Wait or trigger a sync; check the table's last sync time |
| Table visible in Spark, missing in SQL endpoint | Not a Delta table, unsupported type or name | Table format, column types, folder under `Tables/` |
| Direct Lake report slow or falls back to DirectQuery | Guardrails exceeded (rows, files), views or SQL security in use | Direct Lake fallback behaviour, table size, permissions |
| Jobs and reports fail at the same time | Capacity throttling | Capacity Metrics app, overloaded items |
| Notebook writes to the wrong lakehouse after deployment | Default lakehouse still bound to another environment | Notebook settings, deployment rules |
| Users read data they should not | Workspace role too broad, shortcut exposes source | Workspace roles, item permissions, shortcut targets |

## Anti-patterns

- Everyone added as Contributor to the production workspace.
- Copying data between lakehouses where a shortcut would do.
- Heavy Dataflows Gen2 on a small shared capacity.
- Development and production sharing one capacity.
- Relying on SQL row-level security while users also have Spark access to the same lakehouse.

## Checklist

- [ ] Workspaces and lakehouses follow the project's layer and environment convention.
- [ ] Production on its own capacity; capacity usage monitored.
- [ ] Access through item permissions and roles that match each engine (SQL vs OneLake).
- [ ] Git integration or deployment pipelines with rules for environment-specific bindings.
- [ ] Table maintenance scheduled for frequently written tables.

## References

- Fabric overview: https://learn.microsoft.com/fabric/fundamentals/microsoft-fabric-overview
- Lakehouse and SQL analytics endpoint: https://learn.microsoft.com/fabric/data-engineering/lakehouse-overview
- Capacity throttling: https://learn.microsoft.com/fabric/enterprise/throttling
- Deployment pipelines: https://learn.microsoft.com/fabric/cicd/deployment-pipelines/intro-to-deployment-pipelines
