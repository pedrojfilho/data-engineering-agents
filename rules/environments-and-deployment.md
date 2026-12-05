# Environments and deployment

> Team default. Where the project already follows a different convention, follow the project and point out the difference.

## Separation
- DEV, QA and PROD have separate catalogs or projects and separate identities. A PROD job never reads or writes QA or DEV data, and the other way round.
- Environment-specific values (catalogs, hosts, connections, job ids) live in configuration per target, never in code.

## Promotion
- QA and PROD are deployed only by the pipeline, only from the main branch, never from a laptop.
- Pull requests run validation (bundle or project validate, unit tests, linters) before merge.
- PROD deployments need an approval, enforced by the CI/CD platform (protected environment, approval gate), not by convention.
- What was validated in QA is what goes to PROD: same commit, same artifact.

## Identities
- Pipelines authenticate with a service principal or workload identity federation; no personal tokens.
- Jobs in QA and PROD run as a service principal, never as the person who deployed them.

## Changes in PROD
- No manual changes to PROD jobs, tables or grants; fixes go through a PR and the pipeline.
- Backfills and reruns in PROD follow a written plan: scope, expected rows, how duplicates are avoided, how to verify.
