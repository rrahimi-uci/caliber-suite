#!/usr/bin/env python3
"""Render the CALIBER overview video from narration_script.md.

Pipeline:
    1. Parse narration_script.md: one scene per "## Scene N — Title · Ns" heading, its blockquote narration and
       its "<!-- visual: <id> -->" scene in scenes/scenes.html.
    2. edge-tts speaks each scene and reports a timestamp for every word. Words are mapped back to the script's
       own spelling, so captions read "MLflow" even where the voice is fed "em-el-flow".
    3. Footage clips recorded by capture_demo.py (footage/<clip>.mp4 plus its .json marks) are split into
       numbered frames.
    4. Playwright opens scenes.html?scene=<id>, hands it the scene's word timings, and for every output frame
       calls window.__seek(t) and takes a screenshot. Visual cues fire on spoken words, so picture and voice
       stay in sync however the narration is edited. Rendering is deterministic: no wall-clock time is used.
    5. ffmpeg encodes each scene, concatenates them, mixes the narration at -16 LUFS and writes captions.

Outputs (in output/):
    caliber.mp4            the site cut, clean picture; captions come from caliber.vtt
    caliber.vtt / .srt     captions with the script's spelling
    caliber-chapters.vtt   chapter list for the site player, from the script's "chapter:" comments
    caliber-linkedin.mp4   the same video with captions burned in, for feeds that autoplay muted
    caliber-poster.jpg     poster frame for the site's player
    build/                 intermediate files (audio, per-scene video, frames); safe to delete

Usage:
    python generate_video.py                       # everything
    python generate_video.py --scenes hook,intro   # quick review: render only these, with their narration
    python generate_video.py --timeline            # synthesize narration and print the timeline only
    python generate_video.py --voice <name> --rate +5%

Prerequisites: pip install -r requirements.txt; playwright install chromium; ffmpeg (with libass) on PATH.
The scene pages load the Inter and JetBrains Mono web fonts, so rendering needs network access.
"""

from __future__ import annotations

import argparse
import asyncio
import functools
import hashlib
import http.server
import json
import math
import re
import shutil
import subprocess
import sys
import threading
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCRIPT = ROOT / "narration_script.md"
SCENES_HTML = ROOT / "scenes" / "scenes.html"
FOOTAGE_DIR = ROOT / "footage"
OUTPUT = ROOT / "output"
BUILD = OUTPUT / "build"

WIDTH, HEIGHT = 1920, 1080
DEFAULT_VOICE = "en-US-AndrewMultilingualNeural"
LEAD_IN = 0.35  # silence before each scene's narration
TAIL = 0.85  # silence after it, while the scene settles
FADE = 0.3  # fade through the background colour at each scene boundary
LOUDNESS = {"I": -16.0, "TP": -1.5, "LRA": 11.0}

# Terms the voice gets wrong, respelled for synthesis only. Captions and visual cues keep the script's spelling.
PRONUNCIATIONS = {
    "CALIBER": "Caliber",
    "MLflow": "em-el-flow",
    "DSPy": "dee-es-pie",
    "GEPA": "G E P A",
    "./start.sh": "start dot S H",
    "MinIO": "min-eye-oh",
    "S3": "S 3",
    "RBAC": "ar-back",
    "MCP": "M C P",
    "API": "A P I",
}
_PRONUNCIATION_RE = re.compile(
    r"(?<![A-Za-z0-9])("
    + "|".join(re.escape(t) for t in sorted(PRONUNCIATIONS, key=len, reverse=True))
    + r")(?![A-Za-z0-9])"
)


def speakable(text: str) -> str:
    return _PRONUNCIATION_RE.sub(lambda m: PRONUNCIATIONS[m.group(1)], text)


def norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


# --------------------------------------------------------------------------- script


@dataclass
class Scene:
    number: int
    title: str
    estimate: int
    narration: str
    visual: str
    chapter: str | None = None
    hold: float = 0.0  # extra seconds the picture stays up after the narration, so it can be read
    words: list[dict] = field(default_factory=list)  # {"text", "start", "end"}, seconds from narration start
    audio: Path | None = None
    speech: float = 0.0  # seconds of narration audio
    start: float = 0.0  # seconds into the whole video
    frames: int = 0

    @property
    def duration(self) -> float:
        return self.frames / FPS


