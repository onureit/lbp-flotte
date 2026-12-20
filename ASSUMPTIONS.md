# Assumptions

One entry per unclear data case.

- **Rule** numbers refer to [data/input/README.md](data/input/README.md). Amounts are in XOF. A positive balance means the driver owes.
- **Evidence** gives the file in `data/input/` and the line in that file, header included.
- **Impact** compares the result with the other plausible reading.
- **Confidence**: *low* means a person should confirm. Low entries are also in `data/manual/low_confidence_assumptions.csv` and raise a `LOW_CONFIDENCE_ASSUMPTION` flag.

## Payments

| ID | Case | Evidence | Decision | Rule | Balance impact | Confidence |
| --- | --- | --- | --- | --- | --- | --- |
| A-01 | LBP-12: the same transaction appears twice | wave 271–272: `T_BHGSGQ9S3I1Q9A`, all columns identical, `balance_after` did not move | Export duplicate. Count each `transaction_id` once | Balance definition | LBP-12: 0 instead of −14 000 | High |
| A-02 | LBP-12: two payments 74 s apart, then a refund | wave 77–78: two IDs, both moved `balance_after`. wave 90: refund of −14 000, "Remboursement double paiement 05/02" | Both payments are real. The refund is a negative payment | 4 | LBP-12: 0 instead of −14 000 if the refund were ignored | High |
| A-03 | Code LBP-03 typed from the phone of LBP-13 | wave 284: `T_CRE6V6FWZLUZ6W`, 11 000, Doumbia Mamadou. LBP-03 made their own payment that day. It is the only working day with no other payment from LBP-13 | Typing error. In general the code wins over the phone and the row is flagged. This one payment is moved to LBP-13 in `data/manual/wave_corrections.csv` | 3 (does not cover a wrong code) | LBP-03: 0 instead of −11 000. LBP-13: 0 instead of 11 000 | High |
| A-04 | Koffi Adjoua Marie is not a registered driver | wave 86, 105, 121, 133, 151, 177, 184, 219, 282, 308, 318: 11 payments, 121 000. Three carry the code of LBP-04, others say "Konan". The dates are exactly the 11 working days LBP-04 did not pay | Pays for LBP-04. Credit all 11, 8 of them through `data/manual/payer_aliases.csv` | 4 | LBP-04: 0 instead of 88 000 | High |
| A-05 | Diomandé Yacouba is not a registered driver | wave 43, 145, 160, 224, 298: 5 payments, 55 000. Four say "LBP-19 Aka", one says "Christian". The dates are exactly the 5 working days LBP-19 did not pay | Pays for LBP-19. Credit all 5, 1 of them through `data/manual/payer_aliases.csv` | 4 | LBP-19: 0 instead of 11 000 | High |
| A-06 | Payment from an unknown person with no message | wave 212: `T_DPBC2ZTDETKJLT`, 11 000, Tanoh Emmanuel. No other row or file mentions this name or phone | Credit nobody. Listed in `data/output/unmatched_wave.csv` for ops to trace | 3 | None now. The right driver's balance drops by 11 000 once identified | **Low** |
| A-07 | Security deposits | wave 91, 110 (LBP-22, 2 × 50 000) and 165 (LBP-21, 100 000): message contains "caution". whatsapp 15 confirms LBP-21 | Keep apart from daily payments | 5 | LBP-21: 3 000 instead of −97 000. LBP-22: 0 instead of −100 000 | High |
| A-08 | Company cash movements | wave 3 (transfer in, 500 000), 183 (garage, −185 000), 223 (office, −50 000) | Exclude. The V-08 repair is not charged to LBP-08 | 6 | None | High |
| A-09 | LBP-02 pays cash, one amount is corrected | whatsapp 3, 6, 8, 11, 12, 16, 17, 21, 25, 26, all from "Caisse Bureau". Line 12 says 20 000, not 22 000. Only one driver is called Bamba | Cash counts like Wave. Line 12 replaces line 11. Total cash 163 000 | 3 | LBP-02: 13 000 instead of 11 000 | High |
| A-16 | LBP-05 says they sent 11 000 on 17/02 | whatsapp 23. Wave has no payment from this phone or code on 17/02. Their 17 other payments are all 8 000 | Do not credit a payment that Wave does not show. Ask for the receipt | Balance definition | LBP-05: 68 000 instead of 57 000 | **Low** |
| A-21 | LBP-20 pays on 22/02 at 07:41, "samedi" | wave 329. Wave times are UTC, which is Abidjan time | Before the 08:00 cutoff, so it counts | Balance definition | LBP-20: 0 instead of 14 000 | High |
| A-22 | Payments that are not a multiple of the daily rate | LBP-05, LBP-07, LBP-09, LBP-10, LBP-16, LBP-21 (see [data profile](docs/data_profile.md), section 8) | Credit the exact gross amount. Never round to whole days | 4 | None | High |

