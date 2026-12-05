# Data platform: commerce

## Stack
- Databricks on Azure with Unity Catalog; Power BI for dashboards.
- One catalog per environment: `dev_commerce`, `qa_commerce`, `prod_commerce`.

## Layer standard
| Layer | Content | Who reads it |
|---|---|---|
| `bronze` | raw copies of sources, append-only, one schema per source system | ingestion and silver pipelines only |
| `silver` | cleaned and conformed entities, one table per entity, deduplicated, owned by the data platform team | gold pipelines only |
| `gold` | business data products, one schema per domain (`sales`, `marketing`, `finance`) | dashboards, other domains, data science |

- Every source system is ingested **once** into bronze by the data platform team; domains build on that copy.
- Every gold table has a named owner team and a freshness SLA in `pipelines/inventory.yml`.
- Domains may read each other's gold tables.

## Governed metrics
- **Revenue** is owned by finance: net of returns, without VAT, in EUR. Its reference implementation is `gold.finance.fct_revenue`. Other domains reuse it instead of recomputing it.

## Source systems
- `shop`: the e-commerce database (orders, order lines, returns, customers). It is a production OLTP database; the platform team agreed with its owners on one extraction per night.
