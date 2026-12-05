# Data platform: e-commerce reporting

## Stack
- Databricks SQL on Unity Catalog; gold tables are rebuilt daily by SQL tasks in a Lakeflow job.
- Catalog per environment: `qa_shop`, `prod_shop`. The SQL files use unqualified `silver.` and `gold.` names; the job sets the catalog.

## Tables
| Table | Grain | Notes |
|---|---|---|
| `silver.orders` | one row per order | `status` is NOT NULL: `placed`, `shipped`, `delivered`, `cancelled` |
| `silver.order_items` | one row per order line | every order has at least one line |
| `silver.payments` | one row per payment | an order can be paid in up to 12 instalments, so it can have several payments |
| `silver.refunds` | one row per refund | most orders have no refund; `refund_status` is `requested`, `approved` or `rejected` |
| `gold.dim_customer` | one row per customer **version** (SCD type 2) | columns `customer_id`, `segment`, `valid_from`, `valid_to` (`9999-12-31` for the current version), `is_current`; customers change segment several times a year |
| `gold.dim_product` | one row per `product_id` | current attributes only (SCD type 1) |

## Report rules
- `gold.fct_daily_revenue` is the official daily revenue report per customer segment and product category.
- Revenue is reported by the customer's segment **at the time of the order**.
- Cancelled orders are excluded. Orders without refunds must be included; only approved refunds count as refunded amount.
