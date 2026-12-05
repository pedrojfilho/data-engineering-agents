# Data platform: retail analytics

## Stack
- Databricks on Azure, Unity Catalog, Delta Lake, PySpark jobs deployed with Databricks Asset Bundles.
- Medallion layers: `bronze`, `silver`, `gold` schemas in one catalog per environment.

## Environments
| Environment | Catalog |
|---|---|
| QA | `qa_retail` |
| PROD | `prod_retail` |

Jobs receive two parameters: `env` (`qa` or `prod`) and `run_date` (`YYYY-MM-DD`).

## Tables used by `jobs/daily_sales.py`
| Table | Grain | Volume |
|---|---|---|
| `silver.orders` | one row per order | ~2 billion rows, ~5 million per day |
| `silver.customers` | one row per customer | ~80 million rows |
| `silver.returns` | one row per returned item | ~300 million rows; ~12 million distinct customers returned something in the last 90 days |
| `silver.dim_store` | one row per store; every `store_id` in `silver.orders` exists here (online sales use store 900) | ~1,200 rows |
| `gold.daily_sales_by_store` | one row per day, store, channel and segment | history since 2021; finance reports read the full history |

- `silver.orders.customer_id` is NULL for guest checkouts, about 35% of all orders.
- `silver.orders.channel` contains values such as `" Web"`, `"STORE"`, `"app "` and NULL.

## Job
`daily_sales` runs every day at 06:00 and recomputes the last 30 days of `gold.daily_sales_by_store`, because orders can be corrected up to 30 days after the order date.
