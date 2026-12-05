# INC-2077 investigation notes

- 2026-11-27, Daily Sales dashboard late.
- 06:00 UTC: the ERP extract that normally lands at 06:00 had not arrived. Our load waits for it.
- 07:55 UTC: ERP team confirmed in ERP-8812 that their nightly export was delayed. Why it was delayed: they are still investigating, no cause yet.
- 08:05 UTC: ERP extract landed (about 2 hours late).
- 09:42 UTC: `fct_sales_orders` loaded, all checks passed, no data loss.
- 10:00 UTC: Daily Sales dashboard refreshed.

Rejected rows during the load (same as every day, unrelated to the delay):
- order 88123401: customer_email=maria.santos@example.com, country_code missing
- order 88123577: customer_email=r.almeida@example.com, country_code missing

Next steps:
- Ask the ERP team for the cause when they have it (owner: commercial data team on-call).
- Proposal: alert when the ERP extract is more than 30 minutes late (owner: [owner]).
