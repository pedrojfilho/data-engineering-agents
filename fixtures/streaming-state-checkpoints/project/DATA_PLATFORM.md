# Data platform: retail streaming

## Stack
- Databricks on AWS, Unity Catalog, Delta Lake, Spark Structured Streaming (runtime 15.4 LTS, Spark 3.5).
- Kafka (Amazon MSK) as the event source; streams are deployed as Databricks jobs with Asset Bundles.

## Environments
| Environment | Catalog |
|---|---|
| QA | `qa_retail` |
| PROD | `prod_retail` |

Streams read the catalog from the `CATALOG` environment variable set on the job.

## Conventions
- Checkpoints live in the Unity Catalog volume `/Volumes/<catalog>/ops/checkpoints/<stream_name>`, one folder per stream.
- Kafka topics keep messages for 7 days.

## Streams
| Stream | Source | Target | Consumers and freshness |
|---|---|---|---|
| `pos_sales_bronze` | topic `pos.sales` (point-of-sale events, up to ~3,000 per second at peak) | `bronze.pos_sales` | the fraud team's alerting reads `bronze.pos_sales` and needs events within 2 minutes |
| `store_sales_agg` | `bronze.pos_sales` | `gold.store_sales_10min` | store dashboards, refreshed by the BI tool once an hour |
| `orders_silver` | topic `ecom.orders` (each order is sent again with a higher `version` on every change) | `silver.order_events` | order history; must not contain the same `order_id` and `version` twice |

- Point-of-sale events can reach Kafka up to 30 minutes late when a store loses connectivity.
- `store_sales_agg` runs on a dedicated job cluster with 8 workers.
