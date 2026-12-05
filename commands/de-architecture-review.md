---
description: Architecture review of a data platform, domain or repository - layers, modeling, data products, orchestration and lineage, environments, cost and governance - with findings, a target architecture, decisions to record and a roadmap.
argument-hint: "[repository path, domain folder, or a short description of the platform]"
---

# Architecture review

Target: $ARGUMENTS (if empty, review the whole repository).

## Steps

1. **Context.** Read `DATA_PLATFORM.md` if it exists. Inventory from the repository: platform and cloud, layers, domains, main pipelines, transformation tool, orchestrator, CI/CD, environments and main consumers. Ask the user for anything that cannot be found (do not invent it), and for the goal of the review.

2. **Review in parallel.** Launch at the same time, each with the inventory:
   - `data-architect`: structural problems and target architecture.
   - `data-modeler`: modeling approach and grain of the core tables.
   - `orchestration-engineer`: dependency map and orchestration risks.
   - `dbt-engineer`: only if there is a dbt project.
   - `governance-security`: only if grants, IAM or sensitive data are in scope.

3. **Consolidate** into one report, removing duplicates and ordering by impact.

## Report format

```
## Architecture review: <scope>

### Current architecture
<text diagram + 5 lines>

### Findings
| Severity | Area | Evidence | Impact | Recommendation |

### Target architecture
<text diagram + principles>

### Decisions to record (ADRs)
1. <decision>: options, recommendation, consequences

### Roadmap
- Quick wins (weeks): ...
- Structural (months): ...
```

Read-only: do not change any file.
