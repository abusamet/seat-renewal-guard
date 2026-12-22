<p align="center"><img src="assets/banner.svg" alt="Seat Renewal Guard banner" width="100%"></p>

<h1 align="center">Seat Renewal Guard</h1>

<p align="center"><strong>Never lose a renewal to a forgotten expiry date — audit your subscription seat ledger offline, catch double-sold seats, and draft EN/BN renewal reminders.</strong></p>

<p align="center">
<img src="https://img.shields.io/badge/license-MIT-green" alt="License">
<img src="https://img.shields.io/badge/CI-GitHub%20Actions-blue" alt="CI">
<img src="https://img.shields.io/badge/version-0.1.0-orange" alt="Version">
<img src="https://img.shields.io/badge/python-3.9%2B-yellow" alt="Python">
<img src="https://img.shields.io/badge/PRs-welcome-brightgreen" alt="PRs Welcome">
</p>

## Why This Exists

Small digital-subscription sellers and team admins in Bangladesh (and
everywhere) track seats in notebooks and spreadsheets: who holds which
profile/seat, when it expires, who still owes money, and what warranty was
promised. The failures are predictable — a seat sold twice, an account with
more active holders than seats, a customer discovering the expiry before the
seller does, and renewal revenue quietly leaking away. Seat Renewal Guard
audits that ledger CSV offline and turns it into a prioritised renewal queue.

**Safety by design:** it never accepts or stores credentials. If your CSV
contains a `password`, `pin`, or `otp` column, the audit flags it as critical
and never echoes the values. Only manage seats you are authorised to
administer, within each provider's terms.

## Key Features

- **Expiry buckets** — expired / expires today / due in 3, 7, 30 days / healthy / closed
- **Double-sold seat detection** — same account + seat label with 2+ active holders
- **Over-capacity accounts** — active holders exceeding the account's seat count
- **Renewal revenue forecast** — taka renewing in the next 7 and 30 days
- **Balances & margin** — outstanding balance, collected, active margin (price − cost)
- **Data-quality findings** — duplicate seat IDs, overlapping terms for the same
  customer+product, warranty shorter than the term, overpayment, bad dates,
  missing phone/product
- **Credential-column guard** — passwords/PINs/OTPs in a ledger are flagged, never printed
- **EN/BN reminder drafts** with masked phone numbers in reports
- **Text / JSON / CSV output** and `--strict` exit code 2 for cron/CI gating
- Zero dependencies — Python 3.9+ standard library only, fully offline

## Architecture

<p align="center"><img src="assets/architecture.svg" alt="Architecture diagram" width="100%"></p>

Ledger CSV → `core.load_seats` (parse + validate) → `core.audit` (buckets,
findings, renewal queue) → `report` (text/JSON/CSV + reminder drafts) → CLI.

## Quick Start

```bash
git clone https://github.com/abusamet/seat-renewal-guard.git
cd seat-renewal-guard
PYTHONPATH=src python -m seat_renewal_guard examples/seats.csv --today 2026-12-22 --messages
```

Expected output begins:

```text
Seat Renewal Guard — audit for 2026-12-22
Seats: 6  Active: 5  Auto-renew: 2
Buckets: closed=1, due_30d=3, due_3d=1, expired=1
Renewal revenue next 7d: Tk 300 | next 30d: Tk 1,750
```

More options:

```bash
PYTHONPATH=src python -m seat_renewal_guard examples/seats.csv --today 2026-12-22 --lang bn --messages
PYTHONPATH=src python -m seat_renewal_guard examples/seats.csv --format json --messages
PYTHONPATH=src python -m seat_renewal_guard examples/seats.csv --format csv
PYTHONPATH=src python -m seat_renewal_guard examples/seats.csv --strict   # exit 2 on critical findings
PYTHONPATH=src python -m pytest -q                                       # run the test suite
```

### Ledger columns

`seat_id, product, plan, customer_name, phone, account_id, seat_label,
account_seats, start_date, end_date, duration_days, warranty_end, price_bdt,
paid_bdt, cost_bdt, status, auto_renew, channel`

`end_date` may be omitted if `duration_days` is given. `status` is one of
`active`, `trial`, `grace`, `cancelled`, `refunded`, `replaced`, `closed`.
See `examples/seats.csv` — all sample data is fictional.

## Agentic Prompts & Automation

- `prompts/system_agent.md` — system prompt for an AI assistant that runs the
  audit, refuses credentials, and presents the renewal queue.
- `prompts/automation_workflow.md` — weekly renewal sweep: export, audit with
  `--strict`, review drafts, send, update the ledger, archive the JSON.

## Limitations

- It audits records; it does not contact providers, verify that a seat works,
  or send messages — reminder drafts need human review and sending.
- Phone masking is for reports; your CSV itself still contains personal data,
  so store it securely and never commit it to a public repo.
- It does not make reselling or sharing accounts compliant with any provider's
  terms — that responsibility stays with the operator.

## Roadmap

- Per-product renewal-rate and churn reporting across weekly snapshots
- Optional iCalendar export of expiry dates
- Bangla-digit and `+880` phone normalisation for duplicate detection

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). PRs welcome — please add tests and
never include real customer data or credentials.

## License

MIT — Copyright (c) 2026 Abu Samet Ibna Haque. See [LICENSE](LICENSE).
