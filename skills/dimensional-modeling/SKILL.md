---
name: dimensional-modeling
description: Kimball dimensional modeling reference - grain, fact types, additive and semi-additive measures, conformed and role-playing dimensions, SCD types 0 to 6, bridge tables, unknown members, plus star vs snowflake vs one big table (OBT) and Inmon 3NF trade-offs. Use when designing or reviewing facts and dimensions, marts or serving-layer models.
---

# Dimensional Modeling

## When to use

- Designing the gold / marts layer for BI and analytics.
- Reviewing a fact or dimension table.
- Deciding between a star schema, a one big table (OBT) or a normalized model.

## The four-step design

1. **Business process**: what event are we measuring? (orders, payments, shipments)
2. **Grain**: exactly what one row represents ("one row per order line"). Declare it before choosing columns.
3. **Dimensions**: the context (who, what, where, when).
4. **Facts**: the numeric measures at that grain.

## Fact tables

| Type | One row per | Example |
|---|---|---|
| Transaction | Event | Order line, payment |
| Periodic snapshot | Entity per period | Account balance per day |
| Accumulating snapshot | Process instance, updated as it moves | Order from placed to delivered, with milestone dates |
| Factless | Event or coverage without measures | Student attendance, product on promotion |

Measures:
- **Additive**: can be summed across all dimensions (amount, quantity).
- **Semi-additive**: not summable across time (balances, stock levels): use the last value or average per period.
- **Non-additive**: ratios and percentages: store numerator and denominator, compute the ratio at query time.

## Dimensions

- **Surrogate keys**: stable keys independent of source systems; deterministic hashes or sequences.
- **Unknown member**: a row (for example key `-1`) for missing or late-arriving references, so facts never drop on joins.
- **Conformed dimensions**: the same `dim_customer` and `dim_date` shared across facts and domains.
- **Role-playing**: one dimension used in several roles (`order_date`, `ship_date` both pointing to `dim_date`).
- **Degenerate**: an identifier kept on the fact with no dimension (order number).
- **Junk**: low-cardinality flags grouped in one small dimension.
- **Mini-dimension**: fast-changing attributes split out of a large dimension.
- **Bridge**: many-to-many relationships (account ↔ customers) with an optional allocation weight.

## Slowly changing dimensions

| Type | Behaviour |
|---|---|
| 0 | Keep the original value, never change |
| 1 | Overwrite, no history |
| 2 | New row per change with `valid_from`, `valid_to`, `is_current` |
| 3 | Previous value in an extra column |
| 4 | History in a separate table |
| 6 | Type 2 rows plus a current-value column (1 + 2 + 3) |

Joining a fact to an SCD2 dimension needs the validity interval:

```sql
SELECT f.order_id, d.customer_segment
FROM fct_orders f
JOIN dim_customer_history d
  ON f.customer_id = d.customer_id
 AND f.order_ts >= d.valid_from
 AND f.order_ts <  d.valid_to        -- open interval end, e.g. 9999-12-31 for current rows
```

## Choosing a shape

| Shape | Good for | Watch out |
|---|---|---|
| **Star schema** | BI tools, conformed reporting, reuse | More joins for ad hoc users |
| **Snowflake schema** | Very large dimensions with shared hierarchies | Extra joins, harder for users |
| **One big table (OBT)** | Columnar engines (BigQuery, Snowflake, Databricks SQL), simple self-service, ML features | Duplicated attributes, costly to rebuild when a dimension changes, history semantics must be explicit |
| **3NF / Inmon** | Enterprise integration layer feeding many marts | Not for direct BI consumption |

A common setup: integrate in silver (3NF-like or Data Vault), serve stars in gold, and build OBTs on top of stars for specific use cases.

## Anti-patterns

- **No declared grain**: mixed grains in one fact inflate sums.
- **Facts joined to facts** at different grains: aggregate each to a common grain first.
- **Nullable foreign keys** instead of an unknown member: rows disappear in inner joins.
- **Ratios stored as measures**: averages of averages are wrong.
- **Source natural keys as the only key** when several sources feed the dimension.
- **SCD2 joined on key only**: duplicates every fact by the number of versions.

## Checklist

- [ ] Grain declared and tested for uniqueness.
- [ ] Every foreign key resolves to a dimension row (unknown member for missing).
- [ ] Measures classified as additive, semi-additive or non-additive.
- [ ] Conformed dimensions reused across facts.
- [ ] SCD type chosen per attribute and documented.
- [ ] SCD2 joins use the validity interval.

## References

- Kimball Group, Dimensional Modeling Techniques: https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/
