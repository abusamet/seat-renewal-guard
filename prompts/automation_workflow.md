# Automation workflow — weekly renewal sweep

1. Export the seat ledger to CSV (no credential columns).
2. Run: `python -m seat_renewal_guard seats.csv --format json --messages > audit.json`
3. In CI or cron, add `--strict` so double-sold seats, over-capacity
   accounts, expired-but-active rows, or credential columns fail the job.
4. Send the EN/BN reminder drafts for seats expiring within 7 days after
   human review; log who renewed and update `end_date`/`paid_bdt`.
5. Track `renewal_revenue_next_30d_bdt` weekly to forecast cash flow.
6. Archive the JSON audit with the week's date for dispute evidence.
