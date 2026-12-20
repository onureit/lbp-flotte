# Data profile

Source: `fleet_dataset/`. Period 1–21 Feb 2027, report time Mon 22 Feb 2027 08:00. Amounts in XOF.
Decisions on unclear cases are in [ASSUMPTIONS.md](../fleet_engine/ASSUMPTIONS.md) (IDs `A-xx`).

## 1. Fleet rules, restated

| Rule | Meaning |
| --- | --- |
| 1 | A fixed amount is due each day Mon–Sat. Nothing is due on Sunday. |
| 2 | The amount depends on the car: Economy 11 000, Comfort 14 000. |
| 3 | Drivers pay to the company Wave account, ideally with their code in the message, or in cash at the Yopougon office. |
| 4 | Credit the gross `amount`, not `net_amount`. The company absorbs the Wave fee. |
| 5 | The 100 000 deposit (caution) is tracked apart and never reduces the daily-payment balance. |
| 6 | A day is waived only if the car was off the road for the **full** day for a reason outside the driver's control. Driver-fault accidents and personal absence stay due. |
| 7 | Payments settle the oldest debt first. This affects the age of the debt, not the total balance. |
| 8 | Nothing is due after a driver's last working day. Later payments still reduce the debt. |
| 9 | The opening balance is the position at 31 Jan. Positive = owes, negative = credit. |

Balance = opening + due (1–21 Feb) − payments received up to 22 Feb 08:00. Days behind = balance ÷ daily rate.

## 2. Files at a glance

| File | Rows | Columns | Duplicate rows | Nulls |
| --- | --- | --- | --- | --- |
| `drivers.csv` | 22 | 11 | 0 | `phone_2` 21, `yango_driver_id` 1, `current_vehicle` 1, `contract_end` 21, `notes` 17 |
| `vehicles.csv` | 21 | 7 | 0 | none |
| `vehicle_assignments.csv` | 22 | 4 | 0 | `assigned_to` 21 |
| `wave_business_transactions.csv` | 328 | 12 | **1** | `counterparty_mobile` 1, `payment_reason` 14 |
| `downtime_log.csv` | 6 | 7 | 0 | `date_fin` 1, `commentaire` 1 |
| `yango_daily_earnings.csv` | 376 | 8 | 0 | none |
| `whatsapp_ops_group_export.txt` | 27 messages | n/a | 0 | n/a |

All files are UTF-8. CSVs are comma-separated.

## 3. Columns

Type is what pandas infers by default. `text` = `object`.

### drivers.csv

| Column | Type | Format / values |
| --- | --- | --- |
| `driver_code` | text | `LBP-01` to `LBP-22`, unique |
| `full_name` | text | Accented, surname first (`Traoré Moussa`) |
| `phone` | text | 5 formats, see section 4. Must be read as text |
| `phone_2` | text | LBP-10 only |
| `yango_driver_id` | text | 32 hex characters. Missing for LBP-19 |
| `current_vehicle` | text | `V-xx`. Missing for LBP-09 (left) |
| `contract_start` | text | `YYYY-MM-DD`: 2027-01-18 (20), 2027-02-08 (1), 2027-02-12 (1) |
| `contract_end` | text | `YYYY-MM-DD`: 2027-02-10 for LBP-09 only |
| `status` | text | `active` (21), `left` (1) |
| `opening_balance_xof_2027_01_31` | int | −12 000 to 44 000. Non-zero for 7 drivers, see below |
| `notes` | text | Free text, French, 5 filled |

| Driver | LBP-02 | LBP-05 | LBP-07 | LBP-09 | LBP-16 | LBP-17 | LBP-20 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Opening balance | 11 000 | 6 000 | −12 000 | 44 000 | 33 000 | −11 000 | 14 000 |

### vehicles.csv

| Column | Type | Format / values |
| --- | --- | --- |
| `vehicle_code` | text | `V-01` to `V-21`, unique |
| `plate` | text | `9999 XX 01`, unique |
| `make_model` | text | Toyota Yaris (10), Suzuki Dzire (8), Toyota Corolla (3) |
| `year` | int | 2023 (8), 2024 (13) |
| `category` | text | Economy (18), Comfort (3: V-07, V-12, V-20) |
| `daily_rate_xof` | int | 11 000 / 14 000, always consistent with category and rule 2 |
| `insurance_valid_until` | text | `YYYY-MM-DD`: 2027-12-31 (20), 2028-02-07 (V-21) |

### vehicle_assignments.csv

