# Waived days: decision per downtime entry

Rule 6: a day is waived only if the car could not work for the **full** day for a reason outside the driver's control.
Result: **5 driver-days waived**, 14 looked at and not waived. Day-by-day detail: `fleet_engine/data/output/waivers.csv`.

| Entry | Vehicle | Driver | Days | What happened | Evidence | Decision | Days waived |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DT-01 | V-06 | LBP-06 Diabaté Awa | 03/02 | Scheduled oil change | Car back at 11h (log, WhatsApp). 9 Yango trips that day | **Due.** Partial day | 0 |
| DT-02 | V-15 (written as plate 4626 CB 01) | LBP-15 Fofana Bakary | 03–04/02 | Impounded by the police | The vehicle's transport card was missing from its file; the company paid the fine. No Yango trips | **Waived.** Company fault, full days | 2 |
| DT-03 | V-08 | LBP-08 Coulibaly Lassina | 09–11/02 | Clutch failure | No end date in the log. WhatsApp 11/02 15:22: repaired, back "demain matin". No Yango trips 9–11, trips again on 12/02 | **Waived.** Breakdown, full days | 3 |
| DT-04 | V-01 | LBP-01 Kouassi Jean-Marc | 14/02 | Scheduled oil change and tyres | 14/02 is a Sunday | **Nothing to waive.** Nothing is due on Sundays | 0 |
| DT-05 | V-14 (written as plate 2940 FK 01) | LBP-14 Kamagaté Souleymane | 16–18/02 | Accident | Report says the driver is at fault (ran a red light) | **Due.** Driver at fault | 0 |
| DT-06 | V-18 | LBP-18 Kra Hervé | 17–19/02 | Engine failure, according to the driver | Never seen by ops; driver did not answer. Yango trips: 9, 10 and 13 | **Due**, flagged `UNVERIFIED_DOWNTIME`. The car was working | 0 |
| WA-01 (WhatsApp only) | V-11 | LBP-11 Koné Adama | 15–20/02 | Sick, not working "cette semaine" | Message of 16/02. No Yango trips 15–20 | **Due.** Personal reason | 0 |

The readings behind this table (reason, full day, verified, end date) are in `fleet_engine/data/manual/downtime_decisions.csv` and `driver_absences.csv`. Ops can correct them there without touching the code.
