# Use of AI in this project

## Where AI was used

Claude Code (Anthropic) was used as a development assistant, directed step by step with written instructions.

| Task | What AI did | How it was controlled |
| --- | --- | --- |
| Data inspection | Profiled each file and listed the unclear cases | Each case cites a file and a line, in [ASSUMPTIONS.md](../ASSUMPTIONS.md) |
| Development | Wrote the engine, the app and the tests | Automated tests at every step, and a second calculation |
| One-time reading of notes | Read the downtime log and the WhatsApp messages about breakdowns and absences, and wrote the result in `data/manual/` | The files are short, readable and can be corrected by ops |
| Research | Read the public documentation of Wave, Yango, Orange, MTN and Streamlit | Each fact has a link. What was not found is marked as not verified |
| Writing | Drafted the documents and the reminder texts | Numbers come from the engine's results |

## Where AI was deliberately not used

The engine and the app call no AI model. They need no key and give the same result every time.

| Task | Method | Why not AI |
| --- | --- | --- |
| Amounts due, balances, days behind | Python rules | Money must be exact and explainable |
| Matching a payment to a driver | Code, then phone, then approved list. Otherwise unmatched | A plausible guess would credit the wrong driver |
| Reading cash messages | Fixed patterns for amount, name and correction | The messages are short and regular. If one is unclear, it goes to a person instead of being guessed |
| Reminder messages | Templates filled with the balances | No invented amount or promise |

## What was verified

- Every balance was recomputed by a separate script that does not use the engine: 22 drivers, no difference. See [verification.md](verification.md).
- Three errors were planted on purpose. The script found all three.
- Every franc of the Wave export is accounted for: credited, deposit, duplicate or unidentified.

## Limits

- The engine and the verification share the same reading of the unclear cases. Two of them are marked as low confidence and need a person: A-06 and A-16.
- The French texts should be read by someone from the team before real use.
