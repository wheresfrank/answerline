"""Gateway interface for sending texts. Swap implementations without touching the agent."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SMS:
    to: str
    body: str


class TelephonyGateway:
    """Interface: send_sms(to, body) -> message_id. Raises on failure."""

    def send_sms(self, to: str, body: str) -> str:
        raise NotImplementedError
