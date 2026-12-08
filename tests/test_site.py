import tempfile
import unittest
from pathlib import Path

from www.build import build, parse_article, md_to_html


class BuildTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        content = self.tmp / "content"
        content.mkdir()
        (content / "a.md").write_text(
            "---\ntitle: What a Missed Call Costs a Plumber\ndescription: Worked example.\n---\n\n"
            "# What a Missed Call Costs a Plumber\n\nFive missed calls a week is **real money**.\n\n## Do the math\n\n"
            "- A $600 job\n- Ten missed calls a month\n"
        )
        (content / "b.md").write_text(
            "---\ntitle: After-Hours Answering: What It Should Cost\ndescription: Pricing.\n---\n\n# After-Hours Answering: What It Should Cost\n\nBody text.\n"
        )
        self.content, self.out = content, self.tmp / "docs"

    def test_parse_article_reads_front_matter_and_strips_title(self):
        meta, body = parse_article((self.content / "a.md").read_text())
        self.assertEqual(meta["title"], "What a Missed Call Costs a Plumber")
        self.assertIn("Five missed calls", body)

    def test_md_to_html_handles_headings_bold_and_lists(self):
        html = md_to_html("Intro\n\n- one\n- two\n\n## Head\n\n**bold** text").replace("\n", "")
        self.assertIn("<h2>Head</h2>", html)
        self.assertIn("<strong>bold</strong>", html)
        self.assertIn("<ul><li>one</li><li>two</li></ul>", html)

    def test_build_writes_index_and_article_pages(self):
        written = build(self.content, self.out)
        index = (self.out / "index.html").read_text()
        self.assertIn("What a Missed Call Costs a Plumber", index)
        self.assertIn("After-Hours Answering", index)
        self.assertIn('href="/answerline/after-hours-answering-what-it-should-cost/"', index)
        article = (self.out / "what-a-missed-call-costs-a-plumber" / "index.html").read_text()
        self.assertIn("<h1>What a Missed Call Costs a Plumber</h1>", article)
        self.assertIn("mailto:", article)
        self.assertEqual(len(written), 3)


if __name__ == "__main__":
    unittest.main()
