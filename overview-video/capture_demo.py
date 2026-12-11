#!/usr/bin/env python3
"""Record the real-product footage for the overview video.

Drives the CALIBER web app with Playwright and records each clip with Chrome's screencast at twice the CSS
resolution (a 1280x720 viewport becomes 2560x1440 frames), so the video can zoom into the UI and stay sharp.
Waits for the model are kept but fast-forwarded, and the clip's sidecar JSON records where, so the video can
label them. Clips land in footage/<clip>.mp4 and are picked up by generate_video.py.

Needs a running stack with real model access and both Aria agent identities configured, for example:

    CALIBER_ASSISTANT_REVIEWER_USER=aria-reviewer CALIBER_ASSISTANT_RELEASE_USER=aria-release \\
    CALIBER_ADMIN_USERS=admin CALIBER_APPROVER_USERS=admin,aria-reviewer \\
    CALIBER_OPERATOR_USERS=admin,aria-release \\
    scripts/cookbook-env.sh up demo --flags aria --real-llm

    python capture_demo.py --base http://127.0.0.1:<port>/caliber             # every clip
    python capture_demo.py --base ... --clips ask-first,full-autonomy           # some clips

Nothing here is staged: every turn is a real model call and every status is what the product reports.
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FOOTAGE = ROOT / "footage"
VIEWPORT = {"width": 1280, "height": 720}
SCALE = 2  # device pixels per CSS pixel
FPS = 30
FAST = 8.0  # speed-up applied while waiting for the model

REQUEST = (
    "Build a tool called refund_eligibility. Input: order_date and request_date (ISO dates) and item_opened "
    "(bool). Unopened items are refundable within 30 days, opened items within 14 days. Return eligible (bool) "
    "and a short reason."
)


class Recorder:
    """Collects screencast frames with their timestamps and writes a constant-frame-rate clip."""

    def __init__(self, page, name: str):
        self.page = page
        self.name = name
        self.frames: list[tuple[float, bytes]] = []
        self.fast: list[list[float]] = []  # wall-clock [start, end] ranges to speed up
        self.marks: dict[str, float] = {}
        self.cdp = None

    async def __aenter__(self):
        self.cdp = await self.page.context.new_cdp_session(self.page)

        def on_frame(params):
            self.frames.append((params["metadata"]["timestamp"], base64.b64decode(params["data"])))
            asyncio.ensure_future(self.cdp.send("Page.screencastFrameAck", {"sessionId": params["sessionId"]}))

        self.cdp.on("Page.screencastFrame", on_frame)
        await self.cdp.send(
            "Page.startScreencast",
            {"format": "jpeg", "quality": 92, "maxWidth": VIEWPORT["width"] * SCALE,
             "maxHeight": VIEWPORT["height"] * SCALE, "everyNthFrame": 1},
        )
        self.t0 = time.time()
        await self.page.wait_for_timeout(300)
        return self

    def mark(self, label: str) -> None:
        self.marks[label] = time.time()

    async def wait_fast(self, condition, timeout: float = 240.0) -> None:
        """Wait for an async condition, fast-forwarding the wait in the clip."""
        start = time.time()
        while not await condition():
            if time.time() - start > timeout:
                raise TimeoutError(f"{self.name}: condition not met in {timeout:.0f} s")
            await asyncio.sleep(0.5)
        self.fast.append([start, time.time()])

    async def __aexit__(self, *exc):
        await self.page.wait_for_timeout(400)
        await self.cdp.send("Page.stopScreencast")
        if exc[0] is None:
            self.write()

    def _out_time(self, wall: float) -> float:
        """Map wall-clock time to clip time, shrinking fast-forwarded ranges."""
        t = wall - self.t0
        for s, e in self.fast:
            if wall > s:
                t -= (min(wall, e) - s) * (1 - 1 / FAST)
        return t

    def write(self) -> None:
        if not self.frames:
            sys.exit(f"{self.name}: no frames captured")
        FOOTAGE.mkdir(exist_ok=True)
        frames = sorted(self.frames, key=lambda f: f[0])
        times = [self._out_time(ts) for ts, _ in frames]
        end = self._out_time(time.time())
        out = FOOTAGE / f"{self.name}.mp4"
        proc = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(FPS), "-i", "-",
             "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", str(out)],
            stdin=subprocess.PIPE,
        )
        k = 0
        for n in range(int(end * FPS)):
            t = n / FPS
            while k + 1 < len(frames) and times[k + 1] <= t:
                k += 1
            proc.stdin.write(frames[k][1])
        proc.stdin.close()
        proc.wait()
        sidecar = {
            "fps": FPS,
            "fast_forward": [[round(self._out_time(s), 2), round(self._out_time(e), 2), FAST] for s, e in self.fast],
            "marks": {**{k: round(self._out_time(v), 2) for k, v in self.marks.items()}, "end": round(end, 2)},
            "duration": round(end, 2),
        }
        (FOOTAGE / f"{self.name}.json").write_text(json.dumps(sidecar, indent=2))
        print(f"  {out.relative_to(ROOT)}: {end:.1f} s, marks {sidecar['marks']}, fast {sidecar['fast_forward']}")


# --------------------------------------------------------------------------- helpers


async def login(page, base: str, user: str, password: str) -> None:
    await page.goto(f"{base}/login")
    await page.fill("input[autocomplete=username], input[name=username], input#username", user)
    await page.fill("input[type=password]", password)
    await page.keyboard.press("Enter")
    await page.wait_for_url(lambda u: "/login" not in u, timeout=15000)


async def open_aria(page, width: int = 640) -> None:
    panel = page.get_by_test_id("assistant-panel")
    try:  # the panel restores its open state after the page renders; clicking first would close it
        await panel.wait_for(timeout=4000)
    except Exception:
        await page.get_by_role("button", name="Ask Aria").click()
        await panel.wait_for()
    handle = await page.get_by_test_id("assistant-resize-handle").bounding_box()
    await page.mouse.move(handle["x"] + handle["width"] / 2, handle["y"] + 200)
    await page.mouse.down()
    await page.mouse.move(VIEWPORT["width"] - width, handle["y"] + 200, steps=12)
    await page.mouse.up()
    await page.wait_for_timeout(500)


async def new_conversation(page) -> None:
    await page.get_by_test_id("assistant-panel").get_by_role("button", name="New Chat").click()
    await page.wait_for_timeout(600)


async def set_approval(page, label: str) -> None:
    panel = page.get_by_test_id("assistant-panel")
    await panel.get_by_role("button", name="How should Aria's actions be approved?").click()
    await page.wait_for_timeout(500)
    await page.get_by_role("menuitemradio", name=label).click()
    await page.wait_for_timeout(600)


async def send(page, text: str, cps: float = 45.0) -> None:
    box = page.get_by_placeholder("Ask Aria for follow-up changes...")
    await box.click()
    await box.press_sequentially(text, delay=1000 / cps)
    await page.wait_for_timeout(400)
    await box.press("Enter")


def turn_done(page):
    async def check() -> bool:
        # While a turn runs the composer's placeholder invites a queued follow-up instead.
        return await page.get_by_placeholder("Type to queue a follow-up…").count() == 0

    return check


async def scroll_panel(page, pixels: int, steps: int = 30) -> None:
    box = await page.get_by_test_id("assistant-panel").bounding_box()
    await page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    for _ in range(steps):
        await page.mouse.wheel(0, pixels / steps)
        await page.wait_for_timeout(25)


# --------------------------------------------------------------------------- clips


async def clip_level(page, base: str, name: str, approval: str, *, type_request: bool) -> None:
    await page.goto(f"{base}/tools")
    await open_aria(page)
    await new_conversation(page)
    await set_approval(page, approval)
    async with Recorder(page, name) as rec:
        await page.wait_for_timeout(800)
        rec.mark("typing")
        await send(page, REQUEST, cps=60 if type_request else 400)
        rec.mark("sent")
        await page.wait_for_timeout(1500)
        await rec.wait_fast(turn_done(page))
        rec.mark("done")
        await page.wait_for_timeout(1500)
        # The drafts list: the draft's status badge and the gate buttons still left to a person.
        await page.get_by_test_id("assistant-panel").get_by_text("view details").click()
        await page.wait_for_timeout(1200)
        rec.mark("draft")
        await page.wait_for_timeout(2500)
        # Back up the transcript to Aria's step list (Drafted, Validated, Tested, Approved, Published).
        steps = page.get_by_test_id("assistant-panel").get_by_text("Drafted", exact=True).last
        await steps.evaluate("e => e.scrollIntoView({behavior: 'smooth', block: 'center'})")
        rec.mark("steps")
        await page.wait_for_timeout(4000)


async def clip_audit(page, base: str) -> None:
    """The audit log for Aria's drafts: the reviewer's decisions and the release identity's publish, each its own row."""
    await page.goto(f"{base}/audit-log")
    await page.get_by_test_id("audit-log-page").wait_for()
    close = page.get_by_test_id("assistant-panel").get_by_role("button", name="Close").first
    if await close.count():
        await close.click()
        await page.wait_for_timeout(600)
    async with Recorder(page, "audit") as rec:
        await page.wait_for_timeout(1200)
        await page.get_by_test_id("audit-filter-entity-type").press_sequentially("assistant_draft", delay=40)
        await page.wait_for_timeout(2500)
        rec.mark("filtered")
        await page.mouse.wheel(0, 300)
        await page.wait_for_timeout(5000)


