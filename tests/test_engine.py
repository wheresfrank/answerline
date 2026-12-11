import csv
import json
import re
import tempfile
import unittest
from pathlib import Path

from outreach.engine import load_prospects, next_batch, queue_batch, load_state, render

HEADER = "business_name,owner_name,phone,email,website,city,state,source_url,observation\n"
ROWS = [
    "Ridgeline Plumbing,Bob Hart,+15550000001,bob@ridgeline.example,https://ridgeline.example,Austin,TX,https://ridgeline.example/about,'Answers their own phone; no after-hours line.'",
    "Summit HVAC,,+15550000002,info@summit.example,https://summit.example,Denver,CO,https://summit.example,",
    "No Email Plumbing,Sam Lee,+15550000003,,,Phoenix,AZ,https://noemail.example,",
]


class EngineTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.csv_path = self.tmp / "prospects.csv"
        self.csv_path.write_text(HEADER + "\n".join(ROWS) + "\n")
        self.state_path = self.tmp / "state.json"
        self.outbox = self.tmp / "outbox"
        self.template = Path(__file__).resolve().parent.parent / "outreach" / "templates" / "cold_1.txt"

    def test_load_prospects_skips_rows_without_email(self):
        prospects = load_prospects(self.csv_path)
        self.assertEqual([p["business_name"] for p in prospects], ["Ridgeline Plumbing", "Summit HVAC"])

    def test_render_uses_observation_when_present_and_honest_fallback_when_not(self):
        prospects = load_prospects(self.csv_path)
        with_obs = render(self.template, prospects[0], "Frank")
        without_obs = render(self.template, prospects[1], "Frank")
        self.assertIn("no after-hours line", with_obs)
        self.assertIn("Hi Bob", with_obs)
        self.assertNotIn("Hi ,", without_obs)
        self.assertIn("how you handle calls", without_obs)

    def test_queue_batch_writes_eml_files_and_records_state(self):
        prospects = load_prospects(self.csv_path)
        written = queue_batch(prospects, self.outbox, self.state_path, self.template, "2026-12-08", count=1)
        self.assertEqual(len(written), 1)
        text = written[0].read_text()
        self.assertTrue(text.startswith("To: bob@ridgeline.example"))
        self.assertIn("Subject:", text)
        self.assertIn("Ridgeline Plumbing", text)
        state = load_state(self.state_path)
        self.assertIn("Ridgeline Plumbing", state["queued"])

    def test_queue_batch_never_duplicates_a_prospect(self):
        prospects = load_prospects(self.csv_path)
        queue_batch(prospects, self.outbox, self.state_path, self.template, "2026-12-08", count=5)
        second = queue_batch(prospects, self.outbox, self.state_path, self.template, "2026-12-09", count=5)
        self.assertEqual(second, [])

    def test_slug_is_filename_safe(self):
        prospects = load_prospects(self.csv_path)
        written = queue_batch(prospects, self.outbox, self.state_path, self.template, "2026-12-08", count=1)
        self.assertRegex(written[0].name, r"^[a-z0-9-]+\.eml$")

    def test_render_prefers_a_lookup_observation_for_the_right_business_only(self):
        prospects = load_prospects(self.csv_path)
        obs = {"Summit HVAC": "Family run in Denver since 2011 and still on call for boilers."}
        self.assertIn("Denver since 2011", render(self.template, prospects[1], "Frank", observations=obs))
        other = render(self.template, prospects[1], "Frank", observations={"Ridgeline Plumbing": "unrelated"})
        self.assertNotIn("unrelated", other)
        self.assertIn("how you handle calls", other)

    def test_next_batch_lists_prospects_not_yet_queued(self):
        prospects = load_prospects(self.csv_path)
        names = [p["business_name"] for p in next_batch(prospects, self.state_path, 5)]
        self.assertEqual(names, ["Ridgeline Plumbing", "Summit HVAC"])
        queue_batch(prospects, self.outbox, self.state_path, self.template, "2026-12-08", count=1)
        names = [p["business_name"] for p in next_batch(prospects, self.state_path, 5)]
        self.assertEqual(names, ["Summit HVAC"])


if __name__ == "__main__":
    unittest.main()
