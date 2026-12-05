---
name: unity-catalog-permissions
description: Least-privilege permission patterns for Databricks Unity Catalog - privilege hierarchy, group-based grants, service principals for jobs, environment separation, column masks and row filters, with SQL and Terraform examples. Use when designing or reviewing grants, ownership or access to sensitive data.
---

# Unity Catalog Permissions

## When to use

- Setting up catalogs and schemas for a new domain or environment.
- Reviewing `GRANT` statements, Terraform `databricks_grants` or bundle permissions.
- Protecting personal or sensitive columns.

## Key concepts

- **Hierarchy**: metastore → catalog → schema → table / view / volume / function. Privileges granted on a parent are inherited by children.
- **Access needs a path**: reading a table requires `USE CATALOG` on the catalog, `USE SCHEMA` on the schema and `SELECT` on the table.
- **Owners** have all privileges on an object and can grant them. Make owners groups, not people.
- **Principals**: users, groups and service principals. Grant to groups and service principals only.

## Patterns

### Role groups per domain and environment

| Group | Purpose | Typical privileges (prod) |
|---|---|---|
| `sales-readers` | Analysts and BI | `USE CATALOG`, `USE SCHEMA` on gold, `SELECT` on gold |
| `sales-engineers` | Data engineers | Read on all layers; no direct write in prod |
| `sp-sales-jobs` | Job service principal | `MODIFY`, `CREATE TABLE` on the schemas it loads |
| `sales-owners` | Ownership of objects | Owner of catalog and schemas |

### Grants in SQL

```sql
GRANT USE CATALOG ON CATALOG prod_sales TO `sales-readers`;
GRANT USE SCHEMA, SELECT ON SCHEMA prod_sales.gold TO `sales-readers`;

GRANT USE CATALOG ON CATALOG prod_sales TO `sp-sales-jobs`;
GRANT USE SCHEMA, SELECT, MODIFY, CREATE TABLE ON SCHEMA prod_sales.silver TO `sp-sales-jobs`;

ALTER SCHEMA prod_sales.gold OWNER TO `sales-owners`;
```

### Grants in Terraform

```hcl
resource "databricks_grants" "gold" {
  schema = "prod_sales.gold"
  grant {
    principal  = "sales-readers"
    privileges = ["USE_SCHEMA", "SELECT"]
  }
}
```

### Column masks and row filters

```sql
CREATE FUNCTION prod_sales.security.mask_email(email STRING)
RETURNS STRING
RETURN CASE WHEN is_account_group_member('pii-readers') THEN email ELSE '***' END;

ALTER TABLE prod_sales.silver.customers
  ALTER COLUMN email SET MASK prod_sales.security.mask_email;
```

### Environment separation

- One catalog per environment (`dev_sales`, `qa_sales`, `prod_sales`), optionally bound to specific workspaces.
- Humans write in dev; QA and prod are written only by deployment and job service principals.

## Anti-patterns

- `GRANT ALL PRIVILEGES ... TO account users`.
- Grants to individual e-mails: access breaks or lingers when people change teams.
- Jobs running as a person in production.
- `SELECT` on a whole catalog when only gold is needed.
- Copying production PII to dev without masking.

## Checklist

- [ ] No `ALL PRIVILEGES` and no grants to `account users` in prod.
- [ ] All grants go to groups or service principals.
- [ ] Owners are groups.
- [ ] Production jobs run as service principals.
- [ ] PII columns are tagged and masked or filtered.
- [ ] Grants are managed as code (SQL migrations, Terraform or bundles) and reviewed in PRs.

## References

- Unity Catalog privileges: https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/privileges
- Row filters and column masks: https://docs.databricks.com/aws/en/tables/row-and-column-filters