## Days due and downtime

Detail per entry: [docs/waivers.md](docs/waivers.md).

| ID | Case | Evidence | Decision | Rule | Balance impact | Confidence |
| --- | --- | --- | --- | --- | --- | --- |
| A-10 | LBP-06: scheduled oil change on 03/02, morning only | downtime 2 and whatsapp 5: car back at 11h. Yango: 9 trips that day | Not a full day, so due | 6 | LBP-06: 0 instead of −11 000 | High |
| A-11 | LBP-15: car impounded on 03–04/02 | downtime 3: the vehicle's transport card was missing from its file, fine paid by the company. whatsapp 7: recovered in the evening of 04/02. Yango: no trips | Caused by the company, 2 full days waived | 6 | LBP-15: 0 instead of 22 000 | High |
| A-12 | LBP-08: breakdown from 09/02 with no end date | downtime 4. whatsapp 14 (11/02): repaired, back "demain matin". Yango: no trips 9–11, trips on 12/02 | End date is 11/02. 3 days waived | 6 | LBP-08: 0 instead of 33 000 | High |
| A-13 | LBP-01: maintenance on 14/02 | downtime 5. 14/02 is a Sunday | Nothing was due, nothing to waive | 1 | None | High |
| A-14 | LBP-14: accident, 16–18/02 | downtime 6: driver at fault (ran a red light) | 3 days stay due. The repair is also the driver's cost, but no amount is given, so it is not in the balance | 6 | LBP-14: 33 000 instead of 0 | High |
| A-15 | LBP-18: engine failure reported by the driver only, 17–19/02 | downtime 7. whatsapp 22, 24, 27: ops never saw the car. Yango: 9, 10 and 13 trips | The car worked, so 3 days stay due. Flagged `UNVERIFIED_DOWNTIME` | 6 | LBP-18: 33 000 instead of 0 | High |
| A-17 | LBP-11: sick, "ne travaille pas cette semaine" | whatsapp 19 (16/02). Yango: no trips 15–20/02. Nothing in the downtime log | Personal reason, 6 days stay due. Monday 15 is included: same week, no trips | 6 | LBP-11: 66 000 instead of 0 | High |
| A-23 | Unverified downtime on a day with no trips | Does not occur in this dataset | Waive the day if the reason allows it, but keep the flag | 6 | None | Medium |

## Contracts and identity

| ID | Case | Evidence | Decision | Rule | Balance impact | Confidence |
| --- | --- | --- | --- | --- | --- | --- |
| A-18 | LBP-09 leaves on 10/02 and pays later | whatsapp 13: car returned on 10/02 at 19:02. Yango: 19 trips that day. wave 233 and 313: 10 000 each, after leaving | 10/02 is the last working day and is due. Later payments reduce the debt | 8 | LBP-09: 85 000 instead of 74 000 if 10/02 were not due | High |
| A-19 | LBP-21 and LBP-22 join during the period | `contract_start`, `assigned_from` and the first Yango day agree: 12/02 and 08/02 | Due from the first day, included: 8 and 12 working days | 1 | LBP-21: 3 000. LBP-22: 0 | High |
| A-20 | LBP-19 has no Yango ID | yango 8 to 374: an unregistered ID, "Christian A.", drives V-19 every day | Check activity by vehicle plate. Flag the missing ID | None | None | High |
| A-24 | "Vehicles stopped today" on 22/02 | Yango data ends on 21/02, a Sunday, and no downtime entry is open | Show the vehicles of active drivers with no trip since the last working day (20/02) | None | None | Medium |
