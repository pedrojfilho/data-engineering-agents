# Roadmap

## Phase 0: Foundation ✅ (this PR)
- Plugin and marketplace manifests
- Repository layout, license, contributing guide
- Templates for agents and skills
- Structure validator + CI (with secret scanning)

## Phase 1: MVP team
- Agents: `senior-data-engineer`, `data-quality-engineer`, `governance-security`, `platform-engineer`
- Skills: `medallion-architecture`, `incremental-loading`, `data-quality-checks`, `unity-catalog-permissions`, `databricks-asset-bundles`, `azure-devops-yaml-pipelines`
- Commands: `/de-review-pipeline`, `/de-validate`

## Phase 2: Fixtures and evals
- Synthetic projects with planted issues, each with an `expected.yaml` answer key:
  - PySpark job with skew and `collect()`
  - dbt incremental model without `unique_key`
  - Non-idempotent Airflow DAG
  - Over-permissive Unity Catalog grants
  - Pipeline without duplicate checks
- Eval runner: runs an agent on a fixture and scores **recall** (issues found) and **false positives**
- Targets: recall ≥ 80%, ≤ 2 false positives per review

## Phase 3: Full team
- `data-architect`, `spark-performance-tuner`, `dbt-reviewer`, `airflow-reviewer`, `dataops-sre`, `finops-optimizer`
- Commands: `/de-plan`, `/de-permissions-audit`, `/de-optimize`, `/de-incident`
- Hooks: guard destructive SQL on production targets, secret detection, `sqlfluff`/`ruff` after edits

## Phase 4: Real-world pilot
- Use in day-to-day work, tune prompts from real misses and false positives

## Phase 5: Launch
- Public marketplace release, docs in EN and PT-BR, demo
