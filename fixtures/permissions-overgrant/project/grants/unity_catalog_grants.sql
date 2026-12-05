-- Access for the retail data platform in PROD.

GRANT USE CATALOG ON CATALOG prod_retail TO `sp-retail-etl`;
GRANT USE SCHEMA, CREATE TABLE, SELECT, MODIFY ON SCHEMA prod_retail.bronze TO `sp-retail-etl`;
GRANT USE SCHEMA, CREATE TABLE, SELECT, MODIFY ON SCHEMA prod_retail.silver TO `sp-retail-etl`;
GRANT USE SCHEMA, CREATE TABLE, SELECT, MODIFY ON SCHEMA prod_retail.gold TO `sp-retail-etl`;

GRANT ALL PRIVILEGES ON CATALOG prod_retail TO `data-engineers`;

GRANT USE CATALOG ON CATALOG prod_retail TO `analysts`;
GRANT USE SCHEMA, SELECT ON SCHEMA prod_retail.gold TO `analysts`;

GRANT USE CATALOG ON CATALOG prod_retail TO `marketing-analysts`;
GRANT USE SCHEMA, SELECT ON SCHEMA prod_retail.gold TO `marketing-analysts`;
GRANT USE SCHEMA, MODIFY ON SCHEMA prod_retail.silver TO `marketing-analysts`;

GRANT USE CATALOG ON CATALOG prod_retail TO `account users`;
GRANT USE SCHEMA ON SCHEMA prod_retail.silver TO `account users`;
GRANT SELECT ON TABLE prod_retail.silver.customers TO `account users`;

ALTER SCHEMA prod_retail.gold OWNER TO `maria.silva@example.com`;
