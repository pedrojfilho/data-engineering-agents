---
name: data-vault-modeling
description: Data Vault 2.0 reference - hubs, links, satellites, hash keys and hashdiffs, raw vault vs business vault, PIT and bridge tables, information marts, cross-platform hashing pitfalls and dbt packages. Use when designing or reviewing a Data Vault, or deciding whether Data Vault fits an integration layer.
---

# Data Vault Modeling

## When to use

- Integrating many source systems that change often, with full auditability.
- Reviewing hubs, links and satellites, or the hashing logic behind them.
- Deciding between Data Vault and a dimensional or 3NF integration layer.

## When it fits (and when it does not)

| Fits | Does not fit |
|---|---|
| Many sources for the same business entities | One or two stable sources |
| Strong audit and history requirements | Small team, need for fast delivery |
| Sources and business rules change often | Consumers query the integration layer directly |

Data Vault is an **integration** layer. Consumers read **information marts** (usually dimensional) built on top.

## Building blocks

| Object | Contains | Key columns |
|---|---|---|
| **Hub** | Unique business keys of an entity | `hk_<entity>`, business key, `load_dts`, `record_source` |
| **Link** | Relationships between hubs | `hk_<link>`, hub hash keys, `load_dts`, `record_source` |
| **Satellite** | Descriptive attributes and their history | parent hash key, `load_dts`, `hashdiff`, attributes, `record_source` |

- One satellite per source and per rate of change, so a fast-changing attribute does not version everything.
- **Raw vault**: hard rules only (types, hashing). **Business vault**: derived, computed or cleaned data.
- **PIT (point-in-time)** tables: for each hub key and snapshot date, the satellite rows valid at that moment; avoids complex time joins.
- **Bridge** tables: pre-joined paths across hubs and links for query performance.

## Hash keys

Normalize business keys the **same way everywhere**: cast to string, trim, uppercase, replace nulls with a fixed token, join multi-part keys with a delimiter.

```sql
-- Databricks / Snowflake: md5() returns a hex string
md5(concat_ws('||',
  coalesce(upper(trim(cast(customer_number AS STRING))), '^^'),
  coalesce(upper(trim(cast(company_code   AS STRING))), '^^')))

-- BigQuery: MD5() returns BYTES, convert to hex to match other platforms
TO_HEX(MD5(CONCAT(
  COALESCE(UPPER(TRIM(CAST(customer_number AS STRING))), '^^'), '||',
  COALESCE(UPPER(TRIM(CAST(company_code   AS STRING))), '^^'))))
```

The `hashdiff` of a satellite is the same idea applied to all descriptive columns, in a fixed column order; a new satellite row is inserted only when the hashdiff changes.

## Mapping to the medallion layers

| Medallion | Data Vault |
|---|---|
| Bronze | Staging with source data and hard rules (hash keys computed) |
| Silver | Raw vault and business vault |
| Gold | Information marts (stars, OBTs), PIT and bridge tables |

## dbt

Packages such as `automate_dv` and `datavault4dbt` generate hubs, links, satellites and PITs from metadata. Keep the hashing configuration (algorithm, delimiter, null token, case) identical across all models.

## Anti-patterns

- **Different hashing rules** in different models or platforms: the same customer gets two hash keys.
- **BigQuery `MD5()` compared with a hex string** from another system: never matches.
- **One giant satellite** for all attributes of all sources.
- **Business rules in the raw vault**: they belong in the business vault.
- **BI tools reading hubs and satellites directly**: slow and confusing; build marts.
- **Truncate and reload** of satellites: destroys history, the main reason to use Data Vault.

## Checklist

- [ ] Hashing rules (cast, trim, case, null token, delimiter, algorithm, output encoding) documented and shared.
- [ ] Hubs contain only business keys; links only relationships; satellites only attributes.
- [ ] Satellites split by source and rate of change; inserts driven by hashdiff.
- [ ] Loads are insert-only and idempotent.
- [ ] Consumers read information marts, not the vault.

## References

- Data Vault 2.0 overview: https://www.datavaultalliance.com/
- automate_dv: https://automate-dv.readthedocs.io/
