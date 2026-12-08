import os
import unittest
from unittest.mock import patch

from answerline.twilio_gateway import TwilioGateway


class TwilioGatewayTest(unittest.TestCase):
    def test_missing_credentials_raise_a_clear_error(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith("TWILIO_")}
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaises(RuntimeError) as ctx:
                TwilioGateway()
        self.assertIn("TWILIO_ACCOUNT_SID", str(ctx.exception))

    def test_constructs_with_explicit_credentials(self):
        gw = TwilioGateway(sid="ACx", token="tok", from_number="+15550001111")
        self.assertEqual(gw.sid, "ACx")


if __name__ == "__main__":
    unittest.main()
