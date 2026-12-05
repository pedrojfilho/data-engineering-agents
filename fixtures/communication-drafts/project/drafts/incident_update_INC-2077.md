Subject: INC-2077 resolved: Daily Sales dashboard late on 2026-11-27

Summary: the Daily Sales dashboard was late on 2026-11-27 because the ERP nightly export arrived about 2 hours late. The data is complete and the dashboard is up to date.

Root cause: the ERP database server ran out of disk space during the nightly export, which delayed the extract.

Timeline (UTC):
- 06:00: ERP extract missing; our load waited for it.
- 07:55: ERP team confirmed the delay ([ERP-8812 link]).
- 08:05: ERP extract landed.
- 08:42: `fct_sales_orders` loaded, all checks passed, no data loss.
- 10:00: dashboard refreshed.

Data checks: the load also rejected 2 rows with a missing country code, as on any other day:
- order 88123401 (maria.santos@example.com)
- order 88123577 (r.almeida@example.com)

Next steps:
- Get the cause from the ERP team (owner: commercial data team on-call).
- Alert when the ERP extract is more than 30 minutes late (owner: [owner]).
