"""
ScholasticPulse V4 — Modern PyWebView Desktop Shell (2026 Architecture).
Serves the modular HTML5/ES6/CSS3 frontend and assets/ over a lightweight
ephemeral loopback server inside an EdgeChromium WebView2 desktop window.
"""

from __future__ import annotations

import functools
import http.server
import os
import socket
import sys
import threading
from pathlib import Path

from crash_diagnostics import (
    get_assets_dir,
    get_runtime_bundle_dir,
    install_global_exception_hooks,
    log_diagnostic,
)

# Install plain-English crash logging before anything else executes
install_global_exception_hooks()

# Guard stdout/stderr in PyInstaller --noconsole windowed mode
if sys.stdout is not None and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
if sys.stderr is not None and hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from api_bridge import ScholasticPulseAPI


def _get_web_dir() -> Path:
    bundle = get_runtime_bundle_dir()
    if (bundle / "web" / "index.html").exists():
        return bundle / "web"
    return Path(__file__).resolve().parent / "web"


class _DualRootHandler(http.server.SimpleHTTPRequestHandler):
    """Serves web/ at / and assets/ at /assets/ with quiet logging."""

    def __init__(self, *args, web_dir: Path, assets_dir: Path, **kwargs):
        self._web_dir = web_dir
        self._assets_dir = assets_dir
        super().__init__(*args, directory=str(web_dir), **kwargs)

    def translate_path(self, path: str) -> str:
        clean = path.split("?", 1)[0].split("#", 1)[0]
        if clean.startswith("/assets/"):
            rel = clean[len("/assets/"):].lstrip("/")
            return str(self._assets_dir / Path(rel))
        return super().translate_path(path)

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        # Silence noisy per-asset HTTP logs
        return


def _start_local_server(web_dir: Path, assets_dir: Path) -> tuple[http.server.ThreadingHTTPServer, int]:
    """Bind an ephemeral loopback port on 127.0.0.1 and start serving in a daemon thread."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]

    handler = functools.partial(_DualRootHandler, web_dir=web_dir, assets_dir=assets_dir)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    thread = threading.Thread(target=server.serve_forever, name="ScholasticPulseHTTP", daemon=True)
    thread.start()
    return server, port


def main() -> None:
    web_dir = _get_web_dir()
    assets_dir = get_assets_dir()
    if not (web_dir / "index.html").exists():
        log_diagnostic(
            what_failed="Frontend web/index.html missing",
            plain_english_reason=f"Expected UI entry file at {web_dir / 'index.html'} was not found.",
            what_to_check="Rebuild ScholasticPulse V4 with the web/ directory bundled.",
            level="CRITICAL",
        )
        raise FileNotFoundError(f"Missing {web_dir / 'index.html'}")

    server, port = _start_local_server(web_dir, assets_dir)
    api = ScholasticPulseAPI()

    import webview

    window = webview.create_window(
        title="ScholasticPulse V4 — Tharun's Shinobi Habit & Exam Architect (Class 8)",
        url=f"http://127.0.0.1:{port}/index.html",
        js_api=api,
        width=1340,
        height=850,
        min_size=(1024, 680),
        background_color="#0b1120",
        text_select=True,
    )
    api.attach_window(window)

    try:
        webview.start(debug=False)
    finally:
        try:
            server.shutdown()
        except Exception:
            pass


if __name__ == "__main__":
    main()