| Column | Type | Format / values |
| --- | --- | --- |
| `vehicle_code` | text | `V-xx`. V-09 appears twice (LBP-09, then LBP-21) |
| `driver_code` | text | Each driver has exactly one assignment |
| `assigned_from` | text | `YYYY-MM-DD`, always equal to `contract_start` |
| `assigned_to` | text | `YYYY-MM-DD`. Filled only for LBP-09 (2027-02-10) |

### wave_business_transactions.csv

| Column | Type | Format / values |
| --- | --- | --- |
| `transaction_id` | text | `T_` + 14 characters. 327 unique in 328 rows |
| `timestamp` | text | `YYYY-MM-DDTHH:MM:SSZ` (UTC = Abidjan time). First 2027-02-01 07:26:39, last 2027-02-22 07:41:12. Sorted |
| `type` | text | `merchant_payment` (324), `payout` (2), `transfer_in` (1), `refund` (1) |
| `amount` | int | −185 000 to 500 000. Payouts and refunds are negative |
| `fee` | int | 1 % on merchant payments and payouts, 0 on transfer and refund |
| `net_amount` | int | Always `amount − fee` |
| `currency` | text | `XOF` only |
| `counterparty_name` | text | Upper case, no accents, sometimes shortened (`KONAN YAO F`) |
| `counterparty_mobile` | float by default | `+225` + 10 digits. **Must be read as text** |
| `payment_reason` | text | Free text, see section 6 |
| `status` | text | `succeeded` only |
| `balance_after` | int | Chain is consistent on every row except the duplicate (A-01) |

### downtime_log.csv

| Column | Type | Format / values |
| --- | --- | --- |
| `id` | text | `DT-01` to `DT-06` |
| `vehicle` | text | Vehicle code (4) or **plate** (2) |
| `date_debut`, `date_fin` | text | **Mixed**: `DD/MM/YYYY` (5 rows), `YYYY-MM-DD` (DT-03) |
| `motif` | text | 6 distinct free-text values, see section 9 |
| `signale_par` | text | Ops Yopougon (4), Superviseur (1), Chauffeur (par téléphone) (1) |
| `commentaire` | text | Free text, French. Holds the fault and partial-day information |

### yango_daily_earnings.csv

| Column | Type | Format / values |
| --- | --- | --- |
| `date` | text | `YYYY-MM-DD`, 21 dates |
| `yango_driver_id` | text | 22 IDs, 21 of them in `drivers.csv` |
| `driver_name` | text | First name + initial (`Adama K.`) |
| `vehicle_plate` | text | 21 plates, all known |
| `trips` | int | 9–23. A day without work has **no row**, not a zero |
| `online_hours` | float | 6.1–15.4 |
| `gross_fares_xof` | int | 19 800–53 300 |
| `cash_fares_xof` | int | 11 100–36 300. Fares paid by riders, **not** driver payments |

## 4. Phone formats

| Source | Pattern | Example | Rows |
| --- | --- | --- | --- |
| drivers `phone` | `99 99 99 99 99` | `01 69 82 39 47` | 5 |
| drivers `phone` | `+225 9999999999` | `+225 0737438821` | 5 |
| drivers `phone` | `9999999999` | `0103506159` | 4 |
| drivers `phone` | `225 99 99 99 99 99` | `225 01 91 83 65 64` | 4 |
| drivers `phone` | `+225-99-99-99-99-99` | `+225-07-59-48-21-63` | 4 |
| drivers `phone_2` | `99 99 99 99 99` | `05 13 41 93 98` (LBP-10) | 1 |
| Wave `counterparty_mobile` | `+2259999999999` | `+2250143616643` | 327 |

Keeping the last 10 digits makes both sides match. No two drivers share a number.

## 5. Date formats

| File | Format |
| --- | --- |
| drivers, vehicles, assignments, yango | `YYYY-MM-DD` |
| wave | `YYYY-MM-DDTHH:MM:SSZ` |
| whatsapp | `DD/MM/YYYY, HH:MM - Sender: text` |
| downtime | `DD/MM/YYYY` in 5 rows, `YYYY-MM-DD` in DT-03 |

Vehicles written as a plate instead of a code:

| Where | Plate | Vehicle | Driver |
| --- | --- | --- | --- |
| DT-02 | 4626 CB 01 | V-15 | LBP-15 |
| DT-05 | 2940 FK 01 | V-14 | LBP-14 |
| yango, every row | all 21 plates | V-01 to V-21 | all |

## 6. Wave `payment_reason` (324 merchant payments)

