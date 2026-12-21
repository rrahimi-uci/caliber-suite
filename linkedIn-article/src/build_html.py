#!/usr/bin/env python3
"""Build article.html: a preview of the LinkedIn article with copy buttons for publishing.

The page shows the article as it will read, with its images and videos in place, and adds:

- "Copy title", for LinkedIn's headline field;
- "Copy article", which copies the body as formatted text (headings, bold, quotes, lists, links). Each image and
  video becomes a marked line naming the file to upload in its place, because LinkedIn does not take media from a
  paste;
- the feed posts from post.md, each with its own copy button, character count and the file to attach.

article.md and post.md stay the only sources of text. Run from anywhere (needs pandoc):

    python3 linkedIn-article/src/build_html.py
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
ARTICLE, POSTS, OUT = ROOT / "article.md", ROOT / "post.md", ROOT / "article.html"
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
    posts, label, segment, block = [], "", [], None
    for line in POSTS.read_text(encoding="utf-8").splitlines():
        if block is not None:
            if line.startswith("```"):
                posts.append(
                    {"label": label, "text": "\n".join(block).strip(), "media": MEDIA.findall("\n".join(segment))}
                )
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
        media = post["media"]
        attach = (
            "Attach: " + " · ".join(f'<a href="{html.escape(m)}">{html.escape(m)}</a>' for m in media)
            if media
            else "Text only"
        )
        cards.append(f"""
  <div class="post">
    <div class="post-head"><b>{html.escape(str(post["label"]))}</b>
      <button type="button" data-post="{i}">Copy post</button></div>
    <div class="post-meta"><span class="count" data-count="{i}"></span> · {attach}</div>
    <pre>{html.escape(str(post["text"]))}</pre>
  </div>""")
    return "".join(cards)


PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
  body {{ margin: 0; color: #1d2226; background: #f3f2ef; font: 20px/1.6 -apple-system, "Segoe UI", Helvetica, Arial, sans-serif; }}
  .bar {{ position: sticky; top: 0; z-index: 5; background: #fff; border-bottom: 1px solid #ddd; box-shadow: 0 2px 8px rgba(0,0,0,.06); }}
  .bar-in {{ max-width: 920px; margin: 0 auto; padding: 12px 20px; display: flex; flex-wrap: wrap; align-items: center; gap: 10px; font-size: 15px; line-height: 1.4; }}
  .bar-in .steps {{ flex: 1 1 360px; color: #555; }}
  button, .btn {{ font: 600 15px -apple-system, "Segoe UI", Helvetica, Arial, sans-serif; padding: 8px 16px; border-radius: 999px; border: 1px solid #0a66c2; background: #0a66c2; color: #fff; cursor: pointer; text-decoration: none; white-space: nowrap; }}
  button.ghost, .btn.ghost {{ background: #fff; color: #0a66c2; }}
  button.done {{ background: #057642; border-color: #057642; color: #fff; }}
  .sheet {{ scroll-margin-top: 90px; max-width: 744px; margin: 28px auto; padding: 40px 48px; background: #fff; border-radius: 10px; box-shadow: 0 1px 3px rgba(0,0,0,.12); }}
  h1 {{ font-size: 42px; line-height: 1.2; margin: 0 0 16px; }}
  h2 {{ font-size: 30px; line-height: 1.25; margin: 48px 0 12px; }}
  img, video {{ display: block; width: 100%; height: auto; margin: 24px auto 4px; border-radius: 6px; background: #000; }}
  .file {{ font: 13px/1.4 ui-monospace, Menlo, Consolas, monospace; color: #666; margin: 0 0 24px; }}
  .file a {{ color: #666; }}
  blockquote {{ margin: 28px 0; padding: 4px 24px; border-left: 4px solid #6d5efc; font-size: 24px; }}
  a {{ color: #0a66c2; overflow-wrap: anywhere; }}
  code {{ font: 0.9em ui-monospace, Menlo, Consolas, monospace; background: #f3f2ef; padding: 1px 5px; border-radius: 4px; }}
  .posts h2 {{ margin-top: 0; }}
  .posts > p {{ font-size: 17px; color: #555; }}
  .post {{ margin: 24px 0; border: 1px solid #ddd; border-radius: 10px; overflow: hidden; }}
  .post-head {{ display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 12px 16px; background: #f8f8f6; font-size: 17px; }}
  .post-meta {{ padding: 8px 16px 0; font-size: 14px; color: #666; }}
  .post-meta a {{ color: #666; font-family: ui-monospace, Menlo, Consolas, monospace; }}
  .post-meta .over {{ color: #b42318; font-weight: 700; }}
  .post pre {{ margin: 0; padding: 12px 16px 16px; white-space: pre-wrap; font: 16px/1.5 -apple-system, "Segoe UI", Helvetica, Arial, sans-serif; }}
  .toast {{ position: fixed; left: 50%; bottom: 28px; transform: translateX(-50%); background: #1d2226; color: #fff; padding: 10px 18px; border-radius: 8px; font-size: 15px; opacity: 0; transition: opacity .2s; pointer-events: none; }}
  .toast.show {{ opacity: 1; }}
</style>
</head>
<body>
<div class="bar"><div class="bar-in">
  <span class="steps"><b>LinkedIn → Write article.</b> Upload the cover image, copy the title into the headline and
  the article into the body, then replace each <b>INSERT</b> line with that file through the <b>Media</b> button.</span>
  <a class="btn ghost" href="images/01-cover.png" title="images/01-cover.png">Cover image</a>
  <button type="button" id="copy-title">Copy title</button>
  <button type="button" id="copy-article">Copy article</button>
  <a class="btn ghost" href="#feed-posts">Feed posts ↓</a>
</div></div>

<div class="sheet">
<h1 id="title">{title_html}</h1>
<div id="article">
{body}
</div>
</div>

<div class="sheet posts" id="feed-posts">
<h2>Feed posts</h2>
<p>Feed posts are plain text: LinkedIn keeps the line breaks and drops other formatting. Post the launch post with the
teaser video, then the first comment with the links. The follow-ups are for the days after, one image each.</p>
{posts}
</div>

<div class="toast" id="toast"></div>

<script>
const POSTS = {posts_json};
const toast = (msg) => {{ const t = document.getElementById('toast'); t.textContent = msg; t.classList.add('show');
  clearTimeout(toast.timer); toast.timer = setTimeout(() => t.classList.remove('show'), 2200); }};

// Label each image and video with its file, so the reader knows what to upload where.
const mediaFile = (el) => el.tagName === 'VIDEO'
  ? (el.querySelector('source') || el).getAttribute('src') : el.getAttribute('src');
document.querySelectorAll('#article img, #article video').forEach((el) => {{
  const src = mediaFile(el), cap = document.createElement('p');
  cap.className = 'file';
  cap.innerHTML = (el.tagName === 'VIDEO' ? 'Video: ' : 'Image: ') + '<a href="' + src + '">' + src + '</a>';
  (el.closest('p') || el).after(cap);
}});

// The article body as LinkedIn should receive it: text and links kept, media replaced by an INSERT line.
function articleForLinkedIn() {{
  const copy = document.getElementById('article').cloneNode(true);
  copy.querySelectorAll('.file').forEach((e) => e.remove());
  copy.querySelectorAll('img, video').forEach((el) => {{
    const holder = el.closest('p');
    // The cover goes in LinkedIn's cover field, not the body.
    if (el.tagName === 'IMG' && el.getAttribute('src') === 'images/01-cover.png') {{ (holder || el).remove(); return; }}
    let line;
    if (el.tagName === 'VIDEO') {{
      const src = mediaFile(el);
      const name = src.split('/').pop();
      const upload = name === 'caliber-book-teaser-captioned.mp4'
        ? 'video/caliber-book-teaser.mp4, with captions video/caliber-book-teaser.srt' : src.replace(/^\\.\\.\\//, '') +
          ', with captions ' + src.replace(/^\\.\\.\\//, '').replace(/\\.mp4$/, '.srt');
      line = 'INSERT VIDEO: ' + upload;
    }} else {{
      line = 'INSERT IMAGE: ' + el.getAttribute('src') + ' (alt text: ' + el.getAttribute('alt') + ')';
    }}
    const p = document.createElement('p');
    p.innerHTML = '<strong>' + line.replace(/&/g, '&amp;').replace(/</g, '&lt;') + '</strong>';
    (holder && holder.textContent.trim() === '' ? holder : el).replaceWith(p);
  }});
  return copy;
}}

async function copyRich(htmlText, plainText) {{
  try {{
    await navigator.clipboard.write([new ClipboardItem({{
      'text/html': new Blob([htmlText], {{ type: 'text/html' }}),
      'text/plain': new Blob([plainText], {{ type: 'text/plain' }}),
    }})]);
    return true;
  }} catch (e) {{
    // Older browsers, or a page the clipboard API refuses: select a hidden copy and use the browser's own copy.
    const box = document.createElement('div');
    box.contentEditable = 'true'; box.style.cssText = 'position:fixed;left:-9999px;top:0;';
    box.innerHTML = htmlText; document.body.appendChild(box);
    const range = document.createRange(); range.selectNodeContents(box);
    const sel = getSelection(); sel.removeAllRanges(); sel.addRange(range);
    const ok = document.execCommand('copy'); sel.removeAllRanges(); box.remove();
    return ok;
  }}
}}

async function copyPlain(text) {{
  try {{ await navigator.clipboard.writeText(text); return true; }}
  catch (e) {{
    const t = document.createElement('textarea'); t.value = text; t.style.cssText = 'position:fixed;left:-9999px;';
    document.body.appendChild(t); t.select(); const ok = document.execCommand('copy'); t.remove(); return ok;
  }}
}}

function mark(btn, ok, msg) {{
  toast(ok ? msg : 'Copy failed: select the text and copy it by hand');
  if (!ok) return;
  const label = btn.textContent; btn.classList.add('done'); btn.textContent = 'Copied ✓';
  setTimeout(() => {{ btn.classList.remove('done'); btn.textContent = label; }}, 1800);
}}

document.getElementById('copy-title').addEventListener('click', async (e) =>
  mark(e.currentTarget, await copyPlain(document.getElementById('title').textContent.trim()), 'Title copied: paste it into the headline'));
document.getElementById('copy-article').addEventListener('click', async (e) => {{
  const a = articleForLinkedIn();
  const box = document.createElement('div'); box.style.cssText = 'position:fixed;left:-9999px;top:0;width:700px;';
  box.appendChild(a); document.body.appendChild(box); const plain = a.innerText; box.remove();
  mark(e.currentTarget, await copyRich(a.innerHTML, plain), 'Article copied: paste it into the body, then add each INSERT item');
}});
document.querySelectorAll('[data-post]').forEach((btn) => btn.addEventListener('click', async () =>
  mark(btn, await copyPlain(POSTS[btn.dataset.post].text), 'Post copied: paste it into a new LinkedIn post')));
document.querySelectorAll('[data-count]').forEach((el) => {{
  const n = [...POSTS[el.dataset.count].text].length;
  el.textContent = n.toLocaleString() + ' / 3,000 characters';
  if (n > 3000) el.classList.add('over');
}});
</script>
</body>
</html>
"""


def main() -> None:
    title, body = article_fragment()
    posts = feed_posts()
    if not posts:
        sys.exit("No ```text blocks found in post.md")
    OUT.write_text(
        PAGE.format(
            title=html.escape(title),
            title_html=html.escape(title),
            body=body,
            posts=posts_html(posts),
            posts_json=json.dumps(posts, ensure_ascii=False).replace("</", "<\\/"),
        ),
        encoding="utf-8",
    )
    print(f"Wrote {OUT.relative_to(ROOT.parent)}: {len(posts)} feed posts")


if __name__ == "__main__":
    main()
