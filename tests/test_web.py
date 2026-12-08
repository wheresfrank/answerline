import json
import threading
import unittest
import urllib.error
import urllib.request

from answerline.agent import Business
from answerline.fake_gateway import FakeGateway
from answerline.web import make_server


class WebhookTest(unittest.TestCase):
    def setUp(self):
        self.gateway = FakeGateway()
        business = Business(name="Ridgeline Plumbing", industry="plumbing")
        self.server = make_server(("127.0.0.1", 0), self.gateway, business)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}/webhook/missed-call"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()

    def _post(self, payload):
        req = urllib.request.Request(
            self.url,
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read())

    def test_twilio_missed_call_payload_sends_sms(self):
        payload = {
            "CallSid": "CA123",
            "From": "+15551234567",
            "To": "+15550001111",
            "CallStatus": "no-answer",
            "CallerName": "Jane",
        }
        status, body = self._post(payload)
        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "sent")
        self.assertEqual(len(self.gateway.sent), 1)
        self.assertEqual(self.gateway.sent[0][0], "+15551234567")

    def test_completed_call_does_not_send_sms(self):
        payload = {"From": "+15551234567", "CallStatus": "completed"}
        status, body = self._post(payload)
        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "ignored")
        self.assertEqual(self.gateway.sent, [])

    def test_payload_without_from_number_is_a_400(self):
        payload = {"CallStatus": "no-answer"}
        req = urllib.request.Request(
            self.url,
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
        )
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req)
        self.assertEqual(ctx.exception.code, 400)
        ctx.exception.close()


if __name__ == "__main__":
    unittest.main()
