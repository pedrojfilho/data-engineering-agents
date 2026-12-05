# Release 3.4.0: sales-data bundle

- PR: 512, merged on 2026-11-24.
- Deployed to QA on 2026-11-25.
- PROD deployment planned for 2026-12-02 (Tuesday), waiting for approval by the data product owner.

## Changes
1. New column `discount_amount` in `gold.fct_sales_orders`.
2. `net_revenue` in `gold.fct_sales_orders` now excludes cancelled orders. Monthly totals go down; October 2026 drops by 1.8% (see the QA validation).
3. `gold.dim_store_legacy` is deprecated. It will be removed in release 3.6.0, planned for January 2027; use `gold.dim_store`.

## Backfill
- `gold.fct_sales_orders` rebuilt from 2025-01-01 in QA. The same backfill runs in PROD right after the deployment.
