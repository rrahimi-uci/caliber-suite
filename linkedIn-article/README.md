# LinkedIn article: the book and CALIBER

Everything needed to publish one LinkedIn article and the posts around it: **"A book made the argument. CALIBER, its
open-source reference platform, has to prove it."** It connects *Building an Enterprise General Intelligence Platform* to CALIBER, shows what CALIBER
does today, compares it with LangSmith, Langfuse, Arize Phoenix and the cloud agent platforms, says what it does not do
yet, and lays out the roadmap release by release.

Nothing here is published. Publishing is a manual step, described below.

## What is in this folder

| File | What it is |
| --- | --- |
| [article.md](article.md) | The article, about 2,400 words. The source of truth for the text. |
| [article.html](article.html) | The publishing page: the article with both videos in place, buttons that copy the title, the article body and each feed post, and a download button for every image, video and captions file. Built from `article.md`, `post.md` and `src/page.html`. |
| [src/serve.py](src/serve.py) | Opens the publishing page through a local server, which Chrome needs before it will download files from it. |
| [post.md](post.md) | The feed posts: a launch post for the teaser video, a short version, five follow-ups, and the first comment with the links. |
| [claims.md](claims.md) | Each factual statement and the file that backs it, plus the claims left out on purpose. |
| [images/](images/) | Cover, six drawn figures, the book cover, and stills from the overview video. |
| [video/](video/) | A two-minute teaser video with captions, its script and its scenes. |

### Images

All drawn figures are 1920×1080 PNG, sized so the text stays readable in LinkedIn's article column and on a phone.

| File | Where it goes |
| --- | --- |
| `01-cover.png` | Article cover image. Also the image for the short feed post. |
| `02-one-week-five-failures.png` | After the five days. |
| `book-cover.png` | In "The book: three sentences". |
| `video-poster.jpg` | Thumbnail for the 12-minute overview, if you upload it (see Video). |
| `product-1-build-workflow.jpg` | "Build, run and inspect." |
| `product-2-diagnose-failure.jpg`, `product-3-compare-versions.jpg` | "Fail, and recover honestly." |
| `diagram-measure-retrieval.jpg` | "Choose retrieval by measurement." |
| `product-5-aria-autonomy.jpg` | "Let AI propose changes at a level you choose." |
| `07-how-it-compares.png` | "How it compares". |
| `04-the-week-in-code.png` | "The book's failures became executable scenarios." |
| `03-proposes-decides-proves.png` | End of "Where the book and the code meet". |
| `05-autonomy-ladder.png` | "Where this is going". |
| `06-road-ahead.png` | End of "The roadmap: what each release delivers". |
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

The article carries two videos, and `article.html` plays both where they go:

1. **The teaser**, under the cover image. Upload `video/caliber-book-teaser.mp4` with its `.srt` captions. If the
   upload dialog offers no captions field, use `video/caliber-book-teaser-captioned.mp4` instead. The preview plays
   the captioned cut.
2. **The 12-minute overview**, under its link in "CALIBER: the argument as running software". Upload
   `overview-video/output/caliber.mp4` (62 MB) with `overview-video/output/caliber.srt`, and `images/video-poster.jpg`
   as the thumbnail. The link to <https://rrahimi-uci.github.io/caliber-suite/overview-video.html> stays above it,
   for readers who want chapters.

The preview reads the overview from `../overview-video/output/`, so it plays only inside a checkout of this
repository. Its captions track loads in Safari, or over HTTP; Chrome does not load captions from a `file://` page.

## How to publish

LinkedIn's article editor takes headings, bold, quotes, lists, links, images and video. It does not take Markdown
or tables, which is why the tables in this article are images. Work from the publishing page:

```bash
python3 linkedIn-article/src/serve.py   # from the repository root; opens the page; Ctrl-C to stop
```

Opening `article.html` directly also works for reading and copying, but Chrome will not download files from a page
opened as a file, so the download buttons only open the file there. `serve.py` serves `linkedIn-article/` and
`overview-video/output/` on 127.0.0.1 and nothing else.

**The media**

1. In **Media to upload**, press **Download all**. That saves the cover, the 14 numbered images and videos, and
   both videos' captions to your Downloads folder. Thumbnails and the captioned teaser have their own buttons.

**The article**

2. On LinkedIn, choose **Write article**.
3. Upload `01-cover.png` as the cover. Or use the teaser as a cover video: the cover's upload dialog takes a video,
   with captions and a thumbnail.
4. **Copy title**, and paste it into the headline.
5. **Copy article**, click into the body, and paste. Headings, bold text, the quote, the lists and the links carry
   over.
6. The paste has a bold line wherever an image or a video goes, numbered like the downloads, for example
   `▶ MEDIA 2 OF 14 · IMAGE · 02-one-week-five-failures.png · alt text: …`. For each video it names the captions
   and thumbnail files too. Click on each line, add the named file with the editor's **Media** button (paste the alt
   text into the image's alt text), then delete the line.
7. Preview on desktop and on a phone, then publish, and copy the article's URL.

**The feed posts** (the "Feed posts" section at the bottom of the page)

8. **Copy post** on the launch post, paste it into a new LinkedIn post, attach `video/caliber-book-teaser.mp4`
   with its `.srt` captions, and post it.
9. **Copy post** on the first comment, replace its first line with the article's URL, and post it as a comment.
10. The five follow-ups are for the days after. Each one has download buttons for its image and shows its
    character count.

## Before you publish

- [ ] Re-check the rows marked **moves** in [claims.md](claims.md). The article says the Beta gate is on "hold" and
      that the autonomy levels are not built. If either has changed, change the text and figures 5 and 6. The
      comparison is dated December 2026; re-read the competitive analysis's LangSmith, Langfuse and Phoenix sections
      before publishing.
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

# article.html, from article.md, post.md and src/page.html (needs pandoc). serve.py runs this too.
python3 linkedIn-article/src/build_html.py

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
