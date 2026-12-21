#!/usr/bin/env python3
"""Render the LinkedIn teaser from teaser_script.md and scenes/teaser.html.

This is a thin wrapper around the overview video's pipeline (overview-video/generate_video.py): the same
narration format, voice, scene engine, footage sync and caption writer. It only points that pipeline at this
folder's script and scenes, and writes this folder's outputs.

Usage, from the repository root (the overview video's virtualenv has edge-tts and Playwright):

    overview-video/.venv/bin/python linkedIn-article/video/render_teaser.py --timeline     # timings and cue checks
    overview-video/.venv/bin/python linkedIn-article/video/render_teaser.py --storyboard   # 12 stills per scene
    overview-video/.venv/bin/python linkedIn-article/video/render_teaser.py                # the video

Outputs, beside this script:
    caliber-book-teaser.mp4            clean picture; upload it with caliber-book-teaser.srt
    caliber-book-teaser-captioned.mp4  captions burned in, for feeds that autoplay muted
    caliber-book-teaser.srt / .vtt     captions
    caliber-book-teaser-poster.jpg     a thumbnail
    build/                             intermediate files; not committed, safe to delete

Prerequisites: ffmpeg with libass on PATH; network access for the voice (edge-tts) and the web fonts. Scenes 4 and
5 play overview-video/footage/{fail,full-autonomy,audit}.mp4, which are not committed: record them as
overview-video/README.md describes, or those two scenes render as a "Footage not recorded yet" placeholder.
"""

from __future__ import annotations

import argparse
import asyncio
import importlib.util
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
OVERVIEW = REPO / "overview-video"
SCRIPT = HERE / "teaser_script.md"
SCENES = HERE / "scenes" / "teaser.html"
BOOK_COVER = HERE.parent / "images" / "book-cover.png"
BUILD = HERE / "build"
STAGE = BUILD / "stage"  # what the scene pages are served from
STEM = HERE / "caliber-book-teaser"


def load_pipeline():
    """Import overview-video/generate_video.py and point its module-level paths at this teaser."""
    spec = importlib.util.spec_from_file_location("generate_video", OVERVIEW / "generate_video.py")
    gv = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = gv  # dataclasses resolve the module by name
    spec.loader.exec_module(gv)

    # The pipeline serves ROOT and opens ROOT/scenes/scenes.html, whose engine reads ../output/build/frames/.
    scenes_dir = STAGE / "scenes"
    scenes_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SCENES, scenes_dir / "scenes.html")
    for name in ("scenes.css", "engine.js"):
        shutil.copyfile(OVERVIEW / "scenes" / name, scenes_dir / name)
    shutil.copyfile(BOOK_COVER, scenes_dir / "book-cover.png")

    gv.ROOT = STAGE
    gv.SCENES_HTML = scenes_dir / "scenes.html"
    gv.FOOTAGE_DIR = OVERVIEW / "footage"
    gv.OUTPUT = STAGE / "output"
    gv.BUILD = STAGE / "output" / "build"
    gv.BUILD.mkdir(parents=True, exist_ok=True)

    # Reuse the frames the overview video already extracted from the same footage, when they are there.
    frames, cached = gv.BUILD / "frames", OVERVIEW / "output" / "build" / "frames"
    if not frames.exists() and cached.is_dir():
        frames.symlink_to(cached, target_is_directory=True)
    return gv


async def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--voice", default=None, help="edge-tts voice (default: the overview video's)")
    ap.add_argument("--rate", default="-4%")
    ap.add_argument("--timeline", action="store_true", help="synthesize narration, print timings, check cues")
    ap.add_argument("--storyboard", action="store_true", help="write a contact sheet of 12 stills per scene")
    ap.add_argument("--workers", type=int, default=3, help="scenes rendered in parallel")
    args = ap.parse_args()

    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            sys.exit(f"{tool} is required on PATH")
    gv = load_pipeline()
    voice = args.voice or gv.DEFAULT_VOICE

    scenes = gv.parse_script(SCRIPT)
    print(f"Narration: {len(scenes)} scenes from {SCRIPT.name}, voice {voice}")
    for scene in scenes:
        await gv.synthesize(scene, voice, args.rate)
    total = gv.plan_timeline(scenes)
    gv.print_timeline(scenes, total)
    problems = gv.check_cues(scenes)
    for problem in problems:
        print(f"  ! {problem}")
    if problems:
        sys.exit("Fix the cues above: an element waiting for an unspoken word never appears.")
    if args.timeline:
        return

    gv.extract_footage(gv.clips_used({s.visual for s in scenes}))
    if args.storyboard:
        await gv.storyboard(scenes, total)
        print(f"  sheets: {(gv.BUILD / 'review').relative_to(REPO)}")
        return

    parts = await gv.render_all(scenes, total, progress=True, workers=args.workers)
    print("Assembling")
    gv.concat_video(parts, gv.BUILD / "video.mp4")
    gv.build_narration(scenes, gv.BUILD / "narration.m4a")
    master = gv.BUILD / "master.mp4"
    gv.mux(gv.BUILD / "video.mp4", gv.BUILD / "narration.m4a", master)

    clean, captioned = STEM.with_suffix(".mp4"), HERE / f"{STEM.name}-captioned.mp4"
    gv.encode_web(master, clean)
    captions = gv.BUILD / STEM.name
    gv.write_captions(gv.caption_cues(scenes), captions)
    for suffix in (".srt", ".vtt"):
        shutil.copyfile(captions.with_suffix(suffix), STEM.with_suffix(suffix))
    # Same burned-in style as the overview video's LinkedIn cut, at the published cut's quality so it stays small.
    gv.run("ffmpeg", "-v", "error", "-y", "-i", str(master), "-vf", f"ass={captions.with_suffix('.ass')}",
           "-c:v", "libx264", "-preset", "slow", "-crf", "24", "-pix_fmt", "yuv420p", "-c:a", "copy",
           "-movflags", "+faststart", str(captioned))
    poster = next((s for s in scenes if s.visual == "t-book"), scenes[0])
    gv.run("ffmpeg", "-v", "error", "-y", "-ss", f"{poster.start + poster.duration - 1.0:.2f}", "-i", str(clean),
           "-frames:v", "1", "-q:v", "3", str(HERE / f"{STEM.name}-poster.jpg"))
    print(f"Done: {clean.relative_to(REPO)} ({gv.probe_duration(clean):.1f} s), {captioned.name}, "
          f"{STEM.name}.srt/.vtt, {STEM.name}-poster.jpg")


if __name__ == "__main__":
    asyncio.run(main())
