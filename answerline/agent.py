"""Core handler: a missed call becomes one text message and one log entry."""

import time
from dataclasses import dataclass
from datetime import datetime, timezone

from answerline.gateway import TelephonyGateway

TEMPLATE_KNOWN = (
    "Hi {first}, this is {business}. Sorry we missed your call. "
    "Reply here with what you need and we'll get back to you as soon as possible."
)
TEMPLATE_UNKNOWN = (
    "Hi, this is {business}. Sorry we missed your call. "
    "Reply here with what you need and we'll get back to you as soon as possible."
)

# A caller in immediate danger must not wait on a text exchange. Federal guidance (PHMSA) is to
# leave the area, avoid using a phone near a suspected leak, and call 911 and the gas utility
# from a safe location. Every reply carries this unless a business explicitly sets its own wording.
DEFAULT_EMERGENCY_LINE = (
    "If you smell gas or are in immediate danger, leave the area and call 911 and your gas "
    "utility from a safe place. Do not wait for us."
)


@dataclass(frozen=True)
class Business:
    name: str
    industry: str
    city: str | None = None
    state: str | None = None
    emergency_line: str = DEFAULT_EMERGENCY_LINE

    def __post_init__(self):
        if not self.name.strip():
            raise ValueError("business name is required")


@dataclass(frozen=True)
class CallEvent:
    caller_number: str
    caller_name: str | None
    received_at: datetime


@dataclass(frozen=True)
class ConversationLog:
    caller_number: str
    business_name: str
    body: str
    sent_at: datetime
    status: str
    latency_seconds: float


def build_reply(event: CallEvent, business: Business) -> str:
    if event.caller_name and event.caller_name.strip():
        first = event.caller_name.strip().split()[0]
        text = TEMPLATE_KNOWN.format(first=first, business=business.name)
    else:
        text = TEMPLATE_UNKNOWN.format(business=business.name)
    emergency = business.emergency_line.strip()
    return f"{text} {emergency}" if emergency else text


def handle_missed_call(
    event: CallEvent, business: Business, gateway: TelephonyGateway
) -> ConversationLog:
    if not event.caller_number or not event.caller_number.strip():
        raise ValueError("caller number is required")
    body = build_reply(event, business)
    started = time.monotonic()
    gateway.send_sms(event.caller_number, body)
    latency = time.monotonic() - started
    return ConversationLog(
        caller_number=event.caller_number,
        business_name=business.name,
        body=body,
        sent_at=datetime.now(timezone.utc),
        status="sent",
        latency_seconds=latency,
    )
