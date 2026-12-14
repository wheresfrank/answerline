# Pilot kit

Everything needed to run a free 14-day pilot with one shop. The pilot is not sold; it is offered in exchange for a straight answer and, if it works, permission to publish the numbers.

## 1. One-page pilot agreement

> **Answerline missed-call pilot, free for 14 days**
>
> Business: ______________________  Contact: ______________________
> Date: ____________
>
> What we do: when a call to your business line is not answered, the caller receives one text message. It names your business, invites them to reply with what they need, and tells anyone who smells gas or is in immediate danger to leave the area and call 911 and their gas utility from a safe place instead of waiting. Their reply is forwarded to you.
>
> What we do not do: we do not answer calls, quote prices, book jobs, or send anything other than that one message. We do not market to your callers. We do not sell their numbers.
>
> Your part: about ten minutes to set up call handling with us, and an honest answer at the end.
>
> Cost: nothing for 14 days. No card on file. Cancel by email at any time.
>
> If it works: you let us publish the before and after numbers on our site with your business name, and you tell us plainly whether you would pay for it and what it is worth to you.
>
> Consent and opt-out: callers receive exactly one message, only in response to a call they placed to your business. A caller who replies STOP receives nothing further, automatically.
>
> Sign: ______________________

## 2. Onboarding, about ten minutes

1. Ask the owner for the phone number calls should ring first (usually their cell) and the business name to show in the text.
2. Choose one of two setups:
   - Call forwarding: the shop sets conditional call forwarding (busy, no answer, unreachable) on their existing line to the Answerline number. Their callers still dial the same number.
   - Direct: the shop uses the Answerline number as its published line.
3. Put the owner's number and the public URL in the service settings (`ANSWERLINE_FORWARD_TO`, `ANSWERLINE_PUBLIC_URL`), restart, and confirm `/healthz` returns the business name.
4. Run the acceptance test together: the owner calls the shop line from their own phone, lets it ring, and receives the text within a minute.
5. Record the "before" numbers (see section 3) from the two weeks prior, using the owner's phone log.

## 3. Measurement, two numbers, before and after

| Number | Two weeks before | Two weeks during the pilot |
|---|---|---|
| Calls that rang unanswered | | |
| Of those, callers who received a response | | |
| Callers who replied with what they needed | | |
| Leads that turned into a booked job | | |

Optional: the owner's estimate of revenue on the booked jobs in the last row.

## 4. Weekly note to the owner, every Friday

> This week: N calls were missed and N of them got a text. N callers replied. Suggested next step: review the forwarded replies each morning and call back the ones that name a problem.

A customer who sees the number every week does not churn.

## 5. End-of-pilot conversation, three questions

1. Did this reach callers you would otherwise have lost? Show the numbers.
2. What would you pay per month for it, honestly?
3. May we publish these numbers with your business name?

A yes to all three becomes a paid retainer and a case study. A no to any one is recorded as a result, not a failure.
