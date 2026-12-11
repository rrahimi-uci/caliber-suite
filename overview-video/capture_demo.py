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
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FOOTAGE = ROOT / "footage"
VIEWPORT = {"width": 1280, "height": 720}  # the Aria clips
WIDE = {"width": 1440, "height": 810}  # the workflow, knowledge and gateway clips: more of the page, same 16:9
SCALE = 2  # device pixels per CSS pixel
FPS = 30
FAST = 8.0  # speed-up applied while waiting for the model
SNAPSHOTS = os.environ.get("CAPTURE_SNAPSHOTS")  # optional directory for a still at every mark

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
            {"format": "jpeg", "quality": 92, "maxWidth": self.page.viewport_size["width"] * SCALE,
             "maxHeight": self.page.viewport_size["height"] * SCALE, "everyNthFrame": 1},
        )
        self.t0 = time.time()
        await self.page.wait_for_timeout(300)
        return self

    def mark(self, label: str) -> None:
        self.marks[label] = time.time()
        if SNAPSHOTS:  # a still per mark, to review framing without scrubbing the clip
            asyncio.ensure_future(self.page.screenshot(path=str(Path(SNAPSHOTS) / f"{self.name}-{label}.png")))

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


# --------------------------------------------------------------------------- the refund story (seed_demo.py)

LAB09_TICKETS = ROOT.parent / "docs-site/cookbooks/09-workflow-debugger-self-healing-lab/assets/dataset/failing-inputs.jsonl"
KB_QUESTION = (
    "A customer was charged on 20 February 2026 and asked for a refund on 10 March. Are they inside the refund window?"
)


def ticket(ticket_id: str) -> str:
    for line in LAB09_TICKETS.read_text().splitlines():
        row = json.loads(line) if line.strip() else None
        if row and row["id"] == ticket_id:
            return row["input"]["payload"]
    raise KeyError(ticket_id)


async def api(page, base: str, path: str):
    r = await page.context.request.get(base.rsplit("/caliber", 1)[0] + "/ajax-api/2.0/mlflow/caliber" + path)
    if not r.ok:
        raise RuntimeError(f"GET {path}: {r.status}")
    return (await r.json()).get("data")


async def refund_intake(page, base: str) -> tuple[str, str, str]:
    """The seeded workflow's id and its version 1 and version 2 ids."""
    data = await api(page, base, "/workflows")
    items = data if isinstance(data, list) else data.get("items") or data.get("workflows") or []
    wf = next(w for w in items if w["name"] == "refund-intake")["workflow_id"]
    data = await api(page, base, f"/workflows/{wf}/versions")
    versions = data if isinstance(data, list) else data.get("items") or data.get("versions") or []
    by_number = {v["version_number"]: v["version_id"] for v in versions}
    return wf, by_number[1], by_number[2]


async def tidy(page) -> None:
    """Dismiss the simulated-provider notice (it says the workflow LLM is simulated; these clips use none) and
    collapse the sidebar so the page has room."""
    dismiss = page.get_by_role("button", name="Dismiss")
    if await dismiss.count():
        await dismiss.first.click()
    collapse = page.get_by_role("button", name="Collapse sidebar")
    if await collapse.count():
        await collapse.click()
    await page.wait_for_timeout(500)


async def into_view(page, locator, block: str = "center", settle: int = 900) -> None:
    await locator.evaluate(f"e => e.scrollIntoView({{behavior: 'smooth', block: '{block}'}})")
    await page.wait_for_timeout(settle)


async def select_node(page, node: str) -> None:
    await page.get_by_test_id(f"wf-node-{node}").click()
    await page.wait_for_timeout(700)


async def type_into(locator, text: str, cps: float = 220.0) -> None:
    await locator.click()
    await locator.press_sequentially(text, delay=1000 / cps)


