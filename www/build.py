"""Render content/*.md into docs/ as a tiny static site for GitHub Pages.

Articles use a simple front matter block (key: value lines between --- markers) with
title and description. Markdown support is intentionally minimal: h2, paragraphs,
bullet lists, bold, links.
"""

import html
import re
from pathlib import Path

SITE_NAME = "Answerline"
TAGLINE = "Every missed call answered in seconds, by text."
CONTACT_EMAIL = "hey.elliot@agentmail.to"

CSS = """
body{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;max-width:680px;margin:0 auto;padding:2rem 1.25rem;line-height:1.55;color:#1a1a1a;background:#fff}
header{display:flex;justify-content:space-between;align-items:baseline;border-bottom:1px solid #e5e5e5;padding-bottom:.75rem;margin-bottom:2rem}
header a{color:#1a1a1a;text-decoration:none;font-weight:700}
header a.cta{background:#0f62fe;color:#fff;padding:.4rem .8rem;border-radius:6px;font-weight:600;font-size:.9rem}
h1{font-size:1.9rem;line-height:1.2;margin-bottom:1rem}
h2{font-size:1.3rem;margin-top:2rem}
a{color:#0f62fe}
article li{margin:.3rem 0}
.meta{color:#666;font-size:.9rem}
.cta{border:1px solid #e5e5e5;border-radius:8px;padding:1rem 1.25rem;margin:2rem 0;background:#fafafa}
ul.posts{padding-left:0;list-style:none}
ul.posts li{margin:.9rem 0}
ul.posts a{font-weight:600;font-size:1.05rem;text-decoration:none}
ul.posts p{margin:.2rem 0 0;color:#444}
footer{margin-top:3rem;color:#888;font-size:.85rem;border-top:1px solid #e5e5e5;padding-top:1rem}
""".strip()


def parse_article(text: str) -> tuple[dict, str]:
    meta: dict = {}
    body = text
    if text.startswith("---"):
        _, front, body = text.split("---", 2)
        for line in front.strip().splitlines():
            if ":" in line:
                key, value = line.split(":", 1)
                meta[key.strip()] = value.strip()
    return meta, body.strip()


def _inline(text: str) -> str:
    escaped = html.escape(text)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', escaped)
    return escaped


def md_to_html(md: str) -> str:
    out: list[str] = []
    in_list = False
    for line in md.splitlines():
        stripped = line.strip()
        if stripped.startswith("- "):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{_inline(stripped[2:])}</li>")
            continue
        if in_list:
            out.append("</ul>")
            in_list = False
        if not stripped:
            continue
        if stripped.startswith("# "):
            continue
        if stripped.startswith("## "):
            out.append(f"<h2>{_inline(stripped[3:])}</h2>")
        else:
            out.append(f"<p>{_inline(stripped)}</p>")
    if in_list:
        out.append("</ul>")
    return "\n".join(out)


def slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return slug or "article"


def _page(title: str, description: str, body_html: str) -> str:
    return (
        "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
        f"<title>{html.escape(title)}</title>"
        f"<meta name=\"description\" content=\"{html.escape(description)}\">"
        f"<style>{CSS}</style></head><body>"
        f"<header><a href=\"/{SITE_NAME.lower()}/\">{SITE_NAME}</a>"
        f"<a class=\"cta\" href=\"mailto:{CONTACT_EMAIL}\">Get the free 14-day pilot</a></header>"
        f"{body_html}"
        "<footer>Answerline answers missed calls for small home-services businesses by text. "
        f"Email <a href=\"mailto:{CONTACT_EMAIL}\">{CONTACT_EMAIL}</a>.</footer>"
        "</body></html>"
    )


def build(content_dir: Path, out_dir: Path, base_path: str = f"/{SITE_NAME.lower()}/") -> list[Path]:
    articles = []
    for path in sorted(content_dir.glob("*.md")):
        meta, body = parse_article(path.read_text(encoding="utf-8"))
        if not meta.get("title"):
            continue
        articles.append((meta, body))
    articles.sort(key=lambda a: a[0].get("date", ""), reverse=True)

    written: list[Path] = []
    out_dir.mkdir(parents=True, exist_ok=True)

    items = []
    for meta, body in articles:
        slug = slugify(meta["title"])
        items.append(
            f'<li><a href="{base_path}{slug}/">{html.escape(meta["title"])}</a>'
            f"<p>{html.escape(meta.get('description', ''))}</p></li>"
        )
        article_html = (
            f"<article><p class=\"meta\">{html.escape(meta.get('date', ''))}</p>"
            f"<h1>{html.escape(meta['title'])}</h1>{md_to_html(body)}"
            "<div class=\"cta\"><strong>Try this on your own business line, free for 14 days.</strong> "
            f"Email <a href=\"mailto:{CONTACT_EMAIL}\">{CONTACT_EMAIL}</a> and mention your trade and city. "
            "Setup takes about ten minutes.</div></article>"
        )
        page_dir = out_dir / slug
        page_dir.mkdir(exist_ok=True)
        page_path = page_dir / "index.html"
        page_path.write_text(_page(meta["title"], meta.get("description", ""), article_html), encoding="utf-8")
        written.append(page_path)

    index_html = (
        f"<h1>{html.escape(TAGLINE)}</h1>"
        "<p>Answerline texts every caller you miss within seconds, asks what they need, and keeps the lead "
        "warm until you can call back. Built for owner-operated plumbing, HVAC, and home-services shops.</p>"
        f"<ul class=\"posts\">{''.join(items)}</ul>"
    )
    index_path = out_dir / "index.html"
    index_path.write_text(_page(SITE_NAME, TAGLINE, index_html), encoding="utf-8")
    written.append(index_path)
    return written


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    paths = build(root / "content", root / "docs")
    print(f"wrote {len(paths)} pages to docs/")
