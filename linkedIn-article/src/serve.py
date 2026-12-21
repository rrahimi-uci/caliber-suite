#!/usr/bin/env python3
"""Serve the LinkedIn publishing page locally and open it, so its download buttons work in Chrome.

Chrome will not download files from a page opened as a file:// URL. This serves the page over HTTP on 127.0.0.1
only, and only the two folders it uses: linkedIn-article/ and overview-video/output/ (the 12-minute video). Nothing
else in the repository is served.

    python3 linkedIn-article/src/serve.py            # rebuilds article.html if pandoc is available, then opens it
    python3 linkedIn-article/src/serve.py --port 8765 --no-open

Stop it with Ctrl-C.
"""

from __future__ import annotations

import argparse
import functools
import http.server
import posixpath
import shutil
import subprocess
import sys
import urllib.parse
import webbrowser
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
ALLOWED = ("/linkedIn-article/", "/overview-video/output/")
PAGE = "/linkedIn-article/article.html"


class Handler(http.server.SimpleHTTPRequestHandler):
    """Serve files under ALLOWED only; refuse everything else, including directory listings."""

    def _allowed(self) -> bool:
        path = posixpath.normpath(urllib.parse.unquote(urllib.parse.urlsplit(self.path).path))
        return (
            any(path.startswith(prefix) for prefix in ALLOWED)
            and "/build/" not in path
            and not any(part.startswith(".") for part in path.split("/"))
            and not path.endswith("/")
        )

    def do_GET(self) -> None:
        if urllib.parse.urlsplit(self.path).path in ("", "/"):
            self.send_response(302)
            self.send_header("Location", PAGE)
            self.end_headers()
            return
        if not self._allowed():
            self.send_error(404)
            return
        super().do_GET()

    def do_HEAD(self) -> None:
        if not self._allowed():
            self.send_error(404)
            return
        super().do_HEAD()

    def log_message(self, format: str, *args: object) -> None:
        pass

    def handle(self) -> None:
        try:
            super().handle()
        except (BrokenPipeError, ConnectionResetError):
            pass  # the browser stopped reading a video it had buffered enough of


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=0, help="port on 127.0.0.1 (default: any free port)")
    ap.add_argument("--no-open", action="store_true", help="do not open a browser")
    ap.add_argument("--no-build", action="store_true", help="serve article.html as it is")
    args = ap.parse_args()

    if not args.no_build:
        if shutil.which("pandoc"):
            subprocess.run([sys.executable, str(HERE / "build_html.py")], check=True)
        else:
            print("pandoc not found: serving article.html as it is")

    server = http.server.ThreadingHTTPServer(("127.0.0.1", args.port), functools.partial(Handler, directory=str(REPO)))
    url = f"http://127.0.0.1:{server.server_address[1]}{PAGE}"
    print(f"Serving {url}\nStop with Ctrl-C.", flush=True)
    if not args.no_open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
