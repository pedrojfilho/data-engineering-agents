---
name: dbt-project-structure
description: How to structure and configure a dbt project - staging, intermediate and marts layers, naming, sources and freshness, materializations, incremental strategies per adapter (Databricks, BigQuery, Snowflake), snapshots for SCD2, tests and unit tests, contracts, groups, access and versions, and slim CI. Use when creating, reviewing or refactoring dbt models and YAML.
---

# dbt Project Structure

## When to use

- Starting a dbt project or adding a new domain.
- Reviewing models, YAML, materializations or incremental logic.
- Deciding where a transformation belongs.

## Layers

```
models/
├── staging/                 # one folder per source system
│   └── shop/
│       ├── _shop__sources.yml
│       ├── _shop__models.yml
│       ├── stg_shop__orders.sql
│       └── stg_shop__customers.sql
├── intermediate/            # one folder per business area
│   └── sales/
│       └── int_orders__joined_with_payments.sql
└── marts/                   # consumer-facing, per business area
    └── sales/
        ├── _sales__models.yml
        ├── fct_orders.sql
        └── dim_customers.sql
```

| Layer | Rules | Default materialization | Medallion |
|---|---|---|---|
| **sources** | Declared in YAML, never hard-coded | - | bronze |
| **staging** (`stg_<source>__<entity>`) | 1:1 with a source table; rename, cast, basic cleaning; no joins, no aggregations | view | silver |
| **intermediate** (`int_<entity>__<verb>`) | Joins and business logic building blocks; not exposed | view or ephemeral | silver |
| **marts** (`fct_`, `dim_`) | Business entities and facts at a declared grain | table or incremental | gold |

Projects often keep their own layer names (for example `bronze/`, `silver/`, `gold/` folders). Follow the project's convention; the rules per layer stay the same. Only consumer-facing models are exposed to BI and other teams. Everything references sources with `source()` and models with `ref()`.

## Sources with freshness

```yaml
sources:
  - name: shop
    database: "{{ env_var('DBT_RAW_DATABASE', 'raw') }}"   # catalog (Databricks), project (BigQuery), database (Snowflake)
    schema: shop
    loaded_at_field: _ingested_at
    freshness:
      warn_after: {count: 6, period: hour}
      error_after: {count: 24, period: hour}
    tables:
      - name: orders
      - name: customers
```

Never hard-code an environment in `database` or `schema`: resolve it from the target, a variable or an environment variable.

## Incremental models

```sql
{{ config(
    materialized='incremental',
    unique_key='order_id',
    incremental_strategy='merge',
    on_schema_change='append_new_columns'
) }}

select *
from {{ ref('stg_shop__orders') }}
{% if is_incremental() %}
where updated_at > (
  select {{ dbt.dateadd('hour', -2, 'max(updated_at)') }} from {{ this }}  -- 2h lookback for late data
)
{% endif %}
```

Strategies differ per adapter (check the adapter docs for your version):

| Adapter | Common strategies | Layout config |
|---|---|---|
| dbt-databricks | `merge` (default), `append`, `insert_overwrite`, `replace_where`, `microbatch` | `liquid_clustered_by`, `partition_by`, `zorder` |
| dbt-bigquery | `merge` (default), `insert_overwrite` (by partition), `microbatch` | `partition_by={'field': ..., 'data_type': ...}`, `cluster_by` |
| dbt-snowflake | `merge` (default), `append`, `delete+insert`, `microbatch` | `cluster_by` |

Rules:
- `unique_key` is required for `merge`; the source must be unique on it (deduplicate first).
- Use a lookback window on the incremental filter.
- Know what `--full-refresh` does to a table before running it in production.

## SCD Type 1 and Type 2

- **Type 1**: an incremental model with `merge` on the business key overwrites changed attributes.
- **Type 2**: snapshots (`timestamp` strategy with a reliable `updated_at`, otherwise `check`) produce `dbt_valid_from` / `dbt_valid_to`. Join to them with the validity interval, never on the key alone.

## Tests, unit tests and contracts

```yaml
models:
  - name: fct_orders
    description: One row per order.
    config:
      contract: {enforced: true}
    columns:
      - name: order_id
        data_type: string
        constraints: [{type: not_null}]
        data_tests: [unique, not_null]
      - name: customer_id
        data_type: string
        data_tests:
          - relationships: {to: ref('dim_customers'), field: customer_id}

unit_tests:
  - name: net_amount_subtracts_discount
    model: fct_orders
    given:
      - input: ref('stg_shop__orders')
        rows:
          - {order_id: '1', amount: 100, discount: 10}
    expect:
      rows:
        - {order_id: '1', net_amount: 90}
```

- Every model: primary key `unique` + `not_null`.
- Marts: relationships to dimensions, accepted values, source freshness.
- Unit tests for non-trivial logic (CASE trees, date logic, window functions).
- Public models: enforced contracts, `group`, `access: public`, versions for breaking changes (see the `data-products` skill).

## Slim CI

```bash
dbt build --select state:modified+ --defer --state ./prod-manifest
```

Builds only what changed and its children, reading unchanged parents from production.

## Anti-patterns

- Hard-coded table names instead of `ref()` / `source()`.
- Joins or business logic in staging.
- Marts that `select *` from other marts.
- Incremental models without `unique_key`, without lookback, or with non-unique sources.
- Very long models: split into intermediate models.
- Every model as `ephemeral`: hard to debug and test.
- Environment names inside model SQL.

## Checklist

- [ ] Layers and naming follow the project's documented conventions.
- [ ] Sources declared with freshness; no hard-coded environments.
- [ ] Every model has a tested primary key.
- [ ] Incremental models have `unique_key`, lookback and a deduplicated source.
- [ ] Public models have contracts, owners and versions.
- [ ] CI runs `dbt build` on modified models.

## References

- dbt best practices: https://docs.getdbt.com/best-practices
- Incremental strategies: https://docs.getdbt.com/docs/build/incremental-strategy
