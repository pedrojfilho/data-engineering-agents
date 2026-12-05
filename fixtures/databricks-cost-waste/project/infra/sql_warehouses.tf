resource "databricks_sql_endpoint" "bi_finance" {
  name             = "bi_finance"
  cluster_size     = "Small"
  min_num_clusters = 1
  max_num_clusters = 2
  auto_stop_mins   = 0
  warehouse_type   = "PRO"

  tags {
    custom_tags {
      key   = "cost_center"
      value = "cc-2100"
    }
    custom_tags {
      key   = "team"
      value = "finance-bi"
    }
  }
}
