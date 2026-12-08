"""In-memory gateway for tests and dry runs."""

from answerline.gateway import TelephonyGateway


class FakeGateway(TelephonyGateway):
    def __init__(self):
        self.sent = []

    def send_sms(self, to: str, body: str) -> str:
        self.sent.append((to, body))
        return f"fake-{len(self.sent)}"
