"""Minimal HTTP webhook for missed-call events. Accepts JSON or form-encoded payloads."""

import json
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

from answerline.agent import Business, CallEvent, handle_missed_call
from answerline.gateway import TelephonyGateway

MISSED_STATUSES = {"no-answer", "busy", "failed"}


def make_server(
    address,
    gateway: TelephonyGateway,
    business: Business,
    forward_to: str | None = None,
    public_base_url: str | None = None,
) -> ThreadingHTTPServer:
    """Webhook server. forward_to and public_base_url enable the /voice endpoint:
    an incoming call rings the owner for 20 seconds; if unanswered, Twilio calls
    /webhook/missed-call (with DialCallStatus=no-answer) and the caller gets a text."""

    def _xml(handler, code: int, xml: str) -> None:
        data = xml.encode()
        handler.send_response(code)
        handler.send_header("Content-Type", "application/xml")
        handler.send_header("Content-Length", str(len(data)))
        handler.end_headers()
        handler.wfile.write(data)

    class Handler(BaseHTTPRequestHandler):
        def _respond(self, code: int, payload: dict) -> None:
            data = json.dumps(payload).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path == "/healthz":
                self._respond(200, {"ok": True, "business": business.name})
            elif self.path == "/voice":
                if not (forward_to and public_base_url):
                    self._respond(400, {"error": "voice is not configured: set forward_to and public_base_url"})
                    return
                base = public_base_url.rstrip("/")
                _xml(
                    self,
                    200,
                    '<?xml version="1.0" encoding="UTF-8"?><Response>'
                    f'<Dial timeout="20" action="{base}/webhook/missed-call" method="POST">'
                    f"<Number>{forward_to}</Number></Dial></Response>",
                )
            else:
                self._respond(404, {"error": "not found"})

        def do_POST(self):
            if self.path != "/webhook/missed-call":
                self._respond(404, {"error": "not found"})
                return
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b""
            content_type = self.headers.get("Content-Type", "")
            if "application/x-www-form-urlencoded" in content_type:
                form = parse_qs(raw.decode(errors="replace"))
                payload = {k: v[0] for k, v in form.items()}
            else:
                try:
                    payload = json.loads(raw or b"{}")
                except json.JSONDecodeError:
                    self._respond(400, {"error": "invalid json"})
                    return
            # Twilio's Dial action callback reports the forwarded leg in DialCallStatus
            # (the inbound leg shows CallStatus=completed either way).
            call_status = payload.get("DialCallStatus") or payload.get("CallStatus") or "no-answer"
            if call_status not in MISSED_STATUSES:
                self._respond(200, {"status": "ignored", "reason": "call was not missed"})
                return
            from_number = payload.get("From", "").strip()
            if not from_number:
                self._respond(400, {"error": "From is required"})
                return
            event = CallEvent(
                caller_number=from_number,
                caller_name=payload.get("CallerName") or None,
                received_at=datetime.now(timezone.utc),
            )
            try:
                log = handle_missed_call(event, business, gateway)
            except Exception as exc:
                self._respond(502, {"error": f"sms failed: {exc}"})
                return
            self._respond(
                200,
                {
                    "status": log.status,
                    "to": log.caller_number,
                    "body": log.body,
                    "latency_seconds": log.latency_seconds,
                },
            )

        def log_message(self, format, *args):
            return

    return ThreadingHTTPServer(address, Handler)
