# CALIBER overview video

The narrated, captioned overview published at
[rrahimi-uci.github.io/caliber-suite/overview-video.html](https://rrahimi-uci.github.io/caliber-suite/overview-video.html).

| File | What it is |
| --- | --- |
| [`narration_script.md`](narration_script.md) | The narration, scene order, on-screen text, chapters, and the source for every claim. Start here. |
| [`scenes/`](scenes/) | The visuals: one HTML scene per `visual:` id. `engine.js` makes animations fire on spoken words, so editing the narration keeps picture and voice in sync. |
| [`capture_demo.py`](capture_demo.py) | Records the real-product footage from a running stack: the workflow build, run, failure, retry and fix; the knowledge base and GraphRAG; the LLM Gateway; Aria at each approval mode and the audit log. Each clip gets a `.json` sidecar of named marks. |
| [`seed_demo.py`](seed_demo.py) | Seeds a fresh stack, through the CALIBER SDK, with the story the footage shows: lab 06's eleven policies as the `support-policies` knowledge base, and lab 09's `refund-intake` workflow as version 1 and the patched version 2, with a few runs on each. |
| [`sdk_demo.py`](sdk_demo.py) | The SDK script shown on screen. It runs as shown against the seeded stack. |
| [`generate_video.py`](generate_video.py) | Speaks the script, renders every scene frame by frame, and writes the video, captions and chapters. |
| `output/caliber.mp4`, `.vtt`, `.srt`, `caliber-chapters.vtt`, `caliber-poster.jpg` | What the Pages workflow publishes. `caliber.srt` is for uploads such as LinkedIn. |
| `output/caliber-linkedin.mp4` | The same cut with captions burned in, for feeds that autoplay muted. It is not committed; render it locally. |

## Rebuild it

```bash
cd overview-video
python -m venv .venv && .venv/bin/python -m pip install -r requirements.txt
.venv/bin/playwright install chromium            # ffmpeg (with libass) must be on PATH
```

### 1. A disposable stack with the story in it

The footage needs a fresh stack with object storage, Aria on a real model, the lab 09 stand-in account service,
and an MLflow AI Gateway. Aria and knowledge-base answers ran on Claude (`ANTHROPIC_API_KEY`, and the Anthropic
fixes from PR #1249); the workflow itself is deterministic Python and HTTP nodes, so it needs no model.

```bash
# The account service the workflow's lookup node calls. A-9001 answers 503; that is the failure the video follows.
python3 ../docs-site/cookbooks/09-workflow-debugger-self-healing-lab/assets/upstream/account_service.py 8780 &

# An MLflow AI Gateway on 127.0.0.1:5002, from deploy/mlflow-gateway (PR #1249): render gateway.yaml with
# render_config.py, then serve it with `uvicorn mlflow.gateway.app:create_app_from_env --factory --port 5002`
# with MLFLOW_GATEWAY_CONFIG pointing at the rendered file and the provider keys in the environment.

# The stack. Self-approval lets the single admin publish version 2; use it only on a throwaway stack.
CALIBER_EGRESS_ALLOWED_HOSTS=127.0.0.1 CALIBER_GATEWAY_URI=http://127.0.0.1:5002 \
CALIBER_ASSISTANT_ENGINE=anthropic CALIBER_ASSISTANT_MODEL=claude-sonnet-5-5 \
CALIBER_ASSISTANT_REVIEWER_USER=aria-reviewer CALIBER_ASSISTANT_RELEASE_USER=aria-release \
CALIBER_ADMIN_USERS=admin CALIBER_APPROVER_USERS=admin,aria-reviewer CALIBER_OPERATOR_USERS=admin,aria-release \
CALIBER_APPROVAL_ALLOW_SELF_APPROVAL=true HF_HUB_OFFLINE=1 \
  ../scripts/cookbook-env.sh up video --flags aria --s3 --real-llm

source ../.tmp/cookbook-env/video/env.sh && export CALIBER_TOKEN=calpat_...   # an admin API token
PYTHONPATH=../sdk/caliber-sdk ../caliber/.venv/bin/python seed_demo.py
PYTHONPATH=../sdk/caliber-sdk ../caliber/.venv/bin/python sdk_demo.py        # what the SDK scene shows
```

### 2. Footage

```bash
.venv/bin/python capture_demo.py --base http://127.0.0.1:<port>/caliber   # the port cookbook-env.sh printed
# or a subset: --clips build,run,fail,fix,kb,graph,gateway,ask-first,approve-for-me,agent-review,full-autonomy,audit
```

The workflow and knowledge clips record at 1440×810, Aria at 1280×720, both at device scale 2. Model waits are
fast-forwarded and recorded in the sidecar, and the scene shows a "sped up" badge over them. The gateway clip adds
a pricing row, so record it on a stack that has none for `anthropic / claude-sonnet-5-5`. `CAPTURE_SNAPSHOTS=1` saves
a still at every mark for checking a take.

### 3. Render

```bash
.venv/bin/python generate_video.py --timeline                      # narration timings and cue checks, no render
.venv/bin/python generate_video.py --scenes problem,footage-fail --storyboard   # 12 stills per scene, tiled
.venv/bin/python generate_video.py --scenes problem,footage-fail   # render just these, with their narration
.venv/bin/python generate_video.py                                 # everything
```

`--storyboard` writes `output/build/review/storyboard_NN_<visual>.jpg`, the quickest way to review framing.

A scene whose footage has not been recorded renders as a striped "Footage not recorded yet" placeholder, so you can
review everything else first. The render needs network access for the voice (`edge-tts`) and the web fonts.

### How footage follows the narration

A footage `<img class="clip">` normally plays from `data-offset` to `data-until`. With
`data-sync='[[cue, mark], ...]'` it is pinned to the voice instead: each anchor pairs a spoken word (or seconds,
or `word#n` for its n-th occurrence) with a clip mark (`mark`, `mark+2`, `mark-1.5`). Between anchors the clip
plays at real time or faster, never slower, then holds its frame until the next anchor. The camera's `data-zoom`
keyframes take the same cue keys, or `@mark` for a moment in the clip. Keep each centre within `0.5/zoom` of the
frame's edges. `generate_video.py` checks every cue, sync key and zoom key against the narration before rendering.

## Rules the video keeps

- **Every claim is checked.** Each one is listed with its evidence at the end of `narration_script.md`, and comparisons
  cite the competitor's own documentation with the date it was checked.
- **The footage is real.** Every workflow run, retry, answer and Aria turn is real, and every status shown is what the
  product reported; the scripts that seed and record it are in this folder. Waits for the model are sped up and
  marked on screen. Anything that is not footage (the opening and closing story, the self-healing summary, the
  calibration table, the comparison) is drawn as a diagram, never dressed up as the product.
- **It is readable on a phone held sideways.** Scenes are designed at 1920×1080. Headlines and callouts are 36 px and
  up, body text 30 px and up; only code, file names and small labels go down to 28 px. Nothing that must be read sits
  below y = 940, where the burned-in captions go.
