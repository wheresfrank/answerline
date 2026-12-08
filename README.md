# Answerline

Answers missed calls for small home-services businesses by text, then follows up the lead. Built to be sold as a productized service to owner-operated plumbing and HVAC contractors, then productized.

## Layout

- `answerline/agent.py` core handler: a missed call becomes one text and one log entry
- `answerline/web.py` webhook server for Twilio-style missed-call events (JSON or form-encoded)
- `answerline/gateway.py` telephony interface; `fake_gateway.py` for tests and dry runs
- `outreach/` cold outreach engine, templates, and the outbox
- `content/` SEO articles; `site/build.py` renders them into `docs/` for GitHub Pages
- `data/` prospect list (gitignored)
- `tests/` unittest suite

## Run

```
python3 -m unittest discover -s tests -v
python3 -m answerline.serve          # local webhook on :8080 using the fake gateway
```

Stdlib only. No third-party dependencies.