async def run_ticket(page, rec, ticket_id: str) -> str:
    """Paste a ticket into the open Run Monitor, run it, and wait for the run to finish; returns its status."""
    box = page.get_by_test_id("run-input")
    await box.fill("")
    await type_into(box, ticket(ticket_id), cps=320)
    await page.wait_for_timeout(700)
    await page.get_by_test_id("run-execute").click()
    badge = page.get_by_test_id("run-status-badge")

    async def finished() -> bool:
        return await badge.count() > 0 and await badge.get_attribute("data-status") in ("completed", "failed")

    # Runs take a second or two: wait in real time so the queued → running → finished change is visible.
    start = time.time()
    while not await finished():
        if time.time() - start > 120:
            raise TimeoutError(f"run of {ticket_id} did not finish")
        await asyncio.sleep(0.25)
    return await badge.get_attribute("data-status")


async def fold_panels(page) -> None:
    """Fold the component palette and the inspector, so the canvas and the Run Monitor over it get the full width."""
    for name in ("Collapse Palette", "Collapse Inspector"):
        button = page.get_by_role("button", name=name)
        if await button.count():
            await button.first.click()
    await page.wait_for_timeout(1200)


async def open_editor(page, base: str, wf: str, version: str) -> None:
    await page.goto(f"{base}/workflows/{wf}/editor/{version}")
    await page.get_by_test_id("wf-node-lookup").wait_for()
    await tidy(page)
    await fold_panels(page)
    await page.wait_for_timeout(300)


async def clip_build(page, base: str) -> None:
    """Workflow Studio: the graph, the inspector on the HTTP and Python nodes, the palette, Validate."""
    wf, v1, _ = await refund_intake(page, base)
    await open_editor(page, base, wf, v1)  # palette and inspector folded: the canvas fits the graph to the full width
    await page.wait_for_timeout(300)
    async with Recorder(page, "build") as rec:
        rec.mark("graph")
        await page.wait_for_timeout(5000)
        await page.get_by_role("button", name=re.compile("Expand Inspector")).click()
        await page.wait_for_timeout(600)
        await select_node(page, "lookup")
        await into_view(page, page.get_by_test_id("inspector-api-url"))
        rec.mark("lookup")
        await page.wait_for_timeout(5000)
        await select_node(page, "decide")
        await into_view(page, page.get_by_test_id("inspector-python-code"), block="start")
        rec.mark("decide")
        await page.wait_for_timeout(5500)
        await page.get_by_role("button", name=re.compile("Expand Palette")).click()
        await page.wait_for_timeout(1200)
        rec.mark("palette")
        palette = await page.get_by_placeholder(re.compile(r"^Search components")).bounding_box()
        await page.mouse.move(palette["x"] + palette["width"] / 2, palette["y"] + 260)
        for _ in range(12):
            await page.mouse.wheel(0, 140)
            await page.wait_for_timeout(260)
        await page.wait_for_timeout(2500)
        await page.get_by_test_id("editor-validate").click()
        await page.get_by_test_id("editor-message").get_by_text("Valid.").wait_for(timeout=15000)
        rec.mark("valid")
        await page.wait_for_timeout(4500)
        rec.mark("readonly")
        await page.wait_for_timeout(4500)


async def newest_run(page, base: str, wf: str) -> dict:
    data = await api(page, base, f"/workflows/{wf}/runs")
    items = data if isinstance(data, list) else data.get("items") or data.get("runs") or []
    return items[0]


async def open_run(page, base: str, wf: str, run_id: str) -> None:
    """The run's own page (the Run Monitor's "Open link"): diagnostics, debugger and lineage at full width."""
    await page.goto(f"{base}/workflows/{wf}?tab=runs&run={run_id}")
    await page.get_by_test_id("run-recovery-section").wait_for()
    await tidy(page)
    await page.wait_for_timeout(800)


