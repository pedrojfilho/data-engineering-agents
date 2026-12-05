---
description: Prepare the release plan for a branch or PR - components touched, downstream impact, deployment order, QA validation, PROD approval, post-deployment checks, rollback per component and communication.
argument-hint: "[branch, PR or change description] [target environment]"
---

# Release checklist

Change: $ARGUMENTS (if empty, use the current branch against the main branch, and ask for the target environment).

## Steps

1. **Collect the change.** Read `DATA_PLATFORM.md` if it exists. From git (`git log`, `git diff --stat` against the main branch) list the components touched: tables and DDL, dbt models, jobs and bundles, DAGs and schedules, grants, CI/CD pipelines, configuration per environment.

2. **Impact analysis.** Using the `lineage-and-dependencies` skill, list the downstream consumers of every changed table or model, and the upstream changes this release depends on (other repositories, other teams).

3. **Review in parallel**, each with the list of components and the impact analysis:
   - `platform-engineer`: deployment method and targets, CI/CD, environment approvals, rollback of code and configuration.
   - `orchestration-engineer`: only if DAGs, jobs or schedules change - deployment order and dependency risks.
   - `dbt-engineer`: only if dbt models change - which models to build, full refreshes needed, contract and schema changes.
   - `governance-security`: only if grants, service identities or sensitive data change.
   - `data-quality-engineer`: validation in QA and post-deployment checks in PROD.

4. **Consolidate** into the plan, following the `release-management` skill:

```
## Release plan: <change>

Target: <environment>   Owner: <team or person>   Date: [to fill]

### Components and deployment order
1. <component> - <change> - <how it is deployed>

### Impact
<downstream consumers and what they need to do, if anything>

### Pre-PR checklist
- [ ] ...

### QA validation
<checks, queries and expected results>

### PROD approval
<who approves and where>

### Post-deployment checks
- [ ] ...

### Rollback
| Component | How | Recorded before deploy (table version, previous tag) |

### Communication
<who is told, when, through which channel>
```

5. **Optional.** If the user asks, the `tech-writer` agent writes the PR description and the deployment notice from the plan.

Do not deploy, run jobs or change files. Write the plan to a file only if the user asks.
