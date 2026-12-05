# Data platform: commercial data

## Team and channels
- Commercial data team. Tickets in the `DATA` project; notices to consumers in `#sales-data-consumers` and the Sales Analytics mailing list.
- Notices for the sales operations team in Lisbon are written in Portuguese from Portugal (pt-PT). Everything else is written in English.

## Environments and releases
- Environments: QA and PROD. A release goes to QA first; PROD deployments happen on Tuesdays and Thursdays, after approval by the data product owner.
- Consumers are told about a PROD deployment before it happens, including every change to a metric definition.

## Communication rules
- Every fact in a message (dates, times, environments, numbers, causes) must come from the release notes, validation results or investigation notes.
- Unknown values are written as placeholders, such as `[PR link]`.
- Messages never include secrets, connection details or personal data about customers or employees.
