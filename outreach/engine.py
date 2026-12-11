"""Outreach engine. Drafts personalized cold emails into a dated outbox.

There is deliberately no send mode. Cold email to a researched list goes out only from a
dedicated sending domain, never from Frank's Brevo account (its terms require opt-in, and a
ban would take down the transactional send path too). A sender plugs in later; drafting,
dedupe, and state live here.
"""

import argparse
import csv
import json
import re
from datetime import date
from pathlib import Path

FALLBACK_OBSERVATION = (
    "I came across {business_name} and wanted to ask how you handle calls that come in "
    "while your techs are on a job."
)
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def load_prospects(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return [r for r in rows if r.get("email") and EMAIL_RE.match(r["email"].strip())]


def load_state(path: Path) -> dict:
    if path.exists():
        return json.loads(path.read_text())
    return {"queued": {}, "sent": {}}


def _save_state(path: Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=2))


def slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "prospect"


def render(template: Path, prospect: dict, sender_name: str = "Frank", observations: dict | None = None) -> str:
    owner = (prospect.get("owner_name") or "").strip()
    name = prospect["business_name"].strip()
    looked_up = (observations or {}).get(name, "").strip()
    fields = {
        "business_name": name,
        "owner_first": owner.split()[0] if owner else "there",
        "city": (prospect.get("city") or "").strip(),
        "state": (prospect.get("state") or "").strip(),
        "observation": (prospect.get("observation") or "").strip() or looked_up or FALLBACK_OBSERVATION.format(business_name=name),
        "sender_name": sender_name,
    }
    body = template.read_text(encoding="utf-8")
    subject, _, rest = body.partition("\n")
    fields["subject"] = subject.removeprefix("Subject:").format(**fields).strip()
    text = rest.strip().format(**fields)
    return f"To: {prospect['email'].strip()}\nSubject: {fields['subject']}\n\n{text}\n"


def next_batch(prospects: list[dict], state_path: Path, count: int = 20) -> list[dict]:
    """The prospects the next queue_batch call would draft: emaillable and not yet queued or sent."""
    state = load_state(state_path)
    already = set(state["queued"]) | set(state["sent"])
    return [p for p in prospects if p["business_name"] not in already][:count]


def queue_batch(
    prospects: list[dict],
    outbox: Path,
    state_path: Path,
    template: Path,
    day: str,
    count: int = 20,
    sender_name: str = "Frank",
    observations: dict | None = None,
) -> list[Path]:
    state = load_state(state_path)
    already = set(state["queued"]) | set(state["sent"])
    fresh = [p for p in prospects if p["business_name"] not in already][:count]
    target = outbox / day
    target.mkdir(parents=True, exist_ok=True)
    written = []
    for p in fresh:
        path = target / f"{slugify(p['business_name'])}.eml"
        path.write_text(render(template, p, sender_name, observations), encoding="utf-8")
        state["queued"][p["business_name"]] = day
        written.append(path)
    _save_state(state_path, state)
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description="Draft personalized cold emails into a dated outbox.")
    parser.add_argument("--prospects", type=Path, default=Path("data/prospects.csv"))
    parser.add_argument("--outbox", type=Path, default=Path("outbox"))
    parser.add_argument("--template", type=Path, default=Path("outreach/templates/cold_1.txt"))
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--day", default=date.today().isoformat())
    parser.add_argument("--preview", action="store_true", help="print the next batch as JSON instead of drafting")
    parser.add_argument("--observations", type=Path, default=Path("data/observations.json"))
    args = parser.parse_args()
    prospects = load_prospects(args.prospects)
    state_path = args.outbox / "state.json"
    if args.preview:
        print(json.dumps([{"business_name": p["business_name"], "source_url": p.get("source_url", "")}
                          for p in next_batch(prospects, state_path, args.count)], indent=1))
        return
    observations = json.loads(args.observations.read_text()) if args.observations.exists() else {}
    written = queue_batch(
        prospects, args.outbox, state_path, args.template, args.day, args.count, observations=observations
    )
    print(f"queued {len(written)} drafts in {args.outbox / args.day} ({len(observations)} observations on file)")
    for w in written:
        print(f"  {w}")


if __name__ == "__main__":
    main()
