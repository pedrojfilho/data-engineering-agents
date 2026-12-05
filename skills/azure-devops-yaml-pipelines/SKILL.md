---
name: azure-devops-yaml-pipelines
description: Patterns for reusable Azure DevOps YAML pipelines for data projects - shared templates, PR validation, staged DEV/QA/PROD deployment with environment approvals, service principal authentication and Databricks bundle deploys. Use when creating, migrating from classic releases, or reviewing Azure DevOps pipelines.
---

# Azure DevOps YAML Pipelines

## When to use

- Migrating classic Release pipelines to YAML.
- Many projects copy the same pipeline and drift apart.
- Adding approvals, validation or Databricks deployments to CI/CD.

## Patterns

### Shared template repository

Keep pipeline logic in one repository and reference it from each project:

```yaml
# azure-pipelines.yml in each data project
resources:
  repositories:
    - repository: templates
      type: git
      name: platform/pipeline-templates
      ref: refs/tags/v1.4.0          # pin a version

trigger:
  branches:
    include: [main]

pr:
  branches:
    include: [main]

extends:
  template: databricks-bundle.yml@templates
  parameters:
    bundleName: sales_pipelines
```

### The shared template (simplified)

```yaml
# databricks-bundle.yml in the templates repository
parameters:
  - name: bundleName
    type: string

stages:
  - stage: Validate
    jobs:
      - job: validate
        steps:
          - script: databricks bundle validate -t dev
            displayName: Validate bundle
          - script: python -m pytest tests
            displayName: Unit tests

  - stage: DEV
    dependsOn: Validate
    condition: and(succeeded(), eq(variables['Build.SourceBranch'], 'refs/heads/main'))
    jobs:
      - deployment: deploy_dev
        environment: ${{ parameters.bundleName }}-dev
        strategy:
          runOnce:
            deploy:
              steps:
                - checkout: self
                - script: databricks bundle deploy -t dev

  - stage: PROD
    dependsOn: DEV
    jobs:
      - deployment: deploy_prod
        environment: ${{ parameters.bundleName }}-prod   # approvals configured on this environment
        strategy:
          runOnce:
            deploy:
              steps:
                - checkout: self
                - script: databricks bundle deploy -t prod
```

Add a QA stage the same way. Approvals and checks live on the Azure DevOps **environments**, not in YAML, so they cannot be bypassed by editing the pipeline.

### Authentication

- Use a service connection with workload identity federation, or a service principal with OAuth (`DATABRICKS_CLIENT_ID` / `DATABRICKS_CLIENT_SECRET` from a variable group linked to Key Vault).
- Never store personal access tokens as pipeline variables.

## Anti-patterns

- One full pipeline copy per project: fixes never reach everyone.
- Unpinned template references (`ref: main`): a template change breaks every project at once.
- Deploying to PROD on every PR.
- Approvals implemented as a manual "wait" task instead of environment checks.
- Secrets in plain pipeline variables or in the YAML.

## Checklist

- [ ] Pipeline logic lives in a versioned shared template.
- [ ] PRs run validation and tests only.
- [ ] Deploys happen from `main`, stage by stage.
- [ ] PROD environment has approvals and branch checks.
- [ ] Authentication through a service principal; secrets from Key Vault.

## References

- Azure Pipelines templates: https://learn.microsoft.com/azure/devops/pipelines/process/templates
- Environments and approvals: https://learn.microsoft.com/azure/devops/pipelines/process/environments
- Databricks CI/CD with Azure DevOps: https://docs.databricks.com/aws/en/dev-tools/ci-cd/azure-devops
