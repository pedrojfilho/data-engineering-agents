---
paths:
  - "**/models/**/*.{sql,yml,yaml}"
  - "**/macros/**/*.sql"
  - "**/snapshots/**/*.{sql,yml,yaml}"
  - "**/dbt_project.yml"
---

# dbt

> Team default. Where the project already follows a different convention, follow the project and point out the difference.

## Layers and references
- Staging models are 1:1 with a source: rename, cast, light cleaning; no joins, no aggregations.
- Models read sources only through `source()` and other models only through `ref()`; no hard-coded relation names.
- Marts expose a declared grain; intermediate models are not exposed to consumers.

## Incremental models
- Every incremental model has a `unique_key` (or uses an insert-overwrite strategy on partitions) so reruns do not duplicate rows.
- The incremental filter has a lookback that covers late-arriving data, documented next to the filter.
- `generate_schema_name` and similar macros keep DEV and QA out of PROD schemas.

## Tests and documentation
- Every model has `unique` and `not_null` on its key, or a uniqueness test on its grain when the key is composite.
- Sources used by gold models have `freshness`.
- Every mart and every column exposed to consumers has a description.
- Logic that is easy to get wrong (dates, currencies, SCD2) has a unit test.
