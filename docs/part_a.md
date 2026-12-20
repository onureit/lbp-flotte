# Part A: data, payments and target system

Evidence marked **(B)** comes from our analysis of the 1–21 February 2027 data. Prices and features are cited; *non vérifié* means no official source was found. Sources were read on 20 December 2026.

## 1. Data the fleet needs

| Entity | Key fields | Why |
| --- | --- | --- |
| Driver | Code, name, all payment phones, Yango ID, contract dates, opening balance | Link payments and trips to a person. **(B)** One driver has no Yango ID, and 2 relatives pay from unknown numbers |
| Vehicle | Code, plate, category, daily rate, document expiry dates | Know the amount due, avoid a car stopped for papers. **(B)** One car was impounded 2 days over a missing document: 22 000 XOF waived, plus the fine |
| Assignment | Vehicle, driver, from, to | Who owes for which day. **(B)** V-09 changed driver during the month |
| Amount due | Driver, date, amount, reason if zero | Explain any balance day by day |
| Payment | Unique ID, time, amount, channel, payer, driver, how it was matched | Count each payment once and prove it. **(B)** One payment was exported twice, another was paid twice and refunded |
| Downtime | Vehicle, start, end, reason, full day or not, verified by whom | Decide what is waived. **(B)** 1 of 6 entries had no end date, 1 was never verified |
| Activity | Driver, date, trips, hours | Check claims. **(B)** A driver reported a 3-day breakdown while completing 32 trips |
| Deposit | Driver, amount, date | Must not be mixed with daily payments |
| Ownership | Car price, share of each payment, amount paid so far | Show drivers their progress. Not in the data today |
| Decision log | Case, decision, who, when | Same answer next time, and an audit trail |

## 2. Where the data comes from

| Data | Source | Method | Frequency | Owner |
| --- | --- | --- | --- | --- |
| Mobile payments | Wave Business | Webhook, then daily list by API | Instant + daily | Automatic, checked by finance |
| Cash | Yopougon office | Form with receipt | At payment | Cash desk |
| Trips, hours, fares | Yango Fleet API | Daily poll | 06:30 | Automatic |
| Downtime | Garage, ops | Form with photo and reason | When it happens | Ops |
| Drivers, cars, assignments | Contracts | Screens in the app | When it changes | Fleet manager |
| Documents | Vehicle file | Expiry dates and scans | When renewed | Fleet manager |
| Rules | Management | `config.yaml` | When it changes | Management |

Technical details and sources: [live_data.md](live_data.md).

## 3. Payment recommendation

