import base64
import io
import os
import unittest
from unittest.mock import patch

from answerline.twilio_gateway import TwilioGateway

CLEAN = {k: v for k, v in os.environ.items() if not k.startswith("TWILIO_")}
FULL = {
    "TWILIO_ACCOUNT_SID": "ACtest",
    "TWILIO_API_KEY_SID": "SKtest",
    "TWILIO_API_KEY_SECRET": "secret123",
    "TWILIO_MESSAGING_SERVICE_SID": "MGtest",
}


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return None


class TwilioGatewayTest(unittest.TestCase):
    def test_missing_messaging_service_is_refused(self):
        env = dict(FULL)
        del env["TWILIO_MESSAGING_SERVICE_SID"]
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaises(RuntimeError) as ctx:
                TwilioGateway()
        self.assertIn("TWILIO_MESSAGING_SERVICE_SID", str(ctx.exception))

    def test_missing_api_key_is_refused(self):
        with patch.dict(os.environ, CLEAN, clear=True):
            with self.assertRaises(RuntimeError) as ctx:
                TwilioGateway()
        self.assertIn("TWILIO_API_KEY_SID", str(ctx.exception))

    def test_sends_through_messaging_service_with_api_key_auth(self):
        captured = {}

        def fake_urlopen(req, timeout=None):
            captured["url"] = req.full_url
            captured["auth"] = req.get_header("Authorization")
            captured["body"] = req.data.decode()
            return FakeResponse(b'{"Sid": "SM123"}')

        with patch.dict(os.environ, FULL, clear=True):
            gw = TwilioGateway(opener=fake_urlopen)
            sid = gw.send_sms("+15551234567", "hello")
        self.assertEqual(sid, "SM123")
        self.assertEqual(captured["url"], "https://api.twilio.com/2010-04-01/Accounts/ACtest/Messages.json")
        expected = "Basic " + base64.b64encode(b"SKtest:secret123").decode()
        self.assertEqual(captured["auth"], expected)
        self.assertIn("MessagingServiceSid=MGtest", captured["body"])
        self.assertIn("To=%2B15551234567", captured["body"])
        self.assertNotIn("From=", captured["body"])


if __name__ == "__main__":
    unittest.main()
