# Twilio go-live runbook

Budget on the account: $20.00. Nothing is sent, bought, or registered until the step below is done.

## Why nothing has been sent yet

A text sent automatically after a missed call is application-to-person (A2P) messaging. US carriers require it
to go out under a registered A2P 10DLC brand and campaign. Unregistered traffic gets filtered, the sending
number gets flagged, and carrier fines are passed through to this account. So the gateway in
`answerline/twilio_gateway.py` only sends through a Messaging Service (`TWILIO_MESSAGING_SERVICE_SID`).
There is no raw From-number path in the code.

## Step 1 (Frank, about 5 minutes, needs your identity and your phone)

This cannot be done by anyone else: it is a legal registration and the one-time code goes to your mobile.

1. Twilio Console, Messaging, A2P 10DLC, Brands, Register a brand.
2. Choose Sole proprietor. Enter your legal first and last name as on your ID.
3. Enter your US mobile number, click send code, enter the code you receive.
4. Submit. Approval for a sole proprietor brand is usually immediate to a few hours.

Then create the campaign:

1. A2P 10DLC, Campaigns, Create campaign. Select the brand you just made.
2. Use case: Low volume mixed (choose Customer care if low volume mixed is not offered).
3. Description: "When a customer calls a business and the call is not answered, the customer receives one
   text message that names the business and invites them to reply with what they need. The message is sent
   only in direct response to that customer's own inbound call. No marketing content."
4. Sample message: "Hi, this is Ridgeline Plumbing. Sorry we missed your call. Reply here with what you need
   and we'll get back to you as soon as possible. If you smell gas or are in immediate danger, leave
   the area and call 911 and your gas utility from a safe place. Do not wait for us." (This is the exact
   default text the handler sends. Register what will actually be sent.)
5. Opt-in explanation: "The customer initiates contact by calling the business. The message is a direct
   response to that call. STOP is honored automatically."
6. Submit. Campaign review takes up to 5 business days.

## Cost (Twilio's published A2P 10DLC fees)

| Item | Cost |
|---|---|
| Sole proprietor brand | $4.50 one-time |
| Campaign review | $15.00 one-time |
| Sole prop / low volume mixed campaign | $1.50 to $2.00 per month |
| Local number | $1.15 per month |
| Outbound SMS | $0.0083 per segment plus carrier fee of about $0.003 to $0.005 |

One-time total $19.50, then about $3.15 a month. That fits the $20 balance. At pilot volume of a few hundred
texts a month, per-message cost is a few dollars.

## Step 2 (Spoke, after the campaign is approved)

1. Create the Messaging Service and link the approved campaign to it.
2. Buy one local number in the pilot city's area code and attach it to the Messaging Service.
3. Point the number's voice URL at a public HTTPS endpoint running `answerline.serve`.
4. Put the Messaging Service SID in the profile `.env` as `TWILIO_MESSAGING_SERVICE_SID`.
5. Run one end-to-end check: call the number, do not answer, confirm the text arrives.
6. Only then offer the free 14-day pilots.

## Standing rules

- Never send outside the registered Messaging Service.
- Never add marketing content to the reply. It is customer care, and the campaign says so.
- Never message a caller more than once per missed call. The handler already enforces this.
- One business's callers are texted under that business's own brand once pilots become paying customers.
- Rotate the API key that was pasted into chat once setup is complete.
