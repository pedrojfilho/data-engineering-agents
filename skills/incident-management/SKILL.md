---
name: incident-management
description: Incident and problem management for data pipelines - triage and severity, first response, classification against known errors, tracking incidents in work-item tools, detecting successful reruns, recurring incidents as problems, post-incident reviews, and designs for automating the daily failure review end to end. Use when handling pipeline incidents, designing on-call or triage processes, or automating incident handling.
---

# Incident Management

## When to use

- A pipeline failure affects consumers and needs a structured response.
- The same failures keep coming back.
- Someone reviews failures by hand every morning and wants it automated.

## Triage

| Severity | Typical criteria | Response |
|---|---|---|
| SEV1 | Critical consumers blocked or wrong data published | Immediate, communicate status regularly |
| SEV2 | Important dataset late or incomplete, workaround exists | Same day |
| SEV3 | Non-critical failure, auto-recovered or isolated | Next business day |
| SEV4 | Cosmetic, noise, known flaky | Backlog |

Questions to answer first: what is affected (datasets, data products, consumers), since when, is data **wrong** (worse) or only **late**, is it still happening?

## First response

1. Stop the damage: pause downstream publishing if wrong data is spreading.
2. Communicate: short status to affected consumers (what, impact, next update time).
3. Investigate with the `working-method` skill; separate symptom from root cause.
4. Recover: rerun, backfill or restore; confirm data is correct afterwards.
5. Close with evidence and, if recurrent, open a problem.

## Incidents vs problems

- **Incident**: one occurrence; goal is to restore service.
- **Problem**: the underlying cause of one or more incidents; goal is to prevent recurrence.
- Open a problem when the same known error appears repeatedly, or when the workaround is manual and frequent.

## Automating the daily failure review

```
Scheduled job (e.g. 07:00)
  → collect failures of the last 24h (Log Analytics, system tables, orchestrator API)
  → keep only the first error per run; check whether a later rerun succeeded
  → classify with the known-error catalog (see the log-analysis skill)
  → create or update a work item per incident (Azure DevOps, Jira, ...)
  → close work items whose runs recovered, with a comment
  → daily report grouped by data product and impacted datasets
```

Design notes:
- **Idempotent**: re-running the automation must not create duplicate work items (use the run id as a key).
- **Identity**: authenticate with a managed identity or service principal, never a personal token.
- **Human in the loop** for unknown errors and for anything that changes data.
- **Measure**: incidents per data product, mean time to recover, share auto-classified.
- **Generative AI** (for example retrieval over past incidents to suggest causes) can help triage; keep a human reviewing suggestions, and never send secrets or personal data to models without approval.

## Post-incident review

```
Summary: what happened, impact, duration
Timeline: detection, response, recovery (with times)
Root cause: with evidence
What went well / what did not
Actions: owner and date for each (prevention, detection, documentation)
```

Blameless: focus on systems and processes, not people.

## Checklist

- [ ] Severity and impact stated.
- [ ] Consumers informed when affected.
- [ ] Root cause confirmed with evidence.
- [ ] Data correctness verified after recovery.
- [ ] Recurring incidents linked to a problem with an owner.

## References

- Google SRE book, managing incidents: https://sre.google/sre-book/managing-incidents/
