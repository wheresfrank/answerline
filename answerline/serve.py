"""Run the webhook locally.

    python3 -m answerline.serve                       # fake gateway, port 8080
    python3 -m answerline.serve --gateway twilio      # real Twilio (needs env vars)

Business comes from ANSWERLINE_BUSINESS (default "Answerline Demo") or --business.
"""

import argparse
import os

from answerline.agent import Business
from answerline.fake_gateway import FakeGateway
from answerline.web import make_server


def build_gateway(choice: str):
    if choice == "fake":
        return FakeGateway()
    if choice == "twilio":
        from answerline.twilio_gateway import TwilioGateway

        return TwilioGateway()
    raise ValueError(f"unknown gateway: {choice}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8080")))
    parser.add_argument("--gateway", choices=["fake", "twilio"], default="fake")
    parser.add_argument("--business", default=os.environ.get("ANSWERLINE_BUSINESS", "Answerline Demo"))
    args = parser.parse_args()

    gateway = build_gateway(args.gateway)
    business = Business(name=args.business, industry="home services")
    server = make_server(("0.0.0.0", args.port), gateway, business)
    print(f"answerline listening on :{args.port} gateway={args.gateway} business={business.name!r}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