FPS = 30


def parse_script(path: Path = SCRIPT) -> list[Scene]:
    text = path.read_text(encoding="utf-8")
    heads = list(re.finditer(r"^## Scene (\d+) — (.+?) · (\d+) s\s*$", text, re.M))
    scenes = []
    for i, m in enumerate(heads):
        body = text[m.end() : heads[i + 1].start() if i + 1 < len(heads) else len(text)]
        body = body.split("\n## ", 1)[0]
        quote = " ".join(ln[1:].strip() for ln in body.splitlines() if ln.startswith(">"))
        visual = re.search(r"<!--\s*visual:\s*([\w-]+)\s*-->", body)
        if not quote or not visual:
            sys.exit(f"Scene {m.group(1)} needs a blockquote narration and a <!-- visual: id --> comment")
        chapter = re.search(r"<!--\s*chapter:\s*(.+?)\s*-->", body)
        hold = re.search(r"<!--\s*hold:\s*([\d.]+)\s*-->", body)
        scenes.append(
            Scene(int(m.group(1)), m.group(2).strip(), int(m.group(3)), quote, visual.group(1),
                  chapter.group(1) if chapter else None, float(hold.group(1)) if hold else 0.0)
        )
    if not scenes:
        sys.exit(f"No scenes found in {path}")
    return scenes


# --------------------------------------------------------------------------- narration


def align(narration: str, events: list[tuple[float, float, str]]) -> list[dict]:
    """Give each word of the script the time of the spoken word(s) it became.

    edge-tts reports boundaries for the respelled text it was given and drops punctuation, so a script word may
    span several events ("./start.sh" is spoken as "start", "dot", "S", "H") and a dash spans none.
    """
    words: list[dict] = []
    i = 0
    for token in narration.split():
        target = norm(speakable(token))
        if not target:  # punctuation only, e.g. an em dash: shown in captions, never spoken
            t = words[-1]["end"] if words else 0.0
            words.append({"text": token, "start": t, "end": t})
            continue
        if i >= len(events):
            sys.exit(f"Narration and speech drifted apart at {token!r}")
        start, end, heard = events[i][0], events[i][1], norm(events[i][2])
        i += 1
        while len(heard) < len(target) and i < len(events):
            heard += norm(events[i][2])
            end = events[i][1]
            i += 1
        if heard != target:
            print(f"  ! word timing approximate at {token!r} (heard {heard!r})")
        words.append({"text": token, "start": start, "end": end})
    return words


async def synthesize(scene: Scene, voice: str, rate: str) -> None:
    import edge_tts

    out = BUILD / "audio"
    out.mkdir(parents=True, exist_ok=True)
    spoken = speakable(scene.narration)
    key = hashlib.sha256(f"{voice}|{rate}|{spoken}".encode()).hexdigest()[:16]
    mp3, meta = out / f"scene_{scene.number:02d}.mp3", out / f"scene_{scene.number:02d}.json"
    if mp3.exists() and meta.exists() and json.loads(meta.read_text()).get("key") == key:
        events = [tuple(e) for e in json.loads(meta.read_text())["events"]]
    else:
        events, audio = [], bytearray()
        for attempt in range(4):
            try:
                communicate = edge_tts.Communicate(spoken, voice, rate=rate, boundary="WordBoundary")
                async for chunk in communicate.stream():
                    if chunk["type"] == "audio":
                        audio += chunk["data"]
                    elif chunk["type"] == "WordBoundary":
                        s = chunk["offset"] / 1e7
                        events.append((s, s + chunk["duration"] / 1e7, chunk["text"]))
                break
            except Exception as exc:  # the service drops connections now and then
                if attempt == 3:
                    raise
                print(f"  edge-tts retry after: {exc}")
                events, audio = [], bytearray()
                await asyncio.sleep(2 + attempt * 3)
        mp3.write_bytes(bytes(audio))
        meta.write_text(json.dumps({"key": key, "events": events}))
    scene.audio = mp3
    scene.speech = probe_duration(mp3)
    scene.words = align(scene.narration, events)