async def clip_result_tool(page, base: str) -> None:
    """The published tool in the registry, then its detail page with its versions and test evidence."""
    await page.goto(f"{base}/tools")
    async with Recorder(page, "result-tool") as rec:
        await page.wait_for_timeout(1000)
        await page.get_by_placeholder("Search tools by name, description, status…").press_sequentially(TOOL_NAME, delay=40)
        await page.wait_for_timeout(1800)
        rec.mark("found")
        await page.get_by_role("button", name="Open").first.click()
        await page.wait_for_timeout(2500)
        rec.mark("detail")
        await page.wait_for_timeout(3500)


# --------------------------------------------------------------------------- prompt loop

PROMPT_NAME = "support-intake-classifier"
LAB01 = ROOT.parent / "docs-site" / "cookbooks" / "01-prompt-regression-lab" / "assets"


def _prompt_body(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    return (text.split("\n---\n", 1)[1] if text.startswith("---") else text).strip() + "\n"


async def seed_prompt_loop(page, base: str) -> None:
    """Make a real calibration candidate to review on camera.

    Registers Cookbook 01's friendlier prompt (the one that dropped the JSON-only rules) as v1 and makes it
    live, imports the lab's 44 labelled support messages, and starts a calibration run with the product's
    default gate. The optimizer, the judge and the gate all run on the real model; nothing is applied here.
    """
    api = base.rsplit("/caliber", 1)[0] + "/ajax-api/2.0/mlflow/caliber"
    req = page.context.request

    async def call(method: str, path: str, body=None):
        r = await req.fetch(f"{api}{path}", method=method, data=body)
        if not r.ok:
            raise RuntimeError(f"{method} {path}: {r.status} {(await r.text())[:300]}")
        return (await r.json()).get("data")

    await call("POST", "/prompts", {"name": PROMPT_NAME, "template": _prompt_body(LAB01 / "prompts/intake-classifier-weak.md"),
                                    "commit_message": "friendlier intake classifier"})
    await call("POST", f"/prompts/{PROMPT_NAME}/aliases/prod", {"version": 1})
    dataset = await call("POST", "/eval-datasets", {"name": "support-intake-golden", "owner": "admin",
                                                     "description": "44 labelled support messages (Cookbook 01)"})
    rows = [json.loads(line) for line in (LAB01 / "dataset/intake-classifier.jsonl").read_text().splitlines() if line.strip()]
    for row in rows:
        await call("POST", f"/eval-datasets/{dataset['dataset_id']}/examples",
                   {"input": row["input"], "expected": row["expected"], "tags": row.get("tags", [])})
    guidelines = json.loads((LAB01 / "calibration/guidelines.json").read_text())
    run = await call("POST", "/prompts/calibration/runs", {
        "agent_id": PROMPT_NAME, "eval_dataset_id": dataset["dataset_id"], "optimizer_type": "MetaPrompt",
        "scorers": [{"name": "Guidelines", "config": guidelines}], "prompt_alias": "prod",
    })
    job_id = run["job"]["job_id"]
    for _ in range(240):
        job = await call("GET", f"/jobs/{job_id}")
        if job["status"] in ("candidate_ready", "rejected", "failed"):
            print(f"  calibration {job_id}: {job['status']} {job.get('error_message') or ''}")
            return
        await asyncio.sleep(5)
    raise TimeoutError(f"calibration {job_id} did not finish")


async def open_prompt(page, base: str, name: str) -> None:
    await page.goto(f"{base}/prompts")
    await page.get_by_label("Search prompts").fill(name)
    await page.locator(f'[data-testid="prompt-card-{name}"]').first.get_by_role("button", name="Open").click()
    await page.get_by_test_id("version-panel").wait_for()


async def clip_prompt_loop(page, base: str) -> None:
    """Review the candidate's evidence and diff, Apply it, then roll back: every step a click."""
    await open_prompt(page, base, PROMPT_NAME)
    async with Recorder(page, "prompt-loop") as rec:
        await page.wait_for_timeout(1200)
        await page.get_by_role("button", name="Calibration", exact=True).click()
        await page.wait_for_timeout(1500)
        review = page.get_by_role("button", name="Review & apply").first
        await review.scroll_into_view_if_needed()
        await page.wait_for_timeout(1200)
        await review.click()
        await page.get_by_role("heading", name="Review candidate before applying").wait_for()
        rec.mark("review")
        await page.wait_for_timeout(3500)
        await page.get_by_test_id("calibration-prompt-diff").scroll_into_view_if_needed()
        await page.wait_for_timeout(3000)
        apply = page.get_by_role("button", name=re.compile("Apply candidate"))
        await apply.scroll_into_view_if_needed()
        await page.wait_for_timeout(1200)
        rec.mark("apply")
        await apply.click()
        await page.get_by_text(re.compile(r"Candidate applied\.")).wait_for(timeout=120000)
        await page.wait_for_timeout(2000)
        await page.get_by_role("button", name="Author", exact=True).click()
        await page.wait_for_timeout(2000)
        rec.mark("live")
        await page.get_by_test_id("version-row-2").get_by_test_id("version-rollback").click()
        await page.get_by_test_id("confirm-dialog").wait_for()
        await page.wait_for_timeout(1200)
        rec.mark("rollback")
        await page.get_by_test_id("confirm-dialog-confirm").click()
        await page.wait_for_timeout(2500)
        await page.goto(f"{base}/releases")
        await page.get_by_test_id("releases-timeline").wait_for()
        rec.mark("timeline")
        await page.get_by_test_id("releases-timeline").scroll_into_view_if_needed()
        await page.wait_for_timeout(4500)


TOOL_NAME = "refund_eligibility"

CLIPS = {
    "ask-first": lambda page, base: clip_level(page, base, "ask-first", "Ask first", type_request=True),
    "approve-for-me": lambda page, base: clip_level(page, base, "approve-for-me", "Approve for me", type_request=False),
    "agent-review": lambda page, base: clip_level(page, base, "agent-review", "Agent review", type_request=False),
    "full-autonomy": lambda page, base: clip_level(page, base, "full-autonomy", "Full autonomy", type_request=False),
    "audit": clip_audit,
    "result-tool": clip_result_tool,
    "seed-prompt-loop": seed_prompt_loop,
    "prompt-loop": clip_prompt_loop,
}


async def main() -> None:
    from playwright.async_api import async_playwright

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", required=True, help="CALIBER web app URL, e.g. http://127.0.0.1:5001/caliber")
    ap.add_argument("--user", default="admin")
    ap.add_argument("--password", default="admin")
    ap.add_argument("--clips", default=",".join(CLIPS))
    args = ap.parse_args()
    base = args.base.rstrip("/")
    async with async_playwright() as p:
        # Headless screencast frames ignore the context's device_scale_factor; forcing the scale on the
        # browser makes them device pixels (2560x1440 for a 1280x720 viewport).
        browser = await p.chromium.launch(args=[f"--force-device-scale-factor={SCALE}"])
        ctx = await browser.new_context(viewport=VIEWPORT)
        page = await ctx.new_page()
        await login(page, base, args.user, args.password)
        for name in args.clips.split(","):
            print(f"Recording {name}")
            await CLIPS[name.strip()](page, base)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
