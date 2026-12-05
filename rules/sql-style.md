---
paths:
  - "**/*.sql"
---

# SQL style

> Team default. Where the project already follows a different convention, follow the project and point out the difference. When the project has a `.sqlfluff` configuration, it wins over this file.

## Structure
- One CTE per logical step, named after what it holds (`orders`, `paid_orders`), not `cte1` or `tmp`. CTEs instead of nested subqueries.
- Import CTEs first (one per source or `ref`), then logic, then a final `select`.
- No `select *` in gold or in the final select of a model: list the columns. `select *` is fine in import CTEs.
- No `order by` in models and views unless a window or `limit` needs it.

## Joins
- Explicit join type (`inner join`, `left join`), never a comma join.
- Every column in a join query is qualified with its table alias.
- Conditions on the right-hand table of an outer join go in `on`, not in `where`, or the outer join becomes an inner join.
- Before joining, know the cardinality of both sides; aggregate a one-to-many side first instead of summing after a fan-out.
- A join to an SCD2 table includes the validity interval (`valid_from <= event_date and event_date < valid_to`) or the current flag.

## Expressions
- Keywords and functions in one case for the whole project (lowercase by default).
- `coalesce` only with a value that is correct for the business, not to hide unexpected NULLs.
- `count(distinct ...)` and averages are not additive: do not sum them across groups.
- Dates and timestamps compared in the same type and time zone; no string comparisons on dates.
- Comments explain why, not what.

## Environment
- No hard-coded catalogs, projects, databases or environment names: use `source()` / `ref()`, variables or the session default.
