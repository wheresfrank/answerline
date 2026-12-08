"""Twilio SMS gateway, compliance-first.

Auth: an API Key pair (TWILIO_API_KEY_SID / TWILIO_API_KEY_SECRET) with TWILIO_ACCOUNT_SID.
Sending: ONLY through a Messaging Service (TWILIO_MESSAGING_SERVICE_SID). There is deliberately
no raw From-number path. A Messaging Service is what carries the A2P 10DLC brand and campaign
registration that US carriers require for automated texting; sending outside one risks message
filtering, account flags, and carrier fines that get passed through to the account.
"""

import base64
import json
import os
import urllib.parse
import urllib.request

from answerline.gateway import TelephonyGateway

API_URL = "https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json"
VARS = (
    "TWILIO_ACCOUNT_SID",
    "TWILIO_API_KEY_SID",
    "TWILIO_API_KEY_SECRET",
    "TWILIO_MESSAGING_SERVICE_SID",
)


class TwilioGateway(TelephonyGateway):
    def __init__(self, opener=urllib.request.urlopen):
        missing = [v for v in VARS if not os.environ.get(v)]
        if missing:
            raise RuntimeError("Twilio is not configured: set " + ", ".join(missing))
        self.account_sid = os.environ["TWILIO_ACCOUNT_SID"]
        key_sid = os.environ["TWILIO_API_KEY_SID"]
        key_secret = os.environ["TWILIO_API_KEY_SECRET"]
        self.messaging_service_sid = os.environ["TWILIO_MESSAGING_SERVICE_SID"]
        self._auth = "Basic " + base64.b64encode(f"{key_sid}:{key_secret}".encode()).decode()
        self._opener = opener

    def send_sms(self, to: str, body: str) -> str:
        data = urllib.parse.urlencode(
            {"MessagingServiceSid": self.messaging_service_sid, "To": to, "Body": body}
        ).encode()
        req = urllib.request.Request(
            API_URL.format(sid=self.account_sid),
            data=data,
            headers={"Authorization": self._auth, "Content-Type": "application/x-www-form-urlencoded"},
        )
        with self._opener(req, timeout=10) as resp:
            return json.loads(resp.read())["Sid"]
