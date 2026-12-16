from __future__ import annotations

import functools
import http.server
import webbrowser
from pathlib import Path

from facerec.paths import INPUT_DIR, OUTPUT_DIR, ROOT

DASHBOARD_FILES = {ROOT, ROOT / "index.html", ROOT / "main.css"}
DASHBOARD_DIRS = (INPUT_DIR, OUTPUT_DIR, ROOT / "js")
DASHBOARD_HOSTS = ("127.0.0.1", "localhost")


class DashboardHandler(http.server.SimpleHTTPRequestHandler):
    def send_head(self):
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0]
        if host not in DASHBOARD_HOSTS:
            self.send_error(http.HTTPStatus.FORBIDDEN)
            return None
        path = Path(self.translate_path(self.path))
        if path not in DASHBOARD_FILES and not any(path.is_relative_to(d) for d in DASHBOARD_DIRS):
            self.send_error(http.HTTPStatus.NOT_FOUND)
            return None
        return super().send_head()

    def list_directory(self, path) -> None:
        self.send_error(http.HTTPStatus.NOT_FOUND)
        return None

    def log_message(self, *args) -> None:
        pass


def serve_dashboard() -> int:
    handler = functools.partial(DashboardHandler, directory=str(ROOT))
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as httpd:
        url = f"http://127.0.0.1:{httpd.server_address[1]}/"
        print(f"Dashboard running at {url} (Ctrl+C to stop)")
        webbrowser.open(url)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0