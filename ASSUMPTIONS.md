# Assumptions

One entry per unclear data case. Rule numbers refer to `data/input/README.md`. Amounts in XOF.
"Impact" is the effect on the driver's balance compared with the other plausible reading. Positive balance = driver owes.

Entries marked **NEEDS REVIEW** rest on evidence a human should confirm.

## Payments

| ID | Case | Evidence from data | Decision | Impact on balance |
| --- | --- | --- | --- | --- |
| A-01 | LBP-12: transaction `T_BHGSGQ9S3I1Q9A` appears twice (17/02) | Same ID, all columns identical, `balance_after` did not move | Export duplicate. Count each `transaction_id` once | LBP-12: 14 000 higher than if counted twice |
| A-02 | LBP-12: two payments of 14 000 on 05/02, 74 s apart, then a refund of −14 000 on 06/02 | Two different IDs, both moved `balance_after`. Refund reason: "Remboursement double paiement 05/02" | Both payments are real. Count both, and count the refund as a negative payment (balance definition) | LBP-12: 14 000 higher than if the refund were ignored |
| A-03 | `T_CRE6V6FWZLUZ6W` (18/02, 11 000): code says LBP-03, phone and name are Doumbia Mamadou, LBP-13 | LBP-03 made their own 11 000 payment that day. It is the only day LBP-13 has no payment under their own code. This points to a typing error | In general the code wins over the phone, and the row is flagged. This one payment is moved to LBP-13 in `data/manual/wave_corrections.csv`. Rule 3 asks for a code but does not cover a wrong one | LBP-03: 0 instead of −11 000. LBP-13: 0 instead of 11 000 |
| A-04 | Koffi Adjoua Marie's phone is not registered: 11 payments, 121 000. 6 have no reason, 1 says `LBP4` | Her other reasons all name Konan / LBP-04 ("pour Konan LBP-04"). Her 11 dates are exactly the 11 working days LBP-04 did not pay. Shares a surname with Koffi Arsène (LBP-09), but never mentions him | Third party paying for LBP-04. Credit all 11: 3 match by code (LBP-04 or `LBP4`), 8 through `data/manual/payer_aliases.csv` | LBP-04: 0 instead of 88 000 |
| A-05 | Diomandé Yacouba's phone is not registered: 5 payments, 55 000. One says only "Christian" | The other 4 say `LBP-19 Aka`. LBP-19 is Aka Christian. The 5 dates are exactly the 5 working days LBP-19 did not pay | Third party paying for LBP-19. Credit all 5: 4 match by code, the "Christian" one through `data/manual/payer_aliases.csv` | LBP-19: 0 instead of 11 000 |
| A-06 | **NEEDS REVIEW.** Tanoh Emmanuel, `T_DPBC2ZTDETKJLT` (13/02, 11 000): unknown phone, unknown name, no reason | Only transaction from this payer. No file mentions the name. Nothing links it to one driver | Credit nobody. Keep it in `data/output/unmatched_wave.csv` for ops to trace | None for now. The right driver's balance will drop by 11 000 once identified |
| A-07 | Deposits: LBP-22 50 000 + 50 000 (06/02, 08/02), LBP-21 100 000 (11/02) | Reasons contain "caution". WhatsApp 11/02 confirms the deposit for LBP-21 | Exclude from daily payments and track apart (rule 5) | LBP-22 and LBP-21: each 100 000 higher than if counted |
| A-08 | `transfer_in` of 500 000, `payout` of −185 000 (garage) and −50 000 (office) | Counterparties are the company, a garage and the office | Company cash movements. Exclude. The V-08 repair is not charged to LBP-08 (rule 6, breakdown) | None |
| A-09 | LBP-02 pays cash; amounts are only in WhatsApp. On 10/02 a 22 000 message is corrected to 20 000 | 9 cash deposits from "Caisse Bureau". The same sender corrects the figure 23 minutes later. Only one driver is called Bamba | Cash counts like Wave (rule 3). The correction replaces the first message and is not an extra payment. Cash total 163 000, plus 33 000 by Wave | LBP-02: 13 000. Would be 11 000 without the correction |

## Days due and downtime

| ID | Case | Evidence from data | Decision | Impact on balance |
| --- | --- | --- | --- | --- |
| A-10 | DT-01, LBP-06, 03/02: scheduled oil change, morning only | "Véhicule rendu à 11h". WhatsApp 11:10 agrees. Yango shows 9 trips that day | Not a full day, so due (rule 6) | LBP-06: 0 instead of −11 000 |
| A-11 | DT-02, LBP-15, 03–04/02: car impounded | The vehicle's transport card was missing from its file; the company paid the fine. Car back in the evening of 04/02. No Yango rows on either day | Company-caused, full days. Waive 2 days (rule 6) | LBP-15: 0 instead of 22 000 |
| A-12 | DT-03, LBP-08, from 09/02: breakdown with no end date | WhatsApp 11/02: repaired, driver back "demain matin". Yango: no rows 9–11, trips again from 12/02 | End date = 11/02. Waive 3 days: 9, 10, 11 (rule 6) | LBP-08: 0 instead of 33 000 |
| A-13 | DT-04, LBP-01, 14/02: scheduled maintenance | 14/02 is a Sunday | Nothing was due, so nothing to waive (rule 1) | None |
| A-14 | DT-05, LBP-14, 16–18/02: accident | Comment: driver at fault (ran a red light) | 3 days stay due (rule 6). The repair cost is also the driver's, but no amount is given, so it is left out of the balance | LBP-14: 33 000 instead of 0 |
| A-15 | DT-06, LBP-18, 17–19/02: engine failure reported by the driver only | Ops never saw the car and the driver did not answer. Yango shows 9, 10 and 13 trips on those days | The car worked, so 3 days stay due (rule 6). Flagged `UNVERIFIED_DOWNTIME` for ops to raise with the driver | LBP-18: 33 000 instead of 0 |
| A-16 | **NEEDS REVIEW.** LBP-05 says they sent 11 000 by Wave on 17/02 | Wave has no payment from this phone or with this code on 17/02. Their 17 other payments are all 8 000 | Do not credit a claim with no transaction. Ask the driver for the Wave receipt | LBP-05: 68 000. Would be 57 000 if proven |
| A-17 | LBP-11 sick, "ne travaille pas cette semaine" (message of 16/02) | No Yango rows and no payments 15–20/02. Nothing in the downtime log, so the car was available | Personal reason: 6 days stay due (rule 6) | LBP-11: 66 000 instead of 0 |
| A-23 | Unverified downtime on a day with **no** Yango trips. Does not occur in this dataset | DT-06 is the only unverified entry and has trips on all 3 days | Waive the day if the reason allows it, but keep the `UNVERIFIED_DOWNTIME` flag so ops confirms it | None today |

## Contracts and identity

| ID | Case | Evidence from data | Decision | Impact on balance |
| --- | --- | --- | --- | --- |
| A-18 | LBP-09 left on 10/02: is that day due? What about later payments? | Car returned at about 19:00 on 10/02. Yango shows 19 trips that day. Payments of 10 000 on 15/02 and 20/02; the first says "remboursement dette" | 10/02 is the last working day and is due (rule 8): 9 days. Later payments reduce the debt. `current_vehicle` is empty, so take the rate from the V-09 assignment (11 000) | LBP-09: 85 000. Would be 74 000 if 10/02 were not due |
| A-19 | LBP-21 (from 12/02) and LBP-22 (from 08/02) joined mid-period | `contract_start` = `assigned_from` = first Yango day for both | Days are due from the assignment start date, included: 8 days for LBP-21, 12 for LBP-22 | LBP-21: 3 000. LBP-22: 0 |
| A-20 | LBP-19 has no Yango ID | Unregistered Yango ID `d680975d…` is "Christian A." on V-19's plate, every day of the period | Link this ID to LBP-19 for activity checks. Suggest ops add it to the register | None. Yango data does not enter the balance |
| A-21 | LBP-20's payment on 22/02 at 07:41, reason "samedi" | Before the 08:00 cutoff. Wave times are UTC, which is Abidjan local time | Count it (balance definition) | LBP-20: 0 instead of 14 000 |
| A-22 | Underpayments and overpayments: LBP-05, LBP-07, LBP-10, LBP-16, LBP-21 | Amounts are not multiples of the daily rate (see data profile, section 8) | Credit the exact gross amount and never round to whole days (rule 4). Days behind can be a fraction or negative | None |
