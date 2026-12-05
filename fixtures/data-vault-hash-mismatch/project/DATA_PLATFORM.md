# Data platform: customer raw vault (migration)

## Context
The raw vault is being migrated from BigQuery to Databricks. During the migration both platforms load
`raw_vault.hub_customer` every day, and a reconciliation job compares the two by hash key. Links and satellites
loaded on one platform must join the hub loaded on the other, so **hash keys must be identical on both platforms**.

## Source
`staging.crm_customers` (same data on both platforms):
| Column | Type | Notes |
|---|---|---|
| `customer_number` | STRING | business key, 10 characters with leading zeros, e.g. `0000123456` |
| `country_code` | STRING | ISO code; the CRM export sometimes adds trailing spaces (`"PT "`); NULL for about 2% of legacy customers |

## Hash key standard (all hubs and links)
1. Business key of `hub_customer`: `customer_number`, `country_code`, in this order.
2. Each part: cast to STRING, `TRIM`, `UPPER`; a NULL part becomes an empty string `''`.
3. Parts joined with the delimiter `||`.
4. `MD5` of the result, as a 32-character lowercase hexadecimal string.

Example: (`0000123456`, `pt `) → `md5('0000123456||PT')`.

## Files
- `bigquery/hub_customer.sql`: BigQuery load (current platform).
- `databricks/hub_customer.py`: Databricks load (new platform).