async def debugger_step(page, rec, step: str, before: str, after: str, hold: int = 2500) -> None:
    """Scroll to the execution debugger (mark ``before``), then open one step's detail (mark ``after``)."""
    debugger = page.get_by_test_id("workflow-run-debugger")
    await into_view(page, debugger, block="start")
    rec.mark(before)
    await page.wait_for_timeout(hold)
    await debugger.get_by_role("button", name=re.compile(rf"\b{step}\b")).first.click()
    await page.wait_for_timeout(900)
    await into_view(page, page.get_by_test_id("workflow-run-step-detail"), block="center")
    rec.mark(after)


async def clip_run(page, base: str) -> None:
    """A healthy ticket: Run Monitor and the result, then the run's page: the debugger's lookup step; then the
    trace in Observability."""
    wf, v1, _ = await refund_intake(page, base)
    await open_editor(page, base, wf, v1)
    async with Recorder(page, "run") as rec:
        await page.wait_for_timeout(800)
        await page.get_by_test_id("editor-run-monitor").click()
        await page.wait_for_timeout(1200)
        rec.mark("monitor")
        await run_ticket(page, rec, "F01")
        rec.mark("done")
        await page.wait_for_timeout(1500)
        await into_view(page, page.get_by_test_id("run-output"))
        rec.mark("output")
        await page.wait_for_timeout(4000)
        run = await newest_run(page, base, wf)
        await open_run(page, base, wf, run["workflow_run_id"])
        await debugger_step(page, rec, "lookup", "debugger", "lookup", hold=4000)
        await page.wait_for_timeout(6000)
        await page.goto(f"{base}/observability")
        await page.get_by_test_id("observability-trace-row").first.wait_for()
        await tidy(page)
        rec.mark("observability")
        await page.wait_for_timeout(1800)
        await page.get_by_test_id("observability-trace-row").first.click()
        await page.wait_for_timeout(1500)
        rec.mark("trace")
        await page.wait_for_timeout(4500)


async def clip_fail(page, base: str) -> None:
    """The account service answers 503: the run fails at decide. On the run's page: diagnostics, then the cause in
    the debugger, then a retry that fails the same way (the retry scene starts at the mark ``retry``)."""
    wf, v1, _ = await refund_intake(page, base)
    await open_editor(page, base, wf, v1)
    await page.get_by_test_id("editor-run-monitor").click()
    await page.wait_for_timeout(1000)
    async with Recorder(page, "fail") as rec:
        await page.wait_for_timeout(800)
        rec.mark("ticket")
        status = await run_ticket(page, rec, "F32")
        if status != "failed":
            raise RuntimeError(f"F32 on v1 should fail, it is {status}")
        rec.mark("failed")
        await page.wait_for_timeout(2500)
        first = (await newest_run(page, base, wf))["workflow_run_id"]
        await open_run(page, base, wf, first)
        await into_view(page, page.get_by_test_id("run-recovery-section"), block="start")
        rec.mark("diagnostics")
        await page.wait_for_timeout(6000)
        await debugger_step(page, rec, "lookup", "debugger", "cause")
        await page.wait_for_timeout(7000)
        # Retry: a new run of the same version and input, linked to the first.
        await into_view(page, page.get_by_test_id("run-retry"), block="center", settle=600)
        rec.mark("retry")
        await page.wait_for_timeout(1500)
        await page.get_by_test_id("run-retry").click()
        start = time.time()
        while True:
            newest = await newest_run(page, base, wf)
            if newest["workflow_run_id"] != first and newest["status"] in ("failed", "completed"):
                break
            if time.time() - start > 120:
                raise TimeoutError("retry did not finish")
            await asyncio.sleep(0.5)
        await page.wait_for_timeout(1500)
        await open_run(page, base, wf, newest["workflow_run_id"])
        await into_view(page, page.get_by_test_id("run-lineage-section"), block="start")
        rec.mark("lineage")
        await page.wait_for_timeout(6500)