def probe_duration(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(out.stdout.strip())


def plan_timeline(scenes: list[Scene]) -> float:
    t = 0.0
    for s in scenes:
        s.start = t
        s.frames = math.ceil((LEAD_IN + s.speech + TAIL + s.hold) * FPS)
        t += s.duration
    return t


def scene_cues(scene: Scene) -> list[dict]:
    """Word timings relative to the start of the scene's picture."""
    return [{"text": w["text"], "start": w["start"] + LEAD_IN, "end": w["end"] + LEAD_IN} for w in scene.words]


# --------------------------------------------------------------------------- captions

MAX_LINE = 40  # characters per caption line; two lines at most


def caption_cues(scenes: list[Scene]) -> list[tuple[float, float, str]]:
    cues: list[tuple[float, float, str]] = []
    for scene in scenes:
        words = [w for w in scene_cues(scene)]
        group: list[dict] = []

        def flush():
            if group:
                cues.append((scene.start + group[0]["start"], scene.start + group[-1]["end"], " ".join(w["text"] for w in group)))
                group.clear()

        for k, w in enumerate(words):
            text = " ".join(x["text"] for x in group + [w])
            if group and len(text) > 2 * MAX_LINE:
                # Too long for two lines: break after the last clause in the group, if any, not mid-phrase.
                cut = max((i for i, x in enumerate(group[:-1]) if x["text"][-1] in ",;:"), default=None)
                if cut is not None and cut >= 2:
                    rest = group[cut + 1 :]
                    del group[cut + 1 :]
                    flush()
                    group.extend(rest)
                else:
                    flush()
            group.append(w)
            current = " ".join(x["text"] for x in group)
            nxt = words[k + 1] if k + 1 < len(words) else None
            sentence_end = w["text"][-1] in ".?!"
            clause_end = w["text"][-1] in ",:;"
            pause = nxt is not None and nxt["start"] - w["end"] > 0.5
            if sentence_end or pause or (clause_end and len(current) > MAX_LINE):
                flush()
        flush()
    # Hold each caption until the next starts (within a short gap), so text does not flicker off between phrases.
    held = []
    for i, (s, e, text) in enumerate(cues):
        nxt = cues[i + 1][0] if i + 1 < len(cues) else e + 1.0
        end = nxt if nxt - e < 0.8 else e + 0.5
        held.append((s, max(end, s + 0.9), text))
    return held


def wrap(text: str) -> list[str]:
    if len(text) <= MAX_LINE:
        return [text]
    words = text.split()
    best, best_cost = [text], math.inf
    for k in range(1, len(words)):
        a, b = " ".join(words[:k]), " ".join(words[k:])
        cost = abs(len(a) - len(b)) + (1000 if max(len(a), len(b)) > MAX_LINE + 6 else 0)
        if cost < best_cost:
            best, best_cost = [a, b], cost
    return best


def ass_text(text: str) -> str:
    return r"\N".join(wrap(text))


def stamp(t: float, sep: str) -> str:
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{ms:03d}"


def write_chapters(scenes: list[Scene], total: float, path: Path) -> None:
    starts = [(s.start, s.chapter) for s in scenes if s.chapter]
    lines = ["WEBVTT", ""]
    for i, (start, title) in enumerate(starts):
        end = starts[i + 1][0] if i + 1 < len(starts) else total
        lines += [f"{stamp(start, '.')} --> {stamp(end, '.')}", title, ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def write_captions(cues: list[tuple[float, float, str]], stem: Path) -> None:
    srt, vtt = [], ["WEBVTT", ""]
    for i, (s, e, text) in enumerate(cues, 1):
        lines = "\n".join(wrap(text))
        srt += [str(i), f"{stamp(s, ',')} --> {stamp(e, ',')}", lines, ""]
        vtt += [f"{stamp(s, '.')} --> {stamp(e, '.')} line:88% position:50% align:center", lines, ""]
    stem.with_suffix(".srt").write_text("\n".join(srt), encoding="utf-8")
    stem.with_suffix(".vtt").write_text("\n".join(vtt), encoding="utf-8")

    def ass_time(t: float) -> str:
        cs = int(round(t * 100))
        h, cs = divmod(cs, 360000)
        m, cs = divmod(cs, 6000)
        s, cs = divmod(cs, 100)
        return f"{h}:{m:02d}:{s:02d}.{cs:02d}"

    # Burned-in style: large bold white text on a dark box inside the bottom band the scenes keep clear. With
    # BorderStyle 3, libass draws the box in OutlineColour (alpha 38 = mostly opaque) padded by Outline.
    ass = [
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {WIDTH}",
        f"PlayResY: {HEIGHT}",
        "WrapStyle: 2",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
        "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
        "MarginR, MarginV, Encoding",
        "Style: Cap,Helvetica Neue,62,&H00FFFFFF,&H00FFFFFF,&H38140A12,&H38140A12,1,0,0,0,100,100,0,0,3,16,0,2,120,120,30,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for s, e, text in cues:
        ass.append(f"Dialogue: 0,{ass_time(s)},{ass_time(e)},Cap,,0,0,0,,{ass_text(text)}")
    stem.with_suffix(".ass").write_text("\n".join(ass) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------- footage


def extract_footage(clips: set[str]) -> None:
    """Split each recorded clip into numbered frames at its native (2x) resolution, with its marks."""
    for clip in sorted(clips):
        src = next((p for p in (FOOTAGE_DIR / f"{clip}.mp4", FOOTAGE_DIR / f"{clip}.webm") if p.exists()), None)
        dest = BUILD / "frames" / clip
        meta = dest / "meta.json"
        if src is None:
            print(f"  ! footage/{clip}.mp4 not recorded yet; its scene shows a placeholder")
            continue
        sidecar_path = src.with_suffix(".json")
        sidecar = json.loads(sidecar_path.read_text()) if sidecar_path.exists() else {}
        stamp_ = [src.stat().st_mtime, sidecar_path.stat().st_mtime if sidecar_path.exists() else 0]
        if meta.exists() and json.loads(meta.read_text()).get("stamp") == stamp_:
            continue
        shutil.rmtree(dest, ignore_errors=True)
        dest.mkdir(parents=True)
        subprocess.run(
            ["ffmpeg", "-v", "error", "-i", str(src), "-vf", f"fps={FPS}", "-q:v", "2", str(dest / "%05d.jpg")],
            check=True,
        )
        count = len(list(dest.glob("*.jpg")))
        meta.write_text(json.dumps({
            "fps": FPS, "count": count, "stamp": stamp_,
            "marks": sidecar.get("marks", {}), "fast_forward": sidecar.get("fast_forward", []),
        }))
        print(f"  footage {clip}: {count} frames")


def clips_used(visuals: set[str]) -> set[str]:
    html = SCENES_HTML.read_text(encoding="utf-8")
    clips = set()
    for m in re.finditer(r'<section class="scene" id="([\w-]+)"(.*?)</section>', html, re.S):
        if m.group(1) in visuals:
            clips |= set(re.findall(r'<img[^>]*data-clip="([\w-]+)"', m.group(2)))
    return clips


# --------------------------------------------------------------------------- checks


def _js_norm(text: str) -> str:
    return re.sub(r"[^a-z0-9%\-]", "", text.lower())  # mirrors norm() in scenes/engine.js


def check_cues(scenes: list[Scene]) -> list[str]:
    """Every cue word a scene waits for must be spoken in that scene, or the element never appears."""
    html = SCENES_HTML.read_text(encoding="utf-8")
    sections = dict(re.findall(r'<section class="scene" id="([\w-]+)"(.*?)</section>', html, re.S))
    problems = []
    for scene in scenes:
        body = sections.get(scene.visual)
        if body is None:
            problems.append(f"Scene {scene.number}: scenes.html has no scene {scene.visual!r}")
            continue
        spoken = [_js_norm(w["text"]) for w in scene.words]
        cues = []
        for tag in re.findall(r"<[^>]+>", body):
            for attr, nth in (("data-cue", "data-cue-n"), ("data-out-cue", "data-out-cue-n")):
                m = re.search(rf'\s{attr}="([^"]+)"', tag)
                if m:
                    n = re.search(rf'\s{nth}="(\d+)"', tag)
                    cues.append((m.group(1), int(n.group(1)) if n else 1))
            z = re.search(r"data-zoom='([^']+)'", tag)
            if z:
                # "@mark" keyframes follow a clip mark, not a spoken word.
                for f in json.loads(z.group(1)):
                    if isinstance(f[0], str) and not f[0].startswith("@") and not re.fullmatch(r"-?[0-9.]+", f[0]):
                        word, _, nth = f[0].partition("#")
                        cues.append((word, int(nth or 1)))
            sync = re.search(r"data-sync='([^']+)'", tag)
            if sync:
                # Footage anchors: a spoken word ("word" or "word#2") paired with a clip mark.
                for key, _mark in json.loads(sync.group(1)):
                    if isinstance(key, str) and not re.fullmatch(r"-?[0-9.]+", key):
                        word, _, nth = key.partition("#")
                        cues.append((word, int(nth or 1)))
        for cue, n in cues:
            want = _js_norm(cue)
            hits = [w for w in spoken if w == want or w.startswith(want)]
            if len(hits) < n:
                problems.append(f"Scene {scene.number} ({scene.visual}): cue {cue!r} #{n} is never spoken")
    return problems


# --------------------------------------------------------------------------- rendering


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):  # noqa: D401 - silence per-request logging
        pass


def serve(directory: Path) -> tuple[http.server.ThreadingHTTPServer, str]:
    handler = functools.partial(_QuietHandler, directory=str(directory))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}"


async def open_scene(browser, base: str, scene: Scene, total: float, progress: bool, messages: list[str]):
    """A page showing one scene, with its narration timings loaded and its footage ready to seek."""
    page = await browser.new_page(viewport={"width": WIDTH, "height": HEIGHT}, device_scale_factor=1)
    page.on("console", lambda m: messages.append(m.text) if m.type in ("warning", "error") else None)
    await page.goto(f"{base}/scenes/scenes.html?scene={scene.visual}", wait_until="networkidle")
    if not await page.evaluate(f"!!document.getElementById({json.dumps(scene.visual)})"):
        sys.exit(f"scenes.html has no scene with id {scene.visual!r} (Scene {scene.number})")
    await page.evaluate(
        """([words, duration, start, total, fade, progress]) => {
            window.__setCues(words, duration);
            window.__fadeIn = fade; window.__fadeOut = fade;
            window.__progress = progress ? (t) => (start + t) / total : null;
            if (!progress) document.querySelector('.progress').style.display = 'none';
        }""",
        [scene_cues(scene), scene.duration, scene.start, total, FADE, progress],
    )
    await page.evaluate("window.__ready()")
    return page


async def render_scene(browser, base: str, scene: Scene, total: float, out: Path, progress: bool) -> None:
    messages: list[str] = []
    page = await open_scene(browser, base, scene, total, progress, messages)
    proc = await asyncio.create_subprocess_exec(
        "ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-tune", "stillimage", str(out),
        stdin=asyncio.subprocess.PIPE,
    )
    for n in range(scene.frames):
        await page.evaluate("t => window.__seek(t)", n / FPS)
        proc.stdin.write(await page.screenshot(type="jpeg", quality=95))
        await proc.stdin.drain()
    proc.stdin.close()
    if await proc.wait():
        sys.exit(f"ffmpeg failed encoding scene {scene.number}")
    await page.close()
    for msg in sorted(set(messages)):
        print(f"  scene {scene.number} ({scene.visual}): {msg}")


async def render_all(scenes: list[Scene], total: float, progress: bool, workers: int = 3) -> list[Path]:
    from playwright.async_api import async_playwright

    out_dir = BUILD / "scenes"
    out_dir.mkdir(parents=True, exist_ok=True)
    server, base = serve(ROOT)
    outs = [out_dir / f"scene_{s.number:02d}.mp4" for s in scenes]
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch()
            sem = asyncio.Semaphore(workers)

            async def one(scene: Scene, out: Path):
                async with sem:
                    print(f"  rendering scene {scene.number:2d} {scene.visual:<24} {scene.duration:6.2f} s")
                    await render_scene(browser, base, scene, total, out, progress)

            await asyncio.gather(*(one(s, o) for s, o in zip(scenes, outs)))
            await browser.close()
    finally:
        server.shutdown()
    return outs


# --------------------------------------------------------------------------- audio and muxing


async def storyboard(scenes: list[Scene], total: float, count: int = 12) -> None:
    """A contact sheet of `count` evenly spaced stills per scene, for checking framing without a full render."""
    from playwright.async_api import async_playwright

    review = BUILD / "review"
    server, base = serve(ROOT)
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch()
            for scene in scenes:
                messages: list[str] = []
                page = await open_scene(browser, base, scene, total, False, messages)
                stills = review / f"stills_{scene.number:02d}"
                shutil.rmtree(stills, ignore_errors=True)
                stills.mkdir(parents=True)
                times = [(i + 0.5) * scene.duration / count for i in range(count)]
                for i, t in enumerate(times):
                    await page.evaluate("t => window.__seek(t)", t)
                    await page.screenshot(path=str(stills / f"{i:02d}.jpg"), type="jpeg", quality=85)
                await page.close()
                sheet = review / f"storyboard_{scene.number:02d}_{scene.visual}.jpg"
                run("ffmpeg", "-v", "error", "-y", "-i", str(stills / "%02d.jpg"),
                    "-vf", "scale=640:-1,tile=4x3:padding=6:color=white", "-frames:v", "1", str(sheet))
                print(f"  storyboard: {sheet.relative_to(ROOT)}  at " + ", ".join(f"{t:.1f}" for t in times))
                for msg in sorted(set(messages)):
                    print(f"  scene {scene.number} ({scene.visual}): {msg}")
    finally:
        server.shutdown()


def run(*cmd: str) -> subprocess.CompletedProcess:
    return subprocess.run(list(cmd), check=True, capture_output=True, text=True)


def build_narration(scenes: list[Scene], out: Path) -> None:
    parts = []
    for s in scenes:
        part = BUILD / "audio" / f"scene_{s.number:02d}.wav"
        delay = int(LEAD_IN * 1000)
        run("ffmpeg", "-v", "error", "-y", "-i", str(s.audio), "-af",
            f"adelay={delay}|{delay},apad=whole_dur={s.duration:.6f}", "-t", f"{s.duration:.6f}",
            "-ar", "48000", "-ac", "2", str(part))
        parts.append(part)
    listing = BUILD / "audio" / "concat.txt"
    listing.write_text("".join(f"file '{p.name}'\n" for p in parts))
    raw = BUILD / "audio" / "narration_raw.wav"
    run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", str(raw))
    # Two-pass loudness normalisation to -16 LUFS integrated, -1.5 dBTP.
    target = f"I={LOUDNESS['I']}:TP={LOUDNESS['TP']}:LRA={LOUDNESS['LRA']}"
    measure = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(raw), "-af", f"loudnorm={target}:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    ).stderr
    m = json.loads(measure[measure.rindex("{") : measure.rindex("}") + 1])
    run("ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af",
        f"loudnorm={target}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
        f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample=48000",
        "-c:a", "aac", "-b:a", "192k", str(out))


def concat_video(parts: list[Path], out: Path) -> None:
    listing = BUILD / "scenes" / "concat.txt"
    listing.write_text("".join(f"file '{p.resolve()}'\n" for p in parts))
    run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", str(out))


def mux(video: Path, audio: Path, out: Path) -> None:
    run("ffmpeg", "-v", "error", "-y", "-i", str(video), "-i", str(audio), "-map", "0:v", "-map", "1:a",
        "-c:v", "copy", "-c:a", "copy", "-shortest", "-movflags", "+faststart", str(out))


def encode_web(master: Path, out: Path) -> None:
    """The published cut: re-encoded from the high-quality master so the committed file stays well under
    GitHub's 100 MB limit (about 5.3 MB a minute; text stays sharp at this setting)."""
    run("ffmpeg", "-v", "error", "-y", "-i", str(master), "-c:v", "libx264", "-preset", "slow", "-crf", "24",
        "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", str(out))


def burn_captions(video: Path, ass: Path, out: Path) -> None:
    run("ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf", f"ass={ass}", "-c:v", "libx264", "-preset",
        "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", str(out))


# --------------------------------------------------------------------------- main


def print_timeline(scenes: list[Scene], total: float) -> None:
    print(f"\n  {'#':>2}  {'scene':<28}{'visual':<24}{'start':>8}{'length':>8}{'plan':>6}")
    for s in scenes:
        print(f"  {s.number:2d}  {s.title[:27]:<28}{s.visual:<24}{s.start:8.1f}{s.duration:8.1f}{s.estimate:6d}")
    print(f"\n  total {total:.1f} s ({int(total // 60)}:{total % 60:04.1f})\n")


async def main() -> None:
    global FPS
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--voice", default=DEFAULT_VOICE)
    ap.add_argument("--rate", default="-4%")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--scenes", help="comma-separated visual ids or scene numbers to render for review")
    ap.add_argument("--timeline", action="store_true", help="synthesize narration and print the timeline only")
    ap.add_argument("--storyboard", action="store_true",
                    help="with --scenes: write a contact sheet of 12 stills per scene instead of rendering video")
    ap.add_argument("--workers", type=int, default=3, help="scenes rendered in parallel")
    args = ap.parse_args()
    FPS = args.fps

    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            sys.exit(f"{tool} is required on PATH")
    scenes = parse_script()
    print(f"Narration: {len(scenes)} scenes from {SCRIPT.name}, voice {args.voice}")
    for s in scenes:
        await synthesize(s, args.voice, args.rate)
    total = plan_timeline(scenes)
    print_timeline(scenes, total)
    if args.scenes:
        wanted = {w.strip() for w in args.scenes.split(",")}
        chosen = [s for s in scenes if s.visual in wanted or str(s.number) in wanted]
    problems = check_cues(chosen if args.scenes else scenes)
    for problem in problems:
        print(f"  ! {problem}")
    if problems:
        sys.exit("Fix the cues above: an element waiting for an unspoken word never appears.")
    if args.timeline:
        return

    if args.scenes:
        extract_footage(clips_used({s.visual for s in chosen}))
        if args.storyboard:
            await storyboard(chosen, total)
            return
        parts = await render_all(chosen, total, progress=True, workers=args.workers)
        review = BUILD / "review"
        review.mkdir(parents=True, exist_ok=True)
        for s, part in zip(chosen, parts):
            build_narration([s], BUILD / "audio" / "one.m4a")
            out = review / f"scene_{s.number:02d}_{s.visual}.mp4"
            mux(part, BUILD / "audio" / "one.m4a", out)
            print(f"  review: {out.relative_to(ROOT)}")
        return

    extract_footage(clips_used({s.visual for s in scenes}))
    parts = await render_all(scenes, total, progress=True, workers=args.workers)
    print("Assembling")
    concat_video(parts, BUILD / "video.mp4")
    build_narration(scenes, BUILD / "narration.m4a")
    master = BUILD / "master.mp4"
    mux(BUILD / "video.mp4", BUILD / "narration.m4a", master)
    final = OUTPUT / "caliber.mp4"
    encode_web(master, final)
    write_captions(caption_cues(scenes), OUTPUT / "caliber")
    write_chapters(scenes, total, OUTPUT / "caliber-chapters.vtt")
    burn_captions(master, OUTPUT / "caliber.ass", OUTPUT / "caliber-linkedin.mp4")
    poster_scene = next((s for s in scenes if s.visual == "intro"), scenes[0])
    run("ffmpeg", "-v", "error", "-y", "-ss", f"{poster_scene.start + poster_scene.duration - 1.5:.2f}",
        "-i", str(final), "-frames:v", "1", "-q:v", "3", str(OUTPUT / "caliber-poster.jpg"))
    length = probe_duration(final)
    print(f"Done: {final.relative_to(ROOT)} ({length:.1f} s), caliber.vtt/.srt, caliber-linkedin.mp4, caliber-poster.jpg")


if __name__ == "__main__":
    asyncio.run(main())
