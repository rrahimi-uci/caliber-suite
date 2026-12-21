#!/usr/bin/env python3
"""Render the drawn figures of the LinkedIn article from figures.html to PNG files in ../.

Usage (from the repository root; the overview video's virtualenv already has Playwright):

    overview-video/.venv/bin/python linkedIn-article/images/src/render_figures.py            # all figures
    overview-video/.venv/bin/python linkedIn-article/images/src/render_figures.py ladder road  # some of them

The page loads the Inter and JetBrains Mono web fonts, so rendering needs network access.
"""

from __future__ import annotations

import asyncio
import functools
import http.server
import sys
import threading
from pathlib import Path

SRC = Path(__file__).resolve().parent
IMAGES = SRC.parent
WIDTH, HEIGHT = 1920, 1080

# figure id in figures.html -> output file name
FIGURES = {
    "cover": "01-cover.png",
    "week": "02-one-week-five-failures.png",
    "motto": "03-proposes-decides-proves.png",
    "week-in-code": "04-the-week-in-code.png",
    "ladder": "05-autonomy-ladder.png",
    "road": "06-road-ahead.png",
    "compare": "07-how-it-compares.png",
}


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


async def main(wanted: list[str]) -> None:
    from playwright.async_api import async_playwright

    unknown = [w for w in wanted if w not in FIGURES]
    if unknown:
        sys.exit(f"Unknown figure id(s): {', '.join(unknown)}. Known: {', '.join(FIGURES)}")
    # Serve the images folder so figures.html can load ../book-cover.png.
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=str(IMAGES)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}/src/figures.html"
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch()
            page = await browser.new_page(viewport={"width": WIDTH, "height": HEIGHT}, device_scale_factor=1)
            for fig in wanted or list(FIGURES):
                await page.goto(f"{base}?fig={fig}", wait_until="networkidle")
                await page.evaluate("document.fonts.ready")
                overflow = await page.evaluate(
                    """() => { const f = document.querySelector('.fig.active');
                               return [...f.querySelectorAll('*')].filter(e => {
                                 const r = e.getBoundingClientRect();
                                 return r.width && (r.right > 1921 || r.bottom > 1081 || r.left < -1 || r.top < -1);
                               }).map(e => e.className || e.tagName).slice(0, 5); }"""
                )
                out = IMAGES / FIGURES[fig]
                await page.screenshot(path=str(out), type="png")
                note = f"  ! outside the frame: {overflow}" if overflow else ""
                print(f"  {fig:<14} -> {out.relative_to(IMAGES.parent)}{note}")
            await browser.close()
    finally:
        server.shutdown()


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:]))