async def clip_fix(page, base: str) -> None:
    """Compare v1 and v2, then the same ticket on v2: completed, manual review, upstream 503."""
    wf, v1, v2 = await refund_intake(page, base)
    await page.goto(f"{base}/workflows/{wf}?tab=versions")
    await page.get_by_test_id("versions-table").wait_for()
    await tidy(page)
    async with Recorder(page, "fix") as rec:
        await page.wait_for_timeout(1500)
        await into_view(page, page.get_by_test_id("version-diff-panel"), block="center")
        await page.get_by_test_id("version-diff-base").select_option(v1)
        await page.wait_for_timeout(700)
        await page.get_by_test_id("version-diff-other").select_option(v2)
        await page.wait_for_timeout(1800)
        await into_view(page, page.get_by_test_id("version-diff-panel"), block="start")
        rec.mark("compare")
        await page.wait_for_timeout(6500)
        await open_editor(page, base, wf, v2)
        await page.get_by_test_id("editor-run-monitor").click()
        await page.wait_for_timeout(1200)
        rec.mark("v2")
        status = await run_ticket(page, rec, "F32")
        if status != "completed":
            raise RuntimeError(f"F32 on v2 should complete, it is {status}")
        await page.wait_for_timeout(1200)
        await into_view(page, page.get_by_test_id("run-output"))
        rec.mark("fixed")
        await page.wait_for_timeout(7000)


async def open_kb(page, base: str) -> None:
    await page.goto(f"{base}/knowledge-bases")
    await page.get_by_text("Open workspace").first.wait_for()
    await tidy(page)


async def ask_kb(page, rec, mode_testid: str) -> None:
    box = page.get_by_placeholder("Ask a question about the selected documents…")
    await box.fill("")
    await type_into(box, KB_QUESTION, cps=55)
    await page.wait_for_timeout(600)
    await page.get_by_role("button", name="Ask", exact=True).click()
    await page.wait_for_timeout(800)
    await rec.wait_fast(lambda: _answered(page), timeout=180)


async def _answered(page) -> bool:
    return await page.get_by_role("button", name="Thinking…").count() == 0 and await page.get_by_text("Citations").count() > 0


async def clip_kb(page, base: str) -> None:
    """The knowledge base: its card, the build stages, then a hybrid query answered by Claude with citations."""
    await open_kb(page, base)
    async with Recorder(page, "kb") as rec:
        rec.mark("library")
        await page.wait_for_timeout(3000)
        await page.get_by_text("Open workspace").first.click()
        await page.get_by_test_id("kb-build-stepper").wait_for()
        await page.wait_for_timeout(1500)
        await into_view(page, page.get_by_test_id("kb-build-stepper"), block="center")
        rec.mark("stepper")
        await page.wait_for_timeout(5000)
        await page.get_by_role("button", name="Explore", exact=True).click()
        await page.wait_for_timeout(1200)
        await page.get_by_test_id("kb-explore-mode-hybrid").click()
        top_k = page.get_by_role("spinbutton").first
        await top_k.fill("4")
        await page.wait_for_timeout(600)
        rec.mark("question")
        await ask_kb(page, rec, "kb-explore-mode-hybrid")
        rec.mark("answer")
        await page.wait_for_timeout(1000)
        answer = page.get_by_text("Citations").first
        await into_view(page, answer, block="end", settle=1200)
        rec.mark("read")
        await page.wait_for_timeout(6000)
        await into_view(page, answer, block="center", settle=1200)
        rec.mark("citations")
        await page.wait_for_timeout(5500)


