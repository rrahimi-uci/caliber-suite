# CALIBER overview video

The narrated, captioned overview published at
[rrahimi-uci.github.io/caliber-suite/overview-video.html](https://rrahimi-uci.github.io/caliber-suite/overview-video.html).

| File | What it is |
| --- | --- |
| [`narration_script.md`](narration_script.md) | The narration, scene order, on-screen text, chapters, and the source for every claim. Start here. |
| [`scenes/`](scenes/) | The visuals: one HTML scene per `visual:` id. `engine.js` makes animations fire on spoken words, so editing the narration keeps picture and voice in sync. |
| [`capture_demo.py`](capture_demo.py) | Records the real-product footage (Aria at each approval mode, the audit log, the registry, the prompt loop) from a running stack. |
| [`generate_video.py`](generate_video.py) | Speaks the script, renders every scene frame by frame, and writes the video, captions and chapters. |
| `output/caliber.mp4`, `.vtt`, `.srt`, `caliber-chapters.vtt`, `caliber-poster.jpg` | What the Pages workflow publishes. `caliber.srt` is for uploads such as LinkedIn. |
| `output/caliber-linkedin.mp4` | The same cut with captions burned in, for feeds that autoplay muted. It is not committed; render it locally. |

## Rebuild it

```bash
cd overview-video
python -m venv .venv && .venv/bin/python -m pip install -r requirements.txt
.venv/bin/playwright install chromium            # ffmpeg (with libass) must be on PATH

# 1. Footage: a disposable, fresh stack with a real model and both of Aria's agent identities configured.
#    The published footage ran Aria on Claude (needs ANTHROPIC_API_KEY and the Anthropic fixes from PR #1249);
#    drop the two engine variables to use the default OpenAI engine instead.
CALIBER_ASSISTANT_ENGINE=anthropic CALIBER_ASSISTANT_MODEL=claude-sonnet-5-5 \
CALIBER_ASSISTANT_REVIEWER_USER=aria-reviewer CALIBER_ASSISTANT_RELEASE_USER=aria-release \
CALIBER_ADMIN_USERS=admin CALIBER_APPROVER_USERS=admin,aria-reviewer CALIBER_OPERATOR_USERS=admin,aria-release \
  ../scripts/cookbook-env.sh up demo --flags aria --real-llm
.venv/bin/python capture_demo.py --base http://127.0.0.1:<port>/caliber \
  --clips ask-first,approve-for-me,agent-review,full-autonomy,audit,result-tool   # the port cookbook-env.sh prints
# Optional: seed-prompt-loop,prompt-loop record a real calibration (OpenAI judge and optimizer). The current cut shows
# the prompt loop as a diagram instead, so these clips are not used.

# 2. Render. --timeline checks timings and cues without rendering; --scenes renders a few scenes for review.
.venv/bin/python generate_video.py --timeline
.venv/bin/python generate_video.py --scenes hook,architecture
.venv/bin/python generate_video.py
```

A scene whose footage has not been recorded renders as a striped "Footage not recorded yet" placeholder, so you can
review everything else first. The render needs network access for the voice (`edge-tts`) and the web fonts.

## Rules the video keeps

- **Every claim is checked.** Each one is listed with its evidence at the end of `narration_script.md`, and comparisons
  cite the competitor's own documentation with the date it was checked.
- **The footage is real.** Every Aria turn is a real model call, and every status shown is what the product reported.
  Waits for the model are sped up and marked on screen. Anything that is not footage (the prompt loop, the ladder,
  the architecture) is drawn as a diagram, never dressed up as the product.
- **It is readable on a phone.** Scenes are designed at 1920×1080 with no must-read text under 40 px. The bottom 190 px
  stay clear for captions.
