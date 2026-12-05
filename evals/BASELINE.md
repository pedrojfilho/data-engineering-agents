# Eval baseline

First measurement of the agents against the [fixtures](../fixtures/README.md), with a real model. See the [evals README](README.md) for how runs are scored.

## Setup

| | |
|---|---|
| Date | 2026-12-05 |
| Plugin | 0.7.0 |
| Model | Sonnet (the model every agent uses by default) |
| CLI | Claude Code 2.1.335, non-interactive, read-only tools (`Read`, `Grep`, `Glob`) |
| Runs | 15: 13 fixtures, two of them with two agents; one run each, 4 in parallel |
| Command | `python evals/run_eval.py --model sonnet --jobs 4` |

## Result

**Recall 75/75 (100%), 6 false positives in 117 findings, 14 of 15 runs pass. Cost 1.31 USD in total, about 50 seconds per run.**

| Fixture | Agent | Recall | False positives | Duplicates | Result | Cost (USD) | Time (s) |
|---|---|---|---|---|---|---|---|
| `airflow-env-dependencies` | `orchestration-engineer` | 100% | 0 | 0 | pass | 0.08 | 50 |
| `architecture-layer-violations` | `data-architect` | 100% | 0 | 0 | pass | 0.09 | 60 |
| `cicd-bundle-deployment` | `platform-engineer` | 100% | 3 | 0 | **fail** | 0.10 | 64 |
| `communication-drafts` | `tech-writer` | 100% | 1 | 0 | pass | 0.08 | 46 |
| `data-vault-hash-mismatch` | `data-modeler` | 100% | 0 | 0 | pass | 0.08 | 48 |
| `data-vault-hash-mismatch` | `senior-data-engineer` | 100% | 0 | 0 | pass | 0.09 | 51 |
| `databricks-cost-waste` | `finops-optimizer` | 100% | 0 | 0 | pass | 0.11 | 62 |
| `dbt-incremental-schema` | `dbt-engineer` | 100% | 1 | 0 | pass | 0.08 | 44 |
| `incident-wrong-catalog` | `dataops-sre` | 100% | 0 | 2 | pass | 0.11 | 60 |
| `join-fanout-scd2` | `data-modeler` | 100% | 0 | 0 | pass | 0.07 | 39 |
| `join-fanout-scd2` | `data-quality-engineer` | 100% | 0 | 0 | pass | 0.07 | 39 |
| `permissions-overgrant` | `governance-security` | 100% | 0 | 0 | pass | 0.08 | 44 |
| `pyspark-skew-collect` | `senior-data-engineer` | 100% | 1 | 0 | pass | 0.08 | 48 |
| `spark-pruning-small-files` | `spark-performance-tuner` | 100% | 0 | 0 | pass | 0.08 | 47 |
| `streaming-state-checkpoints` | `streaming-engineer` | 100% | 0 | 0 | pass | 0.10 | 59 |

Of the 117 findings, 75 are the planted issues, 2 repeat a planted issue (duplicates), 34 are reasonable extra findings listed in the answer keys, and 6 are false positives.

### The 6 false positives

| Fixture | Finding | Assessment |
|---|---|---|
| `cicd-bundle-deployment` | QA and PROD bundles deployed under `/Workspace/Shared` | Real and specific (any workspace user can change code that runs as the jobs principal); not in the answer key yet. |
| `cicd-bundle-deployment` | CLI installer piped from an unpinned `main` branch | The allowed `cli-install` topic, in words its patterns miss. |
| `cicd-bundle-deployment` | Schedule is active in QA | Speculative: assumes QA needs no daily loads. Reported in all three runs. |
| `communication-drafts` | Row count comparison lacks table and period | A fair clarity point about the draft. |
| `dbt-incremental-schema` | Hourly build deduplicates the entire event history | The allowed `staging-dedup-over-history` topic, in words its patterns miss. |
| `pyspark-skew-collect` | Returner flag and count can be NULL for guest orders | Plausible data quality point, not planted. |

The answer keys were not changed after this run, so these six stay as measured. They are candidates for the next calibration.

## How the baseline was reached

The answer keys were written before any run. Three full runs followed; the numbers below are each run's own answers, scored with the final scorer and answer keys.

| Run | Before the run | Recall | False positives | Passed | Cost (USD) |
|---|---|---|---|---|---|
| 1 | Keys as written for Phase 4 | 75/75 | 44 with the scorer of the time; 8 now | 7/15 then; 14/15 now | 1.52 |
| 2 | Keys calibrated on run 1 | 74/75 then; 75/75 now | 23 then; 11 now | 10/15 then; 14/15 now | 1.42 |
| 3 | Keys calibrated on run 2; prompt asks for specific findings | 75/75 | 6 | 14/15 | 1.31 |

Changes between the runs:

- **Scorer**: a finding whose title names an issue already found by another finding is a duplicate, not a false positive; credit goes to the finding whose title names the issue.
- **Fixture errors** found by the agents: a PROD date that fell on a Wednesday in a team that deploys on Tuesdays and Thursdays, and a rerun step written in the incident notes but not accepted there by the answer key.
- **Patterns**: five patterns that also matched other problems were made specific; one planted issue was missed in run 2 only because of its wording ("scheduled by both Databricks and Airflow").
- **Allowed findings**: specific problems the agents raised beyond the planted ones, such as sessions split at midnight, deduplication without a tie-breaker, a currency column ignored in a sum.
- **Prompt and method**: before run 3, the eval prompt says the fixture is an excerpt of a repository (agents had reported referenced files as missing) and asks for problems the files show, not generic hardening advice. The `working-method` skill got the same principle for real reviews. Findings went from 164 in run 2 to 117 in run 3, with the same recall.

Run 1 and run 2 numbers "now" are optimistic: the keys were calibrated on those answers. Run 3 is the only run measured with keys it did not influence.

## What this baseline does not show

- **One run per fixture.** Models are not deterministic; repeated runs are needed to know the spread.
- **One model.** Haiku and Opus are not measured yet.
- **Small synthetic fixtures.** Every planted issue was found, which says the fixtures are not hard enough to separate good from very good. Harder fixtures (larger projects, subtler issues, more decoys) are the next step for the evals.
- **Regex matching.** Matches were checked by hand for this baseline; a broad pattern can still credit a finding that is about something else.