| Kind | Rows | Values |
| --- | --- | --- |
| Exact code | 254 | `LBP-12` |
| Code inside text | 18 | `versement LBP-07` (4), `LBP-19 Aka` (4), `LBP-06 semaine` (3), `LBP-16 + dette` (3), `pour Konan LBP-04` (2), `LBP-03 vendredi + samedi` (1), `LBP-20 samedi` (1) |
| Malformed code | 6 | `LBP07` (5), `LBP4` (1) |
| Text, no code | 29 | `Ali` (9), `Aya` (6), `Traore` (6), `Aka` (3), `Christian`, `Konan`, `versement Konan`, `bamba`, `remboursement dette Koffi` (1 each) |
| Deposit | 3 | `caution 1/2 Zadi`, `caution 2/2`, `caution Ehui` |
| Empty | 14 | Koffi Adjoua Marie (6), Traoré Moussa (5), Bamba Seydou (1), Koffi Arsène (1), Tanoh Emmanuel (1) |

Code that contradicts the payer's phone (1 row):

| Transaction | Time | Amount | Payer (phone owner) | Code written | Case |
| --- | --- | --- | --- | --- | --- |
| `T_CRE6V6FWZLUZ6W` | 18/02 19:26 | 11 000 | Doumbia Mamadou (LBP-13) | LBP-03 | A-03 |

## 7. Wave rows that are not ordinary daily payments

| Transaction | Time | Type | Amount | Counterparty | Reason | Case |
| --- | --- | --- | --- | --- | --- | --- |
| `T_CPF5O98D5PVCH3` | 01/02 09:12 | transfer_in | 500 000 | LBP SARL | Approvisionnement compte | A-08 |
| `T_GAUEXFMOYWTX80` | 06/02 10:02 | refund | −14 000 | Sanogo Drissa | Remboursement double paiement 05/02 | A-02 |
| `T_3UQLF07Q0KGVBO` | 12/02 10:31 | payout | −185 000 | Garage Koné et Fils | Reparation V-08 embrayage | A-08 |
| `T_OFE38RNH3T9NUI` | 15/02 09:03 | payout | −50 000 | Bureau Yopougon Caisse | frais bureau | A-08 |
| `T_S1SIZZFF80T34O` | 06/02 11:20 | merchant_payment | 50 000 | Zadi Rodrigue (LBP-22) | caution 1/2 Zadi | A-07 |
| `T_4A1WD3J54OLAFW` | 08/02 08:02 | merchant_payment | 50 000 | Zadi Rodrigue (LBP-22) | caution 2/2 | A-07 |
| `T_TLBJDQ1LU1VESJ` | 11/02 14:05 | merchant_payment | 100 000 | Ehui Patrick (LBP-21) | caution Ehui | A-07 |

Duplicates, both for Sanogo Drissa (LBP-12):

| Rows | Time | What it is | Case |
| --- | --- | --- | --- |
| `T_BHGSGQ9S3I1Q9A` twice | 17/02 21:12:07 | Same ID, every column identical, `balance_after` unchanged: export duplicate | A-01 |
| `T_NXUIANTOPORON2`, `T_49IIOJ767BH9VI` | 05/02 20:37:00 and 20:38:14 | Two different IDs, both moved money: real double payment, refunded on 06/02 | A-02 |

## 8. Payers and amounts

Merchant payers whose phone is not in `drivers.csv`:

| Payer | Phone | Rows | Total | Reasons written | Case |
| --- | --- | --- | --- | --- | --- |
| Koffi Adjoua Marie | +2250714248945 | 11 | 121 000 | `pour Konan LBP-04` (2), `Konan`, `versement Konan`, `LBP4`, empty (6) | A-04 |
| Diomandé Yacouba | +2250566262717 | 5 | 55 000 | `LBP-19 Aka` (4), `Christian` (1) | A-05 |
| Tanoh Emmanuel | +2250509689366 | 1 | 11 000 | empty | A-06 |

Payments that are not a multiple of the daily rate (deposits excluded):

| Driver | Rate | Payments | Reading |
| --- | --- | --- | --- |
| LBP-05 | 11 000 | 17 × 8 000 | Underpays 3 000 each time, and nothing on 17/02 |
| LBP-07 | 14 000 | 18 × 15 000 | Overpays on purpose (register note) |
| LBP-09 | 11 000 | 5 000 (05/02), 10 000 (15/02), 10 000 (20/02) | Partial payment, then debt repayment after leaving |
| LBP-10 | 11 000 | 1 × 9 000 (11/02) | 2 000 short |
| LBP-16 | 11 000 | 3 × 16 000 (Saturdays) | 11 000 + 5 000 towards old debt |
| LBP-21 | 11 000 | 1 × 8 000 (17/02) | 3 000 short |

One payment covering several days: LBP-06 3 × 66 000 (Saturdays, whole week), LBP-03 22 000 (06/02), LBP-02 22 000 (09/02).

## 9. Downtime log

