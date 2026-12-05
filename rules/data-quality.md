# Data quality

> Team default. Where the project already follows a different convention, follow the project and point out the difference.

- Every silver and gold table declares its grain and has a uniqueness test on it.
- Keys are tested for `not null`; foreign keys to dimensions are tested for relationships, with an explicit unknown member when late or missing dimension rows are expected.
- Sources feeding gold have freshness checks with the same threshold as the SLA promised to consumers.
- Critical metrics are reconciled with an independent source (the source system, finance totals) after significant changes.
- A failed check on a gold table blocks publication or alerts the owner; a check nobody looks at is not a check.
- Rejected or quarantined rows are counted and visible, never dropped silently.
- A change to a metric definition is validated in QA by comparing old and new results, and the difference is explained before PROD.
