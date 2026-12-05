# Security and privacy

> Team default. Where the project already follows a different convention, follow the project and point out the difference.

## Secrets
- No passwords, tokens, keys or connection strings in code, notebooks, configuration files, logs or tickets. Use the platform's secret store or workload identity.
- Placeholders in examples look like placeholders (`<token>`), never like real values.

## Access
- Grants go to groups, never to individual people; tables and schemas are owned by groups or service principals.
- Least privilege: consumers read gold; only pipelines write; nobody has `ALL PRIVILEGES` or a basic owner/editor role in PROD.
- Grants are managed as code and reviewed like code.

## Personal data
- Columns with personal data are tagged and masked or restricted; access is granted to the groups that need it, with a reason.
- Personal data is not copied into lower environments, exports, logs, tickets or messages; use synthetic or masked data.
- Deletion and retention rules for personal data are implemented in the pipeline, not left to manual work.
