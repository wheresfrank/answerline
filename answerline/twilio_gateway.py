"""Twilio SMS gateway. Uses the REST API directly so no SDK dependency is needed.

Requires TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_FROM_NUMBER.
"""

import base64
import json
import os
import urllib.parse
import urllib.request

from answerline.gateway import TelephonyGateway

API_URL = "https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json"


class TwilioGateway(TelephonyGateway):
    def __init__(self, sid: str | None = None, token: str | None = None, from_number: str | None = None):
        self.sid = sid or os.environ.get("TWILIO_ACCOUNT_SID")
        self.token = token or os.environ.get("TWILIO_AUTH_TOKEN")
        self.from_number = from_number or os.environ.get("TWILIO_FROM_NUMBER")
        if not (self.sid and self.token and self.from_number):
            raise RuntimeError(
                "Twilio is not configured: set TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_FROM_NUMBER"
            )

    def send_sms(self, to: str, body: str) -> str:
        data = urllib.parse.urlencode({"From": self.from_number, "To": to, "Body": body}).encode()
        auth = base64.b64encode(f"{self.sid}:{self.token}".encode()).decode()
        req = urllib.request.Request(
            API_URL.format(sid=self.sid),
            data=data,
            headers={"Authorization": f"Basic {auth}", "Content-Type": "application/x-www-form-urlencoded"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read())["Sid"]
