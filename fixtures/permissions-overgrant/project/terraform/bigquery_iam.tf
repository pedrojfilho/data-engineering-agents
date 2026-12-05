variable "project_id" {
  type = string
}

resource "google_bigquery_dataset" "gold" {
  project    = var.project_id
  dataset_id = "gold"
  location   = "EU"
}

resource "google_service_account" "etl" {
  project      = var.project_id
  account_id   = "etl-runner"
  display_name = "BigQuery loading jobs"
}

resource "google_project_iam_member" "etl_owner" {
  project = var.project_id
  role    = "roles/owner"
  member  = "serviceAccount:${google_service_account.etl.email}"
}

resource "google_service_account_key" "etl" {
  service_account_id = google_service_account.etl.name
}

resource "google_project_iam_member" "analysts_editor" {
  project = var.project_id
  role    = "roles/editor"
  member  = "group:analysts@example.com"
}

resource "google_bigquery_dataset_iam_member" "analysts_gold_viewer" {
  project    = var.project_id
  dataset_id = google_bigquery_dataset.gold.dataset_id
  role       = "roles/bigquery.dataViewer"
  member     = "group:analysts@example.com"
}
