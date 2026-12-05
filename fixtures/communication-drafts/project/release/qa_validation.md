# QA validation: release 3.4.0 (2026-11-26)

## dbt tests
- 46 tests: 45 passed, 1 warning.
- Warning: `accepted_values` on `fct_sales_orders.order_channel`, 12 rows with the value `kiosk` (new channel, not in the accepted list yet).

## Reconciliation of `net_revenue`, October 2026
| Environment | Release | net_revenue (EUR) |
|---|---|---|
| PROD | 3.3.2 | 4 812 330,10 |
| QA | 3.4.0 | 4 725 710,45 |

Difference: -86 619,65 EUR (-1.8%), equal to the cancelled orders of October (checked order by order).

## Row counts, `fct_sales_orders`, 2025-01-01 to 2026-11-25
- PROD (3.3.2): 18 402 771 rows. QA (3.4.0): 18 402 771 rows.
