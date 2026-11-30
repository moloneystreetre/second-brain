#!/usr/bin/env python3
"""Turn a research-notes file into ready-to-post formats for blogs, LinkedIn and Facebook.

Usage:
    python3 tools/research_publish_pack.py NOTE.md OUT_DIR [--description "..."] [--tags "NGX,MTN,..."]

NOTE.md is a file written by the research-notes skill. Only its "## Note" section is published
(the internal header with Source figures, compliance and flags is never copied). If the file has a
"## Teasers" section, its "### LinkedIn" and "### Instagram / Facebook" posts are copied too.

Writes to OUT_DIR:
  Every format ends with the signature (Yinka Balogun, Founder, The MoloneyStreetRe, site link);
  blog.html and blog.md also show our small logo (served from moloneystreetre.com/assets).

  blog.html             standalone page: title, meta description, social preview tags, article
                        schema, house colours. Upload to a blog, or open it in a browser and copy the
                        article into a LinkedIn article or a blog editor (headings and bold paste across).
  blog.md               Markdown with front matter (title, description, date, tags) for WordPress,
                        Ghost, Substack, Medium or similar.
  linkedin-article.txt  title, then the article as plain text with headings on their own lines.
  linkedin-post.txt     the short LinkedIn post that links to the full note (from the teasers).
  facebook-post.txt     the whole note as one Facebook post: plain text, emoji headings, • bullets.
  facebook-short.txt    the short Facebook caption (from the teasers).

Standard library only. The writer must already have checked the note (compliance, no outside
platform or internal file names); this tool only re-formats it, and it refuses to run if it finds
".xlsx", "master file", "screener" or "investing.com" in the published part.
"""
import argparse
import datetime as dt
import html
import json
import re
import sys
from pathlib import Path

SITE = "https://www.moloneystreetre.com"
BANNED = [".xlsx", "master file", "screener", "investing.com"]
DEFAULT_TAGS = ["NGX", "NigerianStocks", "MSReAnalytics", "Investing"]
# Our own logo, as served by moloneystreetre.com (Yinka, 30 Nov 2026: every note ends with a signature and our small logo).
LOGO_URL = SITE + "/assets/FullLogo_NoBuffer.png"
AUTHOR = "Yinka Balogun"
ROLE = "Founder, The MoloneyStreetRe"
FB_HEAD = "📌"


def section(text, name, level=2):
    """Return the body under '## name' up to the next heading of the same or higher level."""
    hashes = "#" * level
    m = re.search(rf"^{hashes} {re.escape(name)}\s*$(.*?)(?=^#{{2,{level}}} (?!#)|\Z)", text, re.M | re.S)
    return m.group(1).strip() if m else ""


