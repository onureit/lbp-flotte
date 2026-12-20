# Guide for the operations team

English version of [guide_ops_fr.md](guide_ops_fr.md).

Every morning, the app shows who has paid, who owes money and what to do. There is nothing to install: open the link on a computer or a phone. Choose **English** or **Français** at the top of the screen.

## The morning routine

### 1. Open the link

The results appear straight away. The pages are listed at the top of the screen.

### 2. Import

1. Export the transactions from Wave Business (CSV file).
2. Export the WhatsApp group chat, without media (TXT file).
3. Add both files, then click **Recompute**.

If a file is wrong, the app rejects it and nothing changes. The button **Go back to the demo data** undoes the import.

### 3. Today

Read in this order:

- the total unpaid and the number of drivers who owe;
- the money received yesterday and on the last working day;
- the **actions of the day**: "Urgent" first, then "To follow up".

### 4. To check

**Unidentified payment.** Find out who paid, choose the driver, write how you know, then click **Assign this payment**. The balance is recomputed. If you do not know, do not assign it: an unidentified payment is better than a payment given to the wrong driver.

**Alerts.** Open the alert, read the evidence, do what is needed, write what you did, then click **Mark as done**.

### 5. Reminders

The messages are ready. Copy the French text and paste it into WhatsApp. In English, the app also shows a translation under each message, so that you know what it says. **Nothing is sent automatically.**

If you see "Check before sending", settle the disputed point first.

### 6. Download Excel

The button is at the bottom of every page. The file contains the balances, the summary, the alerts and the reminders.

## Understanding a balance

| Balance | Meaning |
| --- | --- |
| Positive | The driver owes this money |
| Zero | The driver is up to date |
| Negative | The driver has paid in advance |

Balance = balance on 31 January + payments due − payments received. The **Drivers** page shows the calculation day by day.

## Writing cash payments correctly

In the WhatsApp group, Caisse Bureau writes **one message per payment**, with the name and the amount in figures:

> Bamba 11 000

To correct it, on the same day:

> Correction : Bamba 20 000, pas 22 000

A message without a name or an amount is not counted. It appears in the alerts.

## Good to know

- In the online version, imports, assigned payments and closed alerts **are erased when the app restarts**. Download the Excel file to keep a record.
- Imports are visible to everyone who has the link.
- The app is set for 1–21 February 2027. For another period, change the dates in `config.yaml`.
- An idle vehicle cancels a payment only if the reason is recorded and verified. Ask the supervisor.