async def clip_graph(page, base: str) -> None:
    """The version's entity graph (one generic entity spans eight policies), then the same question in graph hybrid."""
    await open_kb(page, base)
    await page.get_by_text("Open workspace").first.click()
    await page.get_by_role("button", name="Explore", exact=True).click()
    await page.wait_for_timeout(1000)
    async with Recorder(page, "graph") as rec:
        await page.wait_for_timeout(600)
        await page.get_by_test_id("kb-explore-view-graph").click()
        await page.wait_for_timeout(2500)
        rec.mark("graph")
        await page.wait_for_timeout(3500)
        await page.mouse.move(900, 500)
        for _ in range(10):
            await page.mouse.wheel(0, 45)
            await page.wait_for_timeout(60)
        rec.mark("entity")
        await page.wait_for_timeout(6000)
        await page.get_by_test_id("kb-explore-view-ask").click()
        await page.wait_for_timeout(1000)
        await page.get_by_test_id("kb-explore-mode-graph_hybrid").click()
        await page.get_by_role("spinbutton").first.fill("4")
        await page.wait_for_timeout(600)
        rec.mark("question")
        await ask_kb(page, rec, "kb-explore-mode-graph_hybrid")
        rec.mark("answer")
        await page.wait_for_timeout(1000)
        citations = page.get_by_text("Citations").first
        await into_view(page, citations, block="end", settle=1200)
        rec.mark("read")
        await page.wait_for_timeout(5000)
        await into_view(page, citations, block="center", settle=1200)
        rec.mark("citations")
        await page.wait_for_timeout(5000)
        # The first retrieved chunk carries its graph boost and the entities that earned it.
        await into_view(page, page.get_by_text("Retrieved chunks").first, block="center", settle=1200)
        rec.mark("boost")
        await page.wait_for_timeout(5500)


async def clip_gateway(page, base: str) -> None:
    """The LLM Gateway page: endpoints, a price added for Claude Sonnet 5.5, then usage from the traces."""
    await page.goto(f"{base}/gateway")
    await page.get_by_test_id("gateway-status").wait_for()
    await tidy(page)
    async with Recorder(page, "gateway") as rec:
        rec.mark("endpoints")
        await page.wait_for_timeout(6500)
        await page.get_by_role("button", name="Pricing", exact=True).click()
        await page.get_by_test_id("gateway-pricing").wait_for()
        await page.wait_for_timeout(1500)
        rec.mark("pricing")
        await page.get_by_role("button", name="Add rate").click()
        form = page.get_by_test_id("pricing-form")
        await form.wait_for()
        fields = form.locator("input")  # Provider, Model, $/1K in, $/1K out
        await type_into(fields.nth(0), "anthropic", cps=24)
        await type_into(fields.nth(1), "claude-sonnet-5-5", cps=30)
        await type_into(fields.nth(2), "0.002", cps=12)
        await type_into(fields.nth(3), "0.01", cps=12)
        await page.wait_for_timeout(800)
        await form.get_by_role("button", name="Create").click()
        await page.get_by_test_id("pricing-row").filter(has_text="claude-sonnet-5-5").first.wait_for()
        await page.wait_for_timeout(1200)
        rec.mark("priced")
        await page.wait_for_timeout(3500)
        await page.get_by_role("button", name="Usage", exact=True).click()
        await page.get_by_test_id("gateway-usage").wait_for()
        await page.wait_for_timeout(1500)
        rec.mark("usage")
        await page.wait_for_timeout(6500)


WIDE_CLIPS = {"build", "run", "fail", "fix", "kb", "graph", "gateway"}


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
    "build": clip_build,
    "run": clip_run,
    "fail": clip_fail,
    "fix": clip_fix,
    "kb": clip_kb,
    "graph": clip_graph,
    "gateway": clip_gateway,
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
        pages = {}
        for name in (n.strip() for n in args.clips.split(",")):
            size = "wide" if name in WIDE_CLIPS else "aria"
            if size not in pages:
                ctx = await browser.new_context(viewport=WIDE if size == "wide" else VIEWPORT)
                pages[size] = await ctx.new_page()
                await login(pages[size], base, args.user, args.password)
            print(f"Recording {name}")
            await CLIPS[name](pages[size], base)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
