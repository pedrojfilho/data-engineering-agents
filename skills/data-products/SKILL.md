---
name: data-products
description: How to define, build and govern data products (data mesh) - ownership, output ports, data contracts, SLAs, versioning and deprecation, with implementations in dbt (groups, access, contracts, versions), Unity Catalog, BigQuery and Snowflake. Use when designing domain-owned datasets, reviewing what a team exposes to others, or introducing data contracts.
---

# Data Products

## When to use

- A domain team exposes data for other teams to consume.
- Consumers keep breaking because producers change tables without notice.
- Introducing data contracts, ownership or versioning.

## What makes a data product

A data product is not "a table". It is a dataset **with an owner and a promise**:

| Property | In practice |
|---|---|
| Owned | A named team is accountable, with a contact |
| Discoverable | Listed in the catalog with description and tags |
| Addressable | Stable names for its output ports (tables, views, shares, APIs) |
| Trustworthy | Quality checks and SLAs (freshness, availability) are published and monitored |
| Self-describing | Schema, grain, semantics and examples documented |
| Secure | Access policies and classification (PII) defined |
| Versioned | Breaking changes go to a new version with a deprecation period |

## Data contract

Write the promise down, next to the code. Example (based on the Open Data Contract Standard):

```yaml
dataProduct: sales-orders
version: 2.0.0
owner: sales-data-team
description: One row per order line, all channels, from 2020 onwards.
outputPorts:
  - name: fct_order_lines
    type: table
    location: prod_sales.gold.fct_order_lines
schema:
  - name: order_line_id
    type: string
    required: true
    unique: true
  - name: order_ts
    type: timestamp
    required: true
  - name: net_amount
    type: decimal(18,2)
quality:
  - rule: unique(order_line_id)
  - rule: freshness(order_ts) < 6h
sla:
  freshness: daily by 07:00 UTC
  support: business hours
classification: internal
```

## Implementation

### dbt
```yaml
groups:
  - name: sales
    owner: {name: Sales Data Team, email: sales-data@example.com}

models:
  - name: fct_order_lines
    group: sales
    access: public            # private / protected / public
    config:
      contract: {enforced: true}
    latest_version: 2
    versions:
      - v: 2
      - v: 1
        deprecation_date: 2027-06-30
```
- `access: public` only on output ports; staging and intermediate models stay `private` or `protected`.
- Enforced contracts fail the build if the schema drifts.
- Exposures declare who consumes the product.

### Platforms
| | Output port | Sharing across teams or orgs | Discovery |
|---|---|---|---|
| Databricks | Schema or views in a domain catalog | Delta Sharing | Unity Catalog tags, descriptions |
| BigQuery | Dataset per product, authorized views | Analytics Hub | Dataplex catalog |
| Snowflake | Secure views in a product schema | Secure Data Sharing, listings | Object tags, comments |

## Anti-patterns

- **Consumers reading internal tables** (bronze/silver/intermediate) of another domain.
- **No owner**, or an owner that is a person instead of a team.
- **Breaking changes in place**: renaming or retyping columns without a new version.
- **One product per table** by default: products should follow business capabilities, not physical tables.
- **Contracts that are not tested**: a contract is only real if the build fails when it is broken.

## Checklist

- [ ] Owner team and contact defined.
- [ ] Output ports explicit; internal models not exposed.
- [ ] Contract with schema, grain, quality rules and SLA, enforced in CI.
- [ ] Versioning and deprecation policy for breaking changes.
- [ ] Classification and access policies defined.
- [ ] Consumers known (exposures, catalog).

## References

- Open Data Contract Standard: https://bitol-io.github.io/open-data-contract-standard/
- dbt model contracts, access and versions: https://docs.getdbt.com/docs/mesh/govern/about-model-governance
