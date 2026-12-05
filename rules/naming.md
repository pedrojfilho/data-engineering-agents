# Naming

> Team default. Where the project already follows a different convention, follow the project and point out the difference.

## Containers
- The environment lives in the top-level container only (catalog, project, database): `dev_sales`, `qa_sales`, `prod_sales`. Schemas, tables and code are identical across environments.
- One schema per layer (`bronze`, `silver`, `gold`) or per domain and layer (`sales_silver`): pick one for the whole platform.

## Tables and models
- `snake_case`, lowercase, singular or plural chosen once for the whole platform.
- Bronze: `<source>__<entity>` (`shop__orders`), named after the source system, not the consumer.
- dbt staging: `stg_<source>__<entity>`; intermediate: `int_<entity>__<verb>`.
- Gold facts `fct_<process>` (`fct_orders`), dimensions `dim_<entity>` (`dim_customer`), aggregates `agg_<subject>_<grain>` (`agg_sales_daily`).
- No dates, versions, owners or `_new` / `_tmp` / `_final` suffixes in permanent table names.

## Columns
- Keys: `<entity>_id` for business keys, `<entity>_sk` or `hk_<entity>` for surrogate or hash keys.
- Booleans start with `is_` or `has_`; dates end in `_date`; timestamps end in `_at` (UTC unless the name says otherwise, for example `_at_local`).
- Amounts carry the unit or currency when it is not obvious: `amount_eur`, `duration_seconds`.
- The same concept has the same name in every table (`customer_id` everywhere, never `cust_id` in one place).
- No reserved words or spaces; no abbreviations a new team member would not understand.

## Jobs, pipelines and DAGs
- Job, pipeline and DAG names say domain and purpose: `sales_orders_daily`, not `job1` or a person's name.
- The same logical job has the same name in every environment; the environment comes from configuration.
