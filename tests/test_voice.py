import json
import threading
import unittest
import urllib.error
import urllib.request

from answerline.agent import Business
from answerline.fake_gateway import FakeGateway
from answerline.web import make_server

OWNER = "+15550001111"
PUBLIC = "https://demo.example"


class VoiceFlowTest(unittest.TestCase):
    def setUp(self):
        self.gateway = FakeGateway()
        business = Business(name="Ridgeline Plumbing", industry="plumbing")
        self.server = make_server(
            ("127.0.0.1", 0), self.gateway, business, forward_to=OWNER, public_base_url=PUBLIC
        )
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()

    def _post(self, payload):
        req = urllib.request.Request(
            f"{self.base}/webhook/missed-call", data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read())

    def _get(self, path):
        with urllib.request.urlopen(f"{self.base}{path}") as resp:
            return resp.status, resp.headers.get("Content-Type"), resp.read().decode()

    def test_dial_action_callback_with_no_answer_sends_sms(self):
        payload = {"CallSid": "CA1", "From": "+15551234567", "CallStatus": "completed",
                   "DialCallStatus": "no-answer", "DialCallSid": "CA2"}
        status, body = self._post(payload)
        self.assertEqual((status, body["status"]), (200, "sent"))
        self.assertEqual(self.gateway.sent[0][0], "+15551234567")

    def test_dial_action_callback_answered_is_ignored(self):
        payload = {"From": "+15551234567", "CallStatus": "completed", "DialCallStatus": "completed"}
        status, body = self._post(payload)
        self.assertEqual((status, body["status"]), (200, "ignored"))
        self.assertEqual(self.gateway.sent, [])

    def test_voice_endpoint_returns_twiml_that_forwards_then_reports(self):
        status, ctype, xml = self._get("/voice")
        self.assertEqual(status, 200)
        self.assertIn("application/xml", ctype)
        self.assertIn(f'<Dial timeout="20" action="{PUBLIC}/webhook/missed-call"', xml)
        self.assertIn(f"<Number>{OWNER}</Number>", xml)
        self.assertTrue(xml.startswith("<?xml") or xml.startswith("<Response>"))


class VoiceNotConfiguredTest(unittest.TestCase):
    def test_voice_endpoint_without_forwarding_number_is_a_400(self):
        server = make_server(("127.0.0.1", 0), FakeGateway(), Business(name="X", industry="y"))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(f"http://127.0.0.1:{server.server_address[1]}/voice")
            self.assertEqual(ctx.exception.code, 400)
            ctx.exception.close()
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
