# From files to live data

How to feed the engine with live sources instead of exported files. The rules and the balance calculation do not change: only the importers do.

Facts about Wave and Yango come from their public documentation, read on 20 December 2026. **Not verified** marks what the documentation does not say. Nothing here was tested against a real account.

## 1. Principle: one importer per source, one fixed schema

Each importer writes the same columns the engine already reads. If a source changes, one importer changes.

| Importer | Replaces | Writes to table | Key |
| --- | --- | --- | --- |
| Wave transactions | `wave_business_transactions.csv` | `wave_transactions` | `transaction_id` |
| Cash form | `whatsapp_ops_group_export.txt` | `cash_payments` | receipt number |
| Yango activity | `yango_daily_earnings.csv` | `yango_days` | driver ID + date |
| Downtime form | `downtime_log.csv` | `downtime_events` | event ID |
| Register screens | `drivers.csv`, `vehicles.csv`, `vehicle_assignments.csv` | same names | codes |

```mermaid
flowchart LR
  W[Wave Business API] -->|webhook: new payment| I[Importers]
  W -->|daily list| I
  Y[Yango Fleet API] -->|daily poll| I
  C[Cash form] --> D
  T[Downtime form] --> D
  I --> D[(Postgres)]
  D --> E[Engine, 07:00]
  E --> D
  D --> A[Ops app]
```

## 2. Wave Business

This is Wave mobile money (wave.com), not the accounting product waveapps.com.

| Need | What the documentation says | Source |
| --- | --- | --- |
| Access | Keys are created in the developer section of the Wave Business Portal, by an admin. Each key is tied to one wallet | [Business APIs](https://docs.wave.com/business) |
| Instant notice of a payment | Webhook event `merchant.payment_received`, with transaction ID, amount, fee, sender's phone, custom fields and time | [Webhooks](https://docs.wave.com/webhook) |
| Security | The recommended method signs each request (HMAC-SHA256, header `Wave-Signature`). Reject requests older than 5 minutes | [Webhooks](https://docs.wave.com/webhook) |
| Reliability | Answer within 5 seconds with a 2xx code. Wave retries for up to 3 days. Events can be missed, repeated or out of order | [Webhooks](https://docs.wave.com/webhook) |
| Full list for one day | `GET /v1/transactions?date=YYYY-MM-DD`, in pages. Fields include `transaction_id`, `amount`, `fee`, `balance`, `counterparty_mobile`, `payment_reason`, `is_reversal` | [Balance and reconciliation](https://docs.wave.com/balance-api) |
| Payment with a built-in reference | A checkout session accepts `client_reference` and can be restricted to one payer phone. It expires after 30 minutes by default | [Checkout](https://docs.wave.com/checkout) |

**A detail that shapes the design.** The documented webhook example has no `payment_reason`, but the daily list does. The engine looks for the driver code in that field first. So:

1. The **webhook** stores the payment at once and shows it as received, matched by phone.
2. The **daily list** is the accounting record. Each morning, import the previous day and the current day. It adds the payment message and any payment the webhook missed.
3. **Reconcile**: every `transaction_id` from the webhook must be in the daily list with the same amount. Any difference raises a flag.

Not verified: how far back the daily list goes, how long Wave takes to enable API access in Côte d'Ivoire, and whether API use has a cost.

## 3. Yango Fleet API

| Need | What the documentation says | Source |
| --- | --- | --- |
| Access | Partner ID, client ID and secret key, from Settings → API in the fleet control room. Only the "Director" role can edit it | [Authorization](https://fleet.yango.com/docs/api/en/authorization) |
| Address | `https://fleet-api.yango.tech` | [Interaction](https://fleet.yango.com/docs/api/en/interaction) |
| Drivers and cars | `POST /v1/parks/driver-profiles/list`, `POST /v1/parks/cars/list` | [Resources](https://fleet.yango.com/docs/api/en/all-resources) |
| Trips | `POST /v1/parks/orders/list`. Each order has status, end time, payment method, price, driver and car | [Orders](https://fleet.yango.com/docs/api/en/openapi/Orders/v1parksorderslist-post) |
| Driver's online time | `GET /v2/parks/contractors/supply-hours` | [Resources](https://fleet.yango.com/docs/api/en/all-resources) |
| Account movements | `POST /v2/parks/driver-profiles/transactions/list` | [Resources](https://fleet.yango.com/docs/api/en/all-resources) |
| Charge a driver | `POST /v3/parks/driver-profiles/transactions`. A negative amount is deducted from the balance. It needs an idempotency token and accepts a minimum balance. One transaction type is `rent` | [Create transaction](https://fleet.yango.com/docs/api/en/openapi/Transactions/v3parksdriver-profilestransactions-post) |

**Daily poll:** at 06:30, read the previous day's completed orders and add them up per driver and day. This gives the same table as today's export. Poll again for the last 3 days to catch late changes.

Error 429 means too many requests, but no limit is published. Not verified: request limits, and that the API is enabled for partners in Côte d'Ivoire.

Charging drivers is **not** part of this plan. See the recommendation in [part_a.md](part_a.md).

## 4. Cash: a form instead of WhatsApp

The cash desk picks the driver from a list and types the amount. The form adds the time and the cashier, and gives a receipt number that the driver receives on WhatsApp.

| Problem in February | With the form |
| --- | --- |
| Four ways to write the same amount ("22 000 F", "22k", "vingt-deux mille"…) | One numeric field |
| Driver identified by surname | Picked from a list |
| A correction arrives as a second message | The entry is cancelled with a reason and entered again. Nothing is erased |
| No proof for the driver | Receipt number |

The WhatsApp importer stays during the first two weeks, to compare both. Then it is removed.

## 5. Database: Postgres, for example Supabase

Same tables and column names as today's files. Three rules protect the money:

```sql
create table wave_transactions (
  transaction_id text primary key,   -- the same payment can never count twice
  timestamp timestamptz not null,
  type text not null,
  amount integer not null,
  counterparty_mobile text,
  payment_reason text,
  status text not null,
  imported_at timestamptz not null default now()
);
```

- Importing twice is safe: an existing `transaction_id` is ignored. This alone removes the duplicate found on 17 February.
- Raw rows are never edited. Decisions go in separate tables, as in `data/manual/` today, with who decided and when.
- Each run stores its balances with the date, so "what did we tell this driver on Monday?" has an answer.

This also fixes the limitation of the hosted demo, where decisions are lost on restart. The live app needs a login per person: it shows names, phones and debts.

## 6. Morning run at 07:00

| Time | Step |
| --- | --- |
| 06:30 | Import Wave and Yango for the previous day |
| 06:45 | Reconcile webhook and daily list |
| 07:00 | Run the engine: balances, flags, summary, reminder drafts |
| 07:05 | Post the summary to the ops team |
| 08:00 | Ops reviews the flags, then sends the reminders |

Any scheduler works, for example cron or GitHub Actions. If an import fails, the run stops and alerts ops. It must not publish balances from partial data.

## 7. From 21 cars to hundreds

| What grows | Today | What to change |
| --- | --- | --- |
| Calculation | 22 drivers, about 2 seconds | Nothing at a few hundred drivers. Compute only the open month |
| Unmatched payments | 1 of 324 after the aliases | Payment links with a built-in reference, so drivers stop typing codes |
| Payers who are not drivers | 2 known, in a file | Drivers register extra numbers in their app |
| Review work | One list | Assign flags to people, by zone or by supervisor |
| Reminders | Copied by hand | WhatsApp Business API, still with human approval for firm messages |
| Rules | One `config.yaml` | Same, with dates of validity when a rate changes during a month |