def inline_html(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*(?!\s)(.+?)(?<!\s)\*(?!\*)", r"<em>\1</em>", s)
    s = re.sub(r"\b((?:www\.)?moloneystreetre\.com)\b", r'<a href="https://www.moloneystreetre.com">\1</a>', s)
    return s


def plain(s):
    return re.sub(r"\*\*(.+?)\*\*", r"\1", s).replace("\\", "")


def blocks(md):
    """Yield (kind, payload) for the small Markdown subset the notes use."""
    para, items, kind = [], [], None
    def flush():
        nonlocal para, items, kind
        if para:
            yield ("p", " ".join(para)); para = []
        if items:
            yield (kind, items); items = []; kind = None
    for line in md.splitlines():
        line = line.rstrip()
        if not line:
            yield from flush(); continue
        h = re.match(r"^(#{1,6}) (.*)", line)
        ul = re.match(r"^[-*] (.*)", line)
        ol = re.match(r"^\d+\. (.*)", line)
        if h:
            yield from flush(); yield ("h%d" % len(h.group(1)), h.group(2))
        elif ul or ol:
            if para:
                yield ("p", " ".join(para)); para = []
            k = "ul" if ul else "ol"
            if kind and kind != k:
                yield (kind, items); items = []
            kind = k; items.append((ul or ol).group(1))
        else:
            if items:
                yield (kind, items); items = []; kind = None
            para.append(line)
    yield from flush()


def to_html(md):
    out = []
    for kind, val in blocks(md):
        if kind.startswith("h"):
            out.append(f"<{kind}>{inline_html(val)}</{kind}>")
        elif kind in ("ul", "ol"):
            out.append(f"<{kind}>" + "".join(f"<li>{inline_html(i)}</li>" for i in val) + f"</{kind}>")
        else:
            out.append(f"<p>{inline_html(val)}</p>")
    return "\n".join(out)


def to_text(md, facebook=False):
    out = []
    for kind, val in blocks(md):
        if kind.startswith("h"):
            out.append((f"{FB_HEAD} {plain(val).upper()}" if facebook else plain(val)))
        elif kind == "ul":
            out.append("\n".join(f"• {plain(i)}" for i in val))
        elif kind == "ol":
            out.append("\n".join(f"{n}. {plain(i)}" for n, i in enumerate(val, 1)))
        else:
            out.append(plain(val))
    return "\n\n".join(out)


PAGE = """<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} | The MoloneyStreetRe</title>
<meta name="description" content="{desc}">
<meta name="keywords" content="{keywords}">
<meta property="og:type" content="article">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:site_name" content="The MoloneyStreetRe">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{desc}">
{canonical}<script type="application/ld+json">{schema}</script>
<style>
:root {{ --green:#1E3F11; --green2:#122A0C; --gold:#D4A85A; --cream:#FBF8EE; --ink:#1d1d1b; --muted:#5b5b55; }}
body {{ margin:0; background:var(--cream); color:var(--ink); font:18px/1.65 Georgia, "Times New Roman", serif; }}
header {{ background:linear-gradient(var(--green), var(--green2)); color:#fff; padding:40px 16px 32px; }}
header .wrap, main {{ max-width:720px; margin:0 auto; }}
.label {{ color:var(--gold); font:700 13px/1 system-ui, sans-serif; letter-spacing:.06em; }}  /* never uppercase: brand is always 'The MoloneyStreetRe' */
header h1 {{ font:800 34px/1.2 system-ui, sans-serif; margin:12px 0 8px; }}
.byline {{ font:15px system-ui, sans-serif; opacity:.85; }}
main {{ padding:24px 16px 48px; }}
h2, h3 {{ font-family:system-ui, sans-serif; color:var(--green); margin-top:1.8em; }}
strong {{ color:var(--green2); }}
a {{ color:var(--green); }}
.signature {{ margin-top:40px; padding-top:20px; border-top:1px solid #d9d2bd; font-family:system-ui, sans-serif; }}
.signature img {{ height:36px; width:auto; display:block; margin-bottom:10px; }}
.signature .name {{ font-weight:700; color:var(--green); }}
.signature .role, .signature a {{ font-size:15px; color:var(--muted); }}
.cta {{ margin-top:40px; padding:20px; border-left:4px solid var(--gold); background:#fff; font-family:system-ui, sans-serif; }}
.disclaimer {{ color:var(--muted); font-size:15px; }}
</style>
</head>
<body>
<header><div class="wrap">
<div class="label">The MoloneyStreetRe · Street Research</div>
<h1>{title}</h1>
<div class="byline">{date_text}</div>
</div></header>
<main>
<article>
{body}
</article>
<div class="signature">
<img src="{logo}" alt="The MoloneyStreetRe logo">
<div class="name">{author}</div>
<div class="role">{role}</div>
<a href="{site}">www.moloneystreetre.com</a>
</div>
<div class="cta"><strong>Want the nightly scores behind this note?</strong><br>Every NGX stock, scored every weeknight at <a href="{site}">moloneystreetre.com</a>.</div>
</main>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("note")
    ap.add_argument("out_dir")
    ap.add_argument("--description", help="meta description, about 150 characters (default: first summary point)")
    ap.add_argument("--author", default=AUTHOR, help=f"signature name (default: {AUTHOR})")
    ap.add_argument("--role", default=ROLE, help=f"signature line under the name (default: {ROLE})")
    ap.add_argument("--logo", default=LOGO_URL, help="logo image URL for the HTML/Markdown signature")
    ap.add_argument("--url", help="the page's final web address, once known (adds canonical and og:url tags)")
    ap.add_argument("--tags", help="comma-separated tags (default: NGX, NigerianStocks, MSReAnalytics, Investing)")
    a = ap.parse_args()

    text = Path(a.note).read_text(encoding="utf-8")
    note = section(text, "Note")
    if not note:
        sys.exit("No '## Note' section found.")
    found = [b for b in BANNED if b.lower() in note.lower()]
    if found:
        sys.exit(f"Refusing: the note mentions {found}. Remove them first.")

    m = re.match(r"#\s+(.+)\n+(?:\*\*(.+?)\*\*\n+)?", note)
    title = m.group(1).strip()
    byline = (m.group(2) or "").strip()
    body = note[m.end():].strip()
    date_m = re.search(r"\((\d{4}-\d{2}-\d{2})\)", text.splitlines()[0])
    date = date_m.group(1) if date_m else dt.date.today().isoformat()
    date_text = byline.replace("The MoloneyStreetRe · Street Research · ", "") or date

    first_point = re.search(r"^[-*] (.+)$", body, re.M)
    desc = a.description or (plain(first_point.group(1)) if first_point else title)
    if len(desc) > 160:
        desc = desc[:157].rsplit(" ", 1)[0] + "…"
    tags = [t.strip().lstrip("#") for t in a.tags.split(",")] if a.tags else DEFAULT_TAGS
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:60]
    url = a.url
    canonical = (f'<link rel="canonical" href="{html.escape(url)}">\n<meta property="og:url" content="{html.escape(url)}">\n' if url else "")

    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    schema = json.dumps({
        "@context": "https://schema.org", "@type": "Article", "headline": title, "description": desc,
        "datePublished": date, "author": {"@type": "Organization", "name": "The MoloneyStreetRe"},
        "publisher": {"@type": "Organization", "name": "The MoloneyStreetRe", "url": SITE},
        "keywords": ", ".join(tags), **({"mainEntityOfPage": url} if url else {})}, ensure_ascii=False)
    (out / "blog.html").write_text(PAGE.format(
        title=html.escape(title), desc=html.escape(desc), keywords=html.escape(", ".join(tags)), canonical=canonical,
        schema=schema, date_text=html.escape(date_text), body=to_html(body), site=SITE, logo=html.escape(a.logo),
        author=html.escape(a.author), role=html.escape(a.role)), encoding="utf-8")

    front = "\n".join(["---", f'title: "{title}"', f'description: "{desc}"', f"date: {date}",
                       f"slug: {slug}", "author: The MoloneyStreetRe",
                       "tags: [" + ", ".join(tags) + "]", "---", ""])
    sig_md = (f"\n\n---\n\n![The MoloneyStreetRe logo]({a.logo})\n\n"
              f"**{a.author}**  \n{a.role}  \n[www.moloneystreetre.com]({SITE})\n")
    sig_txt = f"\n\n—\n{a.author}\n{a.role}\nwww.moloneystreetre.com"
    (out / "blog.md").write_text(front + f"\n# {title}\n\n*{date_text}*\n\n" + body + sig_md, encoding="utf-8")

    hashtags = " ".join("#" + t for t in tags)
    (out / "linkedin-article.txt").write_text(
        f"TITLE: {title}\n\n{date_text}\n\n{to_text(body)}{sig_txt}\n\n{hashtags}\n", encoding="utf-8")
    (out / "facebook-post.txt").write_text(
        f"📊 {title}\n{date_text}\n\n{to_text(body, facebook=True)}{sig_txt}\n\n{hashtags}\n", encoding="utf-8")

    teasers = section(text, "Teasers")
    for name, fname in (("LinkedIn", "linkedin-post.txt"), ("Instagram / Facebook", "facebook-short.txt")):
        t = section(teasers, name, level=3) if teasers else ""
        if t:
            (out / fname).write_text(t + "\n", encoding="utf-8")

    for f in sorted(out.iterdir()):
        print(f"{f}  ({f.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