| ID | Vehicle / driver | Dates | Reason | Flags | Working days waived | Case |
| --- | --- | --- | --- | --- | --- | --- |
| DT-01 | V-06 / LBP-06 | 03/02 | Scheduled oil change | **Partial day**, car back at 11h. Yango: 9 trips | 0 | A-10 |
| DT-02 | V-15 / LBP-15 | 03–04/02 | Impounded | Company document missing. Yango: no rows | 2 | A-11 |
| DT-03 | V-08 / LBP-08 | 09/02 – **no end date** | Clutch failure | WhatsApp: repaired 11/02, back 12/02. Yango: no rows 9–11 | 3 | A-12 |
| DT-04 | V-01 / LBP-01 | 14/02 | Scheduled maintenance | Sunday | 0 | A-13 |
| DT-05 | V-14 / LBP-14 | 16–18/02 | Accident | **Driver at fault**. Yango: no rows | 0 | A-14 |
| DT-06 | V-18 / LBP-18 | 17–19/02 | Engine failure | **Unverified**, driver's word only. Yango: 9, 10, 13 trips | 0 | A-15 |

## 10. WhatsApp messages (27)

| Kind | Date and time | Content | Case |
| --- | --- | --- | --- |
| Cash | 02/02 17:40 | Bamba 22 000 (Mon + Tue) | A-09 |
| Cash | 04/02 18:20 | Bamba `22k` | A-09 |
| Cash | 06/02 16:30 | Bamba `vingt-deux mille (22 000)` | A-09 |
| Cash, replaced | 10/02 17:12 | Bamba 22 000 | A-09 |
| **Correction** | 10/02 17:35 | Bamba was 20 000, not 22 000 | A-09 |
| Cash | 12/02 18:03 | Bamba 22 000 | A-09 |
| Cash | 13/02 17:45 | Bamba 11 000 | A-09 |
| Cash | 16/02 18:40 | Bamba 22 000 | A-09 |
| Cash | 19/02 17:50 | Bamba 11 000 | A-09 |
| Cash | 20/02 17:20 | Bamba 11 000 | A-09 |
| **Claim to verify** | 18/02 09:30 | Ouattara says he sent 11 000 by Wave on 17/02 | A-16 |
| Incident | 03/02 09:05, 04/02 20:05 | V-15 impounded, then recovered | A-11 |
| Incident | 03/02 11:10 | V-06 oil change finished | A-10 |
| Incident | 09/02 07:50, 11/02 15:22 | V-08 broken down, then repaired (back 12/02) | A-12 |
| Incident | 16/02 12:10 | V-14 accident | A-14 |
| Incident, unverified | 17/02 08:45, 18/02 14:02, 20/02 18:05 | V-18: failure by phone, car not seen, then "runs again by itself ??" | A-15 |
| Absence | 16/02 10:30 | Koné Adama sick, off "this week" | A-17 |
| Contract | 10/02 19:02 | Koffi Arsène returned V-09, contract ended, still in debt | A-18 |
| Contract | 11/02 16:00 | Ehui Patrick (LBP-21) on V-09 from 12/02, deposit paid by Wave | A-07, A-19 |
| Rule reminder | 01/02 08:15, 01/02 08:16 | How to pay; no payment on Sundays | none |
| Noise | 06/02 16:31, 15/02 09:10 | 👍, "Bonne semaine à tous" | none |

All cash messages concern Bamba (LBP-02). Total after the correction: **163 000**.

## 11. Calendar, joiners, leavers, Yango

| Item | Finding |
| --- | --- |
| Sundays | 7, 14 and 21 Feb. 18 working days (Mon–Sat) remain |
| Sunday activity | 19 Yango rows fall on a Sunday; no Wave payment does. Nothing is due |
| Joined mid-period | LBP-22 on 08/02 (12 working days), LBP-21 on 12/02 (8 working days) |
| Left mid-period | LBP-09 on 10/02 (9 working days) |
| V-09 on 11/02 | No driver assigned, nothing due |
| No Yango ID | LBP-19 Aka Christian. Yango has an unregistered ID `d680975d9bcf2213388e97eb42e88d51`, "Christian A.", on plate 4443 PA 01 (V-19) (A-20) |

Working days inside a contract with no Yango row:

| Driver | Days | Explanation |
| --- | --- | --- |
| LBP-08 | 9, 10, 11 Feb | Clutch failure (DT-03) |
| LBP-11 | 15, 16, 17, 18, 19, 20 Feb | Sick, personal reason. Not in the downtime log |
| LBP-14 | 16, 17, 18 Feb | Accident, driver at fault (DT-05) |
| LBP-15 | 3, 4 Feb | Impounded (DT-02) |