| | Wave | Orange Money | MTN MoMo | Cash | Yango deduction |
| --- | --- | --- | --- | --- | --- |
| **Fee for the company** | First 20 000 CFA per day free, then 1 % ([Wave](https://www.wave.com/en/business/); country not stated). **(B)** 1 % on every payment | *Non vérifié*: "speak to your local Orange operator" ([FAQ](https://developer.orange.com/apis/om-webpay/faq)) | *Non vérifié* for Côte d'Ivoire | No fee, but staff time and risk of loss | *Non vérifié* |
| **Reliability** | Webhook retried up to 3 days ([docs](https://docs.wave.com/webhook)) | *Non vérifié* | Callback sent once, no retry. The status can be polled ([docs](https://momoapi.mtn.com/content/html_widgets/i5xpi.html), [FAQ](https://momodeveloper.mtn.com/content/html_widgets/qoftb.html)) | Depends on people. **(B)** 1 of 10 entries was wrong, then corrected | Works only if the driver's balance is high enough |
| **Automation** | Webhook, daily list, payment links with reference ([docs](https://docs.wave.com/checkout)) | Web payment API, available in Côte d'Ivoire ([docs](https://developer.orange.com/apis/om-webpay)) | Request-to-pay API ([docs](https://momoapi.mtn.com/content/html_widgets/i5xpi.html)) | None | Charge by API ([docs](https://fleet.yango.com/docs/api/en/openapi/Transactions/v3parksdriver-profilestransactions-post)) |
| **Convenience** | **(B)** All 22 drivers paid by Wave at least once; 1 pays mostly in cash | One-time code by USSD, then web page | *Non vérifié* | Trip to Yopougon | Nothing to do |

### Recommendation: Wave as the one main channel, cash as a controlled exception

**Why Wave.** Drivers already use it, and it is the only option for which we found both a documented webhook retry *and* a daily list to reconcile against. In the data, fees were 40 440 XOF on 4 044 000 XOF received. At about 240 000 XOF per working day for a full fleet, 1 % is roughly 2 400 XOF per day.

**What to fix.** The weak point is identification, not payment. **(B)** 70 of 324 payments (22 %) did not carry a clean code. Give each driver a personal "Pay" link that opens Wave with their reference already inside. They stop typing codes. A Wave payment page expires after 30 minutes by default ([docs](https://docs.wave.com/checkout)), so our link must create a new one at each click.

**Why not Yango deduction.** It looks ideal: nothing to collect. The data says otherwise.

- **(B)** Riders pay **65 %** of fares in cash, which the driver keeps. Only the rest can sit in the Yango balance.
- **(B)** That rest covers the daily payment on only **56 %** of working days, *before* Yango's commission. If the commission were 15 %, it would be 7 % of days.

It can work later as an agreed way to recover an old debt in small amounts. Test it on a few volunteers, with a written agreement.

**Why not Orange Money or MTN now.** Each adds an integration and a reconciliation. Nothing in the data shows a need for them. Ask the drivers first, and add one only if a real share cannot use Wave.

**Cash** stays possible, only through the form with a receipt.

## 4. Target system

```mermaid
flowchart TB
  subgraph Sources
    W[Wave]
    Y[Yango]
    F[Forms: cash, downtime]
  end
  W --> DB[(Database)]
  Y --> DB
  F --> DB
  DB --> R[Rules engine<br/>balances, flags]
  R --> OPS[Ops app<br/>summary, review, reminders]
  R --> DRV[Driver app]
  OPS -->|decisions| DB
  AI[AI assistant] -.->|suggests| OPS
```

### Where AI adds value, and where it must not be used

| Use AI | Why it fits |
| --- | --- |
| Read free text: what does this message report? | Many wordings. A person confirms the suggestion |
| Suggest who an unknown payer is | Ranks candidates, with the evidence. A person decides |
| Draft answers to drivers in French | Saves writing time. A person sends |
| Read photos of receipts and vehicle papers | Saves typing. Amounts are checked against Wave |

| Do not use AI | Why |
| --- | --- |
| Amounts due, balances, days behind | Must be exact and give the same result every time. A rule does this |
| Crediting a payment | A wrong credit hurts two drivers. Either a rule matches, or a person decides |
| Sanctions, such as taking back a car | A person must decide and be accountable |
| Sending a firm message alone | **(B)** 2 of 9 debtors have an open dispute. Their messages are put on hold |

This project follows the same line: the engine contains no AI call.

### Driver app

Works on a basic Android phone and a weak connection. French first.

| Screen | Content |
| --- | --- |
| Home | What I owe today, my balance, **Pay with Wave** button |
| My account | Day by day: due, paid, waived and why |
| My car | **Progress to ownership**: amount paid, amount left, estimated date. Effect of paying a little more each day |
| Report a problem | Breakdown or accident, with photo. The status shows when ops has verified it |
| Dispute | "I already paid": attach the receipt and follow the answer |

Progress to ownership is the best reason to open the app. **(B)** One driver already pays 15 000 instead of 14 000 every day "to speed up the purchase". Showing progress may encourage others.

The first version can be a WhatsApp message with balance and payment link. Build the app once that is used.

## 5. First four weeks

| Week | Work | Automated | Still manual |
| --- | --- | --- | --- |
| **1. Trust the numbers** | Run the engine on current exports each morning. Review each balance with ops. Agree the rules with management. Request Wave and Yango API access | Balances, flags, summary | Exporting files, checking every balance |
| **2. Clean inputs** | Cash form with receipts. Downtime form. Register all payment phones | Cash and downtime entry | Wave and Yango exports |
| **3. Live Wave** | Database, webhook, daily list. Payment links for 5 drivers, then all | Wave import, matching, reconciliation | Yango export, sending reminders |
| **4. Daily routine** | Yango poll, 07:00 run, summary to the team. Train two people. Compare with the manual method for a full week | Whole morning report | Decisions: disputes, waivers, firm reminders |

If API access is late, weeks 3 and 4 continue with daily exports. The engine works the same way.

**How to measure success**

| Measure | February (B) | Target |
| --- | --- | --- |
| Payments without a clean code | 22 % | Under 5 % |
| Payments nobody can identify | 1 | 0 older than 48 hours |
| Total owed | 321 000 XOF | Falling each week |
| Time to prepare the morning report | To be measured in week 1 | Under 15 minutes |

## 6. Open questions

**For management**

1. What is the car price, and what share of each payment goes to ownership?
2. Is there a late fee, and from how many days behind does the company act?
3. Who can approve a waived day?
4. Is a half day of downtime still due in full? The current rule says yes.
5. Can the deposit cover a debt when a driver leaves? **(B)** LBP-09 left owing 85 000 XOF.
6. Who pays when an accident is the driver's fault, and how is the repair cost recovered?

**For providers** (all *non vérifié*)

1. Wave: the exact merchant fee in Côte d'Ivoire, and the delay to get API access.
2. Yango: is the Fleet API enabled for partners in Côte d'Ivoire? What are the request limits? What is the commission? Can a driver's balance go negative after a charge?
3. Orange Money and MTN: merchant fees, limits and payment delay.

**Legal**

1. Driver consent for automatic deductions and for data use.
