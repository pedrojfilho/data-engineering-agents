---
name: semantic-layer
description: Semantic layer and metrics patterns - defining metrics once with entities, dimensions and measures, additive, semi-additive and non-additive metrics, ratios and distinct counts, time grains, time zones and fiscal calendars, joins that inflate metrics, dbt Semantic Layer (MetricFlow), LookML, Power BI semantic models and warehouse-native metric views, ownership and reconciliation. Use when designing, reviewing or debugging metrics, KPIs, a semantic layer or BI models, or when two reports disagree on a number.
---

# Semantic Layer

## When to use

- Defining KPIs and metrics that several dashboards, tools or teams use.
- Two reports show different values for "the same" metric.
- Reviewing a dbt Semantic Layer, LookML project, Power BI semantic model or metric views.

## What it is

A semantic layer defines, once, **what a metric means** (its source, aggregation, filters and grain) and **how it can be sliced** (dimensions and the joins to reach them). BI tools, notebooks and APIs ask for "revenue by month and channel" instead of re-implementing the SQL.

| Option | Where metrics live |
|---|---|
| dbt Semantic Layer (MetricFlow) | YAML next to dbt models; queried through dbt's APIs and integrations |
| Looker (LookML) | LookML views and explores |
| Power BI semantic models | DAX measures; Direct Lake on Fabric, import or DirectQuery elsewhere |
| Cube, AtScale and similar | Independent semantic layer serving several tools |
| Warehouse-native | Databricks metric views, Snowflake semantic views (check availability in your edition) |

Use the one the project already has (`DATA_PLATFORM.md`); the principles below apply to all of them.

## Kinds of metrics

| Kind | Example | Rule |
|---|---|---|
| Additive | Revenue, quantity | Sum across every dimension |
| Semi-additive | Account balance, stock on hand, headcount | Sum across entities, but take the **last** (or average) value over time, never the sum |
| Non-additive | Conversion rate, average order value, margin % | Compute from additive components at the requested grain: `sum(revenue) / count(orders)`, never an average of averages |
| Distinct counts | Active customers | Recount at each grain: daily actives do not add up to monthly actives |

## Example: dbt Semantic Layer

```yaml
semantic_models:
  - name: orders
    model: ref('fct_orders')
    defaults:
      agg_time_dimension: order_date
    entities:
      - name: order
        type: primary
        expr: order_id
      - name: customer
        type: foreign
        expr: customer_id
    dimensions:
      - name: order_date
        type: time
        type_params:
          time_granularity: day
      - name: channel
        type: categorical
      - name: status
        type: categorical
    measures:
      - name: revenue
        agg: sum
        expr: net_amount
      - name: order_count
        agg: count_distinct
        expr: order_id

metrics:
  - name: revenue
    label: Revenue
    description: Net amount of completed orders, in EUR, excluding VAT.
    type: simple
    type_params:
      measure: revenue
    filter: "{{ Dimension('order__status') }} = 'completed'"
  - name: orders
    label: Orders
    type: simple
    type_params:
      measure: order_count
  - name: average_order_value
    label: Average order value
    type: ratio
    type_params:
      numerator: revenue
      denominator: orders
```

The YAML spec changes between dbt versions; check the syntax for the version in use.

## Design rules

- **One definition per metric**, with an owner, a description in business words, the unit and currency, and the filters it applies (for example "completed orders only, excluding VAT").
- **Grain is explicit**: each semantic model (or view, or table) has a primary entity; facts at different grains are different models.
- **Joins must not inflate metrics**: joining a fact to a table at a finer grain (order to order lines, customer to addresses) multiplies measures. Declare relationships with the right cardinality and test the keys (see `join-integrity`).
- **Time**: one agreed time zone for day boundaries, a time spine or date dimension for gaps, and fiscal calendars defined in the data, not in each dashboard.
- **History**: decide whether a metric uses the dimension's value at the time of the event or today's value (SCD type 2 as-of join vs current row; see `dimensional-modeling`).
- **Access**: row-level security defined in one place (warehouse or semantic layer) and consistent across tools.
- **Performance**: pre-aggregated tables, caching or materializations for heavy metrics; keep their definitions generated from, or tested against, the semantic definition.

## When numbers disagree

1. Write down both definitions: source table, filters, aggregation, time zone, date used (order date vs ship date vs invoice date), currency, as-of logic.
2. Compare at the lowest common grain (per day, per entity) to find where they diverge.
3. Typical causes: different filters (cancelled orders, test accounts, VAT), fan-out joins, averages of averages, summed distinct counts, time zone boundaries, late-arriving data, different refresh times.
4. Fix the definition in one place and retire the duplicate.

## Anti-patterns

- The same KPI defined in several dashboards with slightly different logic.
- Averages of averages, summed ratios, summed balances over time.
- Metric logic only inside a BI tool where nothing tests it.
- Measures defined on a model whose joins duplicate rows.
- Metrics without an owner or description.

## Checklist

- [ ] Each metric has one definition, an owner, a description, a unit and its filters.
- [ ] Additivity handled: semi-additive over time, non-additive from components, distinct counts recounted.
- [ ] Grain and join cardinality declared and tested.
- [ ] Time zone, date column and calendar agreed and documented.
- [ ] Key metrics reconciled with a trusted source (finance, operational system) before publishing.

## References

- dbt Semantic Layer: https://docs.getdbt.com/docs/use-dbt-semantic-layer/dbt-sl
- MetricFlow metrics: https://docs.getdbt.com/docs/build/metrics-overview
- LookML: https://cloud.google.com/looker/docs/what-is-lookml
- Power BI semantic models: https://learn.microsoft.com/power-bi/connect-data/service-datasets-understand
