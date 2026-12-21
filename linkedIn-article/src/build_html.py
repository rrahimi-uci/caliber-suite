#!/usr/bin/env python3
"""Build article.html, the page used to publish the LinkedIn article and its feed posts.

The page shows the article as it will read, with its images and videos in place, and adds:

- "Copy title", for LinkedIn's headline field;
- "Copy article", which copies the body as formatted text (headings, bold, quotes, lists, links). LinkedIn does
  not take media from a paste, so each image and video becomes a numbered "MEDIA n OF 14" line naming the file;
- a download button for every image, video and captions file, numbered to match those lines, and "Download all";
- the feed posts from post.md, each with a copy button, a character count and the files to attach.

article.md and post.md are the only sources of text, and src/page.html is the page template. Needs pandoc:

    python3 linkedIn-article/src/build_html.py

Chrome does not download from a page opened as a file; src/serve.py serves the page locally so downloads work.
"""

from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTICLE, POSTS, TEMPLATE, OUT = ROOT / "article.md", ROOT / "post.md", ROOT / "src" / "page.html", ROOT / "article.html"
MEDIA = re.compile(r"`((?:images|video)/[^`\s]+)`")


def article_fragment() -> tuple[str, str]:
    """Return the article's title and its body as HTML, without the title."""
    if not shutil.which("pandoc"):
        sys.exit("pandoc is required on PATH")
    text = ARTICLE.read_text(encoding="utf-8")
    title = next(line[2:].strip() for line in text.splitlines() if line.startswith("# "))
    body = subprocess.run(
        ["pandoc", "-f", "gfm", "-t", "html5", "--wrap=none"],
        input=text,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    body = re.sub(r"<h1[^>]*>.*?</h1>\s*", "", body, count=1, flags=re.DOTALL)
    return title, body


def feed_posts() -> list[dict[str, object]]:
    """Every ```text block in post.md, with the label above it and the media files named since the last block."""
    posts: list[dict[str, object]] = []
    label, segment, block = "", [], None
    for line in POSTS.read_text(encoding="utf-8").splitlines():
        if block is not None:
            if line.startswith("```"):
                media = list(dict.fromkeys(MEDIA.findall("\n".join(segment))))
                posts.append({"label": label, "text": "\n".join(block).strip(), "media": media})
                block, segment = None, []
            else:
                block.append(line)
            continue
        if line.startswith("```text"):
            block = []
            continue
        segment.append(line)
        heading = re.match(r"##\s+\d+\.\s+(.*?)(?:\s+\(.*\))?\s*$", line)
        bold = re.match(r"\*\*(.+?)\*\*", line)
        if heading:
            label = heading.group(1)
        elif bold:
            label = bold.group(1)
        elif line.startswith("First comment"):
            label = "First comment, posted right after the launch post"
    return posts


def posts_html(posts: list[dict[str, object]]) -> str:
    cards = []
    for i, post in enumerate(posts):
        attach = html.escape(json.dumps(post["media"]))
        cards.append(f"""
  <div class="post">
    <div class="post-head"><b>{html.escape(str(post["label"]))}</b>
      <button type="button" data-post="{i}">Copy post</button></div>
    <div class="post-meta"><span class="count" data-count="{i}"></span><span data-attach="{attach}"></span></div>
    <pre>{html.escape(str(post["text"]))}</pre>
  </div>""")
    return "".join(cards)


def main() -> None:
    title, body = article_fragment()
    posts = feed_posts()
    if not posts:
        sys.exit("No ```text blocks found in post.md")
    page = TEMPLATE.read_text(encoding="utf-8")
    for marker, value in {
        "%%TITLE%%": html.escape(title),
        "%%BODY%%": body,
        "%%POSTS%%": posts_html(posts),
        "%%POSTS_JSON%%": json.dumps(posts, ensure_ascii=False).replace("</", "<\\/"),
    }.items():
        if marker not in page:
            sys.exit(f"{TEMPLATE.name} has no {marker} marker")
        page = page.replace(marker, value)
    OUT.write_text(page, encoding="utf-8")
    print(f"Wrote {OUT.relative_to(ROOT.parent)}: {len(posts)} feed posts")


if __name__ == "__main__":
    main()
