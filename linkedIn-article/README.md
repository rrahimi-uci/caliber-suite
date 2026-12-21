# LinkedIn article: the book and CALIBER

Everything needed to publish one LinkedIn article and the posts around it: **"A book made the argument. CALIBER has
to prove it."** It connects *Building an Enterprise General Intelligence Platform* to CALIBER, shows what CALIBER
does today, says what it does not do yet, and describes where it is going.

Nothing here is published. Publishing is a manual step, described below.

## What is in this folder

| File | What it is |
| --- | --- |
| [article.md](article.md) | The article, about 1,700 words. The source of truth for the text. |
| [article.html](article.html) | The same article as a web page. Open it in a browser to copy formatted text into LinkedIn. |
| [post.md](post.md) | The feed posts: a launch post for the teaser video, a short version, three follow-ups, and the first comment with the links. |
| [claims.md](claims.md) | Each factual statement and the file that backs it, plus the claims left out on purpose. |
| [images/](images/) | Cover, five drawn figures, the book cover, and stills from the overview video. |
| [video/](video/) | A two-minute teaser video with captions, its script and its scenes. |

### Images

All drawn figures are 1920×1080 PNG, sized so the text stays readable in LinkedIn's article column and on a phone.

| File | Where it goes |
| --- | --- |
| `01-cover.png` | Article cover image. Also the image for the short feed post. |
| `02-one-week-five-failures.png` | After the five days. |
| `book-cover.png` | In "The book: three sentences". |
| `video-poster.jpg` | Under the link to the 12-minute overview. |
| `product-1-build-workflow.jpg` | "Build, run and inspect." |
| `product-2-diagnose-failure.jpg`, `product-3-compare-versions.jpg` | "Fail, and recover honestly." |
| `diagram-measure-retrieval.jpg` | "Choose retrieval by measurement." |
| `product-5-aria-autonomy.jpg` | "Let AI propose changes at a level you choose." |
| `04-the-week-in-code.png` | "The book's failures became executable scenarios." |
| `03-proposes-decides-proves.png` | End of "Where the book and the code meet". |
| `05-autonomy-ladder.png` | "Where this is going". |
| `06-road-ahead.png` | Before the last paragraph of that section. |
| `product-4-cited-answer.jpg`, `product-6-audit-log.jpg`, `diagram-self-healing.jpg`, `diagram-frameworks.jpg` | Not used in the article. Spares for comments and follow-up posts. |

The stills are frames of the published overview video, so they show the real product as recorded.

### Video

| File | Use |
| --- | --- |
| `video/caliber-book-teaser.mp4` | 1 min 58 s, 1920×1080, about 10 MB. Upload with the launch post. |
| `video/caliber-book-teaser.srt` | Captions to upload with it. `.vtt` is the same text for web players. |
| `video/caliber-book-teaser-captioned.mp4` | The same video with captions burned in, for when the caption upload is not offered. |
| `video/caliber-book-teaser-poster.jpg` | Thumbnail. |
| `video/teaser_script.md`, `video/scenes/teaser.html` | Narration and scenes. Edit these, then render again. |

The teaser uses the overview video's pipeline, voice and look. Two of its scenes are recordings of the real product
(a failed run in the debugger, and Aria at full autonomy with the audit log). The rest is drawn.

The article itself links to the 12-minute overview at
<https://rrahimi-uci.github.io/caliber-suite/overview-video.html>.

## How to publish

LinkedIn's article editor takes headings, bold, quotes, lists, links and images. It does not take Markdown or
tables, which is why the tables in this article are images.

1. On LinkedIn, choose **Write article**.
2. Upload `images/01-cover.png` as the cover. Paste the title: `A book made the argument. CALIBER has to prove it.`
3. Open [article.html](article.html) in a browser. Select from the italic line under the title to the end, copy,
   and paste into the editor. Headings, bold text, the quote, the lists and the links carry over.
4. Images do not carry over. Add each one at its place with the editor's image button, in the order of the table
   above. `article.html` shows where each one sits.
5. The overview video: the editor embeds a video from a link only for hosts it recognises, such as YouTube. The
   overview lives on GitHub Pages, so it stays a link with the poster image under it. To get a player inside the
   article, upload `overview-video/output/caliber.mp4` to YouTube and paste that link on its own line instead.
6. Preview on desktop and on a phone, then publish.
7. Post the launch post from [post.md](post.md) with the teaser video uploaded as a file, and add the first comment
   with the links, including the new article's URL.

## Before you publish

- [ ] Re-check the rows marked **moves** in [claims.md](claims.md). The article says the Beta gate is on "hold" and
      that the autonomy levels are not built. If either has changed, change the text and figures 5 and 6.
- [ ] Watch the teaser once with sound. The voice is synthetic, and it was checked by its captions and timing, not
      by ear.
- [ ] The article is written in your first person and states your background from the book's preface. Edit anything
      that does not sound like you.
- [ ] Decide whether the article needs a line that the views are your own.

## Rebuild

Run from the repository root. The overview video's virtualenv already has Playwright and `edge-tts`; rendering
needs network access for the web fonts and the voice.

```bash
# The six drawn figures, from images/src/figures.html
overview-video/.venv/bin/python linkedIn-article/images/src/render_figures.py            # all
overview-video/.venv/bin/python linkedIn-article/images/src/render_figures.py ladder road  # some

# article.html, from article.md (needs pandoc)
pandoc linkedIn-article/article.md -f gfm -t html5 -s \
  --metadata pagetitle="A book made the argument. CALIBER has to prove it." \
  -H linkedIn-article/src/preview-style.html -o linkedIn-article/article.html

# The teaser (needs ffmpeg with libass)
overview-video/.venv/bin/python linkedIn-article/video/render_teaser.py --timeline     # timings and cue checks
overview-video/.venv/bin/python linkedIn-article/video/render_teaser.py --storyboard   # 12 stills per scene
overview-video/.venv/bin/python linkedIn-article/video/render_teaser.py                # the video
```

The teaser's two product scenes read `overview-video/footage/`, which is not committed. Without that footage those
scenes render as a placeholder, so record it first as [overview-video/README.md](../overview-video/README.md)
describes. The product stills in `images/` were cut from `overview-video/output/caliber.mp4` with `ffmpeg -ss`.

## Related

[paper/linkedin-caliber/](../paper/linkedin-caliber/) holds an earlier LinkedIn article, written from the technical
report. That one argues for governed assets. This one is about the book, the reference implementation and the road
ahead, and the two do not share text or figures.
