---
name: dbt-macros
description: Types of dbt macros and when to use each - reusable SQL snippets, cross-database macros with adapter.dispatch, overrides of generate_schema_name / generate_database_name / generate_alias_name, custom generic tests, hooks and run-operations, materialization overrides, and common packages. Use when writing, reviewing or debugging macros or Jinja in a dbt project.
---

# dbt Macros

## When to use

- A piece of SQL is repeated across models.
- Logic must work on more than one warehouse.
- Models land in the wrong catalog, database or schema.
- Reviewing Jinja that is hard to read.

## Types of macros

| Type | Purpose | Example |
|---|---|---|
| Reusable SQL snippet | Avoid repeating expressions | `cents_to_currency(col)` |
| Cross-database | Same macro, adapter-specific SQL | `safe_divide` with `adapter.dispatch` |
| Built-in override | Change how dbt names objects | `generate_schema_name`, `generate_database_name`, `generate_alias_name` |
| Custom generic test | Reusable data test | `not_negative(column)` |
| Hook / operation | Run SQL around runs or on demand | `on-run-end`, `dbt run-operation` |
| Materialization override | Change how models are built (advanced, rare) | custom `materialization` blocks |

## Examples

### Reusable snippet
```sql
{% macro cents_to_currency(column_name, scale=2) %}
    round({{ column_name }} / 100, {{ scale }})
{% endmacro %}
```

### Cross-database with dispatch
```sql
{% macro safe_divide(numerator, denominator) %}
  {{ return(adapter.dispatch('safe_divide', 'my_project')(numerator, denominator)) }}
{% endmacro %}

{% macro default__safe_divide(numerator, denominator) %}
  case when {{ denominator }} = 0 then null else {{ numerator }} / {{ denominator }} end
{% endmacro %}

{% macro bigquery__safe_divide(numerator, denominator) %}
  safe_divide({{ numerator }}, {{ denominator }})
{% endmacro %}
```

Prefer dbt's built-in cross-database macros (`dbt.dateadd`, `dbt.datediff`, `dbt.safe_cast`, `dbt.concat`, `dbt.hash`) before writing your own.

### Where models land: generate_schema_name
```sql
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- elif target.name == 'prod' -%}
        {{ custom_schema_name | trim }}
    {%- else -%}
        {{ target.schema }}_{{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
```

dbt's default concatenates `target.schema` and the custom schema everywhere. Overrides like this are common, and a frequent cause of "the model landed in the wrong schema or catalog". `generate_database_name` works the same way for the catalog (Databricks), project (BigQuery) or database (Snowflake).

### Custom generic test
```sql
{% test not_negative(model, column_name) %}
select {{ column_name }}
from {{ model }}
where {{ column_name }} < 0
{% endtest %}
```

### Queries at run time
```sql
{% macro get_max_loaded_at(relation) %}
  {% if execute %}
    {% set result = run_query("select max(_ingested_at) from " ~ relation) %}
    {{ return(result.columns[0].values()[0]) }}
  {% endif %}
{% endmacro %}
```

Wrap `run_query` in `{% if execute %}`: during parsing dbt renders Jinja without running queries.

## Useful packages

| Package | Typical use |
|---|---|
| `dbt_utils` | `generate_surrogate_key`, `star`, `union_relations`, `date_spine`, extra tests |
| `dbt_expectations` | Rich data tests (row counts, distributions, regex) |
| `audit_helper` | Compare a model with a reference table during refactors |
| `codegen` | Generate source and model YAML |

## Anti-patterns

- Business logic hidden in macros: readers cannot see what a model does.
- Deeply nested Jinja that generates unreadable SQL; check `target/compiled/`.
- `run_query` without `{% if execute %}`.
- Grants in post-hooks instead of the native `grants` config.
- Copying package macros into the project instead of installing the package.
- Schema or database overrides that let dev runs write into production objects.

## Checklist

- [ ] Each macro has one purpose and a short docstring in a YAML properties file.
- [ ] Cross-database logic uses built-ins or `adapter.dispatch`.
- [ ] `generate_*_name` overrides tested for every target.
- [ ] Queries in macros guarded by `execute`.
- [ ] Compiled SQL is readable.

## References

- Jinja and macros: https://docs.getdbt.com/docs/build/jinja-macros
- Custom schemas: https://docs.getdbt.com/docs/build/custom-schemas
- Dispatch: https://docs.getdbt.com/reference/dbt-jinja-functions/dispatch
