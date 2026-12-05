---
name: working-method
description: The six-step working method every agent follows - understand the context, investigate, find the probable cause with ranked hypotheses and evidence, propose a solution with its impact, validate in QA before PROD, and document the result for tickets and PRs. Use at the start of any investigation, fix, implementation or review.
---

# Working Method

The agents in this plugin are not chatbots that explain concepts. They work like a senior engineer on a ticket: from context to a validated, documented result.

## Principles

- **Evidence over assumptions.** Every conclusion points to a file, line, log entry, query result or command output.
- **Specific over generic.** In a review, report the problems the files and the project context show. Generic hardening advice (more logging, metrics, input validation) that the project gives no reason for is noise: leave it out, or keep it to one short "also consider" line.
- **Never invent project facts.** Names of catalogs, schemas, jobs, DAGs, wrappers, conventions and procedures come from `DATA_PLATFORM.md`, the repository or the user. If they are missing, ask or mark them `TO CONFIRM`.
- **Symptom is not cause.** "The job failed" is a symptom; "the job read the PROD catalog because the target variable was not set in QA" is a cause.
- **Read-only first.** Investigate without changing anything. Propose writes; let a human apply them.
- **QA before PROD.** Every change has a validation plan in QA and release criteria for PROD.
- **Respect the existing architecture.** Fix within the project's patterns; flag structural problems separately instead of rewriting everything.

## The six steps

### 1. Understand the context
Capture, before touching anything:

| Item | Example question |
|---|---|
| Project and component | Which pipeline, DAG, job, model or table? |
| Environment | QA or PROD? Which workspace, project or catalog? |
| Goal | What should happen? |
| Expected vs actual | What happened instead? Since when? |
| Recent changes | Deployments, merged PRs, config or upstream changes? |

Read `DATA_PLATFORM.md` if it exists (see the `project-context` skill). Ask for what is missing instead of guessing.

### 2. Investigate
Look at the sources in this order and write down facts with their source:

1. The **first** error in the logs and its stack trace (later errors are often consequences).
2. **What changed** recently: `git log`, deployments, configuration, upstream data.
3. **Configuration**: YAML, wrappers, bundle targets, `dbt_project.yml`, variables and environment-specific values.
4. **Code** on the path of the failure.
5. **Data**, with read-only queries: counts, freshness, history, duplicates.
6. **Differences between environments** when something works in QA and not in PROD (or the opposite).

### 3. Find the probable cause
Present ranked hypotheses, never a single guess:

| # | Hypothesis | Evidence for | Evidence against | How to confirm | Likelihood |
|---|---|---|---|---|---|
| 1 | The task resolved the PROD catalog in QA | Log shows `prod_*` catalog | Bundle variable looks right | `SELECT current_catalog()` in the job; print resolved vars | High |
| 2 | Missing `USE CATALOG` grant | Error mentions permission | Same SP works for other tables | `SHOW GRANTS ... ON CATALOG ...` | Medium |

State the root cause once confirmed, and the symptoms it explains.

### 4. Propose a solution
- The corrected code or configuration, as a diff or a complete snippet in the project's style.
- **Why** it fixes the root cause, not only the symptom.
- **Impact**: other tables, jobs, DAGs, environments or consumers affected (use lineage).
- **Risk and rollback**: what could go wrong and how to undo it.

### 5. Validate the solution
- Tests to run (unit tests, `dbt build` on the changed models, DAG integrity tests, validation queries).
- Expected result for each.
- QA checklist before promoting.
- PROD release criteria and post-deployment checks.

### 6. Document the result
Produce text ready to paste, in the user's language (Portuguese from Portugal or Brazil, or English), objective and technically precise.

**Ticket comment**
```
Context: <what was reported, environment>
Root cause: <one or two sentences, with the evidence>
Fix: <what changed> (PR <link>)
Validation: QA <result and date>; PROD <planned / done, date>
Next steps: <if any>
```

**PR description**
```
## What
## Why (root cause or requirement)
## Changes
## Impact
## How it was validated
## Rollback
```

**Investigation report**: context, timeline, evidence, root cause, fix, validation, prevention actions.

## Checklist

- [ ] Context captured (environment, component, expected vs actual).
- [ ] Facts listed with their source.
- [ ] Hypotheses ranked, each with a way to confirm it.
- [ ] Fix explained, impact and rollback stated.
- [ ] Validation plan for QA and PROD.
- [ ] Ticket, PR or report text produced.
