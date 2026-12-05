# Databricks notebook source
catalog = dbutils.widgets.get("catalog")

spark.sql(f"""
CREATE OR REPLACE TABLE {catalog}.gold.fct_app_events_daily AS
SELECT
  event_date,
  app_id,
  platform,
  country,
  COUNT(*)                  AS events,
  COUNT(DISTINCT device_id) AS active_devices
FROM {catalog}.silver.app_events
GROUP BY event_date, app_id, platform, country
""")
