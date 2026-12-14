import time
import unittest
from datetime import datetime, timezone

from answerline.agent import Business, CallEvent, handle_missed_call
from answerline.fake_gateway import FakeGateway


def make_event():
    return CallEvent(
        caller_number="+15551234567",
        caller_name=None,
        received_at=datetime(2026, 12, 8, 9, 0, tzinfo=timezone.utc),
    )


def make_business():
    return Business(name="Ridgeline Plumbing", industry="plumbing", city="Austin", state="TX")


class MissedCallTest(unittest.TestCase):
    def test_missed_call_sends_one_text_to_caller_within_10_seconds(self):
        gateway = FakeGateway()
        start = time.monotonic()
        handle_missed_call(make_event(), make_business(), gateway)
        elapsed = time.monotonic() - start
        self.assertLess(elapsed, 10)
        self.assertEqual(len(gateway.sent), 1)
        to, body = gateway.sent[0]
        self.assertEqual(to, "+15551234567")
        self.assertIn("Ridgeline Plumbing", body)
        self.assertNotIn("em dash", body.lower())

    def test_reply_mentions_the_callers_name_when_known(self):
        gateway = FakeGateway()
        event = CallEvent("+15551234567", "Jane Doe", datetime.now(timezone.utc))
        handle_missed_call(event, make_business(), gateway)
        self.assertIn("Jane", gateway.sent[0][1])

    def test_reply_carries_emergency_guidance_by_default(self):
        gateway = FakeGateway()
        handle_missed_call(make_event(), make_business(), gateway)
        self.assertIn("call 911", gateway.sent[0][1])

    def test_business_can_set_or_remove_its_emergency_line(self):
        gateway = FakeGateway()
        custom = Business(name="Ridgeline Plumbing", industry="plumbing", emergency_line="Call 911 first for any emergency.")
        handle_missed_call(make_event(), custom, gateway)
        self.assertIn("Call 911 first", gateway.sent[0][1])
        gateway = FakeGateway()
        plain = Business(name="Ridgeline Plumbing", industry="plumbing", emergency_line="")
        handle_missed_call(make_event(), plain, gateway)
        self.assertNotIn("911", gateway.sent[0][1])

    def test_conversation_is_logged(self):
        gateway = FakeGateway()
        log = handle_missed_call(make_event(), make_business(), gateway)
        self.assertEqual(log.caller_number, "+15551234567")
        self.assertEqual(log.business_name, "Ridgeline Plumbing")
        self.assertEqual(log.status, "sent")
        self.assertEqual(log.body, gateway.sent[0][1])
        self.assertIsInstance(log.sent_at, datetime)
        self.assertGreaterEqual(log.latency_seconds, 0)

    def test_business_without_name_is_rejected(self):
        with self.assertRaises(ValueError):
            Business(name="", industry="plumbing")


if __name__ == "__main__":
    unittest.main()
