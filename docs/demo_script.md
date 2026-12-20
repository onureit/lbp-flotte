# Demo script, about 4 minutes

Speak slowly. Text in *italics* is what to do on screen.

## Before you start

- Open the live link once, because the app sleeps after 12 hours without visitors.
- Open a terminal in the project folder and `config.yaml` in an editor.
- Run `python -m fleet.pipeline` once, so the terminal is ready.
- If the demo data was changed, click **Importer → Revenir aux données de démonstration** or reboot the app.

## 0:00 The problem

> "This fleet has 21 cars and 22 drivers. Every day, each driver should pay 11 or 14 thousand francs. The money arrives by Wave or in cash, and the information is in seven files: Wave exports, WhatsApp messages, a breakdown log, Yango data.
>
> So every morning somebody has to answer one question by hand: who owes what? This tool answers it in a few seconds, and shows the proof."

## 0:20 The daily routine

*Open the live link. Page **Aujourd'hui**.*

> "This is what the ops team sees on Monday at 8. No click needed. Nine drivers owe 321 thousand francs. Yesterday was Sunday, so the app also shows Saturday: 297 thousand collected.
>
> Below are the actions of the day, urgent ones first. The team does not analyse files. They work down this list."

*Open **Chauffeurs**. Choose Ouattara Ibrahim in the day-by-day section.*

> "Ouattara owes 68 thousand. Why? Day by day: 11 thousand due, 8 thousand paid, almost every day. If the driver calls, you can explain the balance in one minute."

*Open **À vérifier**.*

> "Here is what the tool refuses to guess. Tanoh Emmanuel sent 11 thousand francs with no message. We do not know for whom. When ops finds out, they choose the driver and write the reason, and the balance updates."

*Open **Relances**.*

> "And the reminders are written, in French, with the right amount and the right tone. Two of them are on hold, because something is disputed. Nothing is sent automatically: the team copies and sends."

## 2:00 One messy case, from start to finish

*Back to **Chauffeurs**. Choose Kra Hervé.*

> "Kra Hervé called on the 17th to say his engine failed. If that is true, three days are free: 33 thousand francs.
>
> The tool compares three sources. The breakdown log: reported by the driver only. WhatsApp: ops never saw the car, and the driver did not answer. Yango: 32 trips during those three days.
>
> So the days stay due. But the tool does not accuse anyone. It raises a flag, gives the evidence, and holds the reminder until somebody has talked to the driver."

## 2:45 Change a rule

*Show `config.yaml`. Change `non_payable_dates: []` to `non_payable_dates: [2027-02-10]`. In the terminal, run `python -m fleet.pipeline`.*

> "Management decides that 10 February was a holiday. One line in the rules file, and I run it again. The total owed goes from 321 to 242 thousand. No code changed."

*Undo the change and run again: back to 321 000.*

## 3:15 The path to live data

> "Today you upload two files. Wave has an API: it notifies us of each payment, and it gives the full list for each day, so we can check nothing is missing. Yango has an API for trips. The calculation stays the same. Only the way data enters changes.
>
> Cash moves from WhatsApp messages to a small form with a receipt."

## 3:45 Next steps

> "In week one, the team uses this next to their current method, and we compare. By week four, the morning report is ready at 7 without anyone preparing it. People keep the decisions: disputes, exceptions, difficult conversations.
>
> And can we trust the numbers? A second program, written separately, recalculated all 22 balances. They all match. Thank you."

## If someone asks

| Question | Short answer |
| --- | --- |
| Does it use AI? | Not for money. AI helped to build it. The calculation is fixed rules, with the same result every time |
| What if it is wrong? | Each balance can be traced to its payments. Unclear cases are listed in ASSUMPTIONS.md |
| Which cases are you unsure about? | Two: the payment from Tanoh, and the 11 000 that Ouattara says they sent. Each could change one balance by 11 000 |
| Why not deduct from Yango? | Riders pay 65 % of fares in cash. The Yango balance covers the daily payment on only 56 % of days, before commission |
| How much time does it save? | We have not measured it. Week one is for measuring the current method |
