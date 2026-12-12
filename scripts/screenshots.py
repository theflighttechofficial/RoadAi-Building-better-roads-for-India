"""Take screenshots of every page at 375, 768 and 1440 px into docs/screenshots/.

Optional tool, not needed to run BumpAhead. It seeds the SYNTHETIC demo data into a temporary
database, starts the server on a free port, captures each page, then stops the server.

Backends, in order:
  1. Playwright (pip install playwright && python -m playwright install chromium)
  2. A local Chrome / Edge in headless mode (desktop widths only: headless windows are >= 500 px)

Run: python scripts/screenshots.py
"""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "screenshots"
PAGES = ["index", "ride", "map", "replay"]
WIDTHS = {375: 812, 768: 1024, 1440: 1000}
BROWSERS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "google-chrome",
    "chromium",
    "chromium-browser",
    "msedge",
]


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def start_server(db: Path, port: int) -> subprocess.Popen:
    """Seed synthetic data and serve it; waits until /api/health answers."""
    py = sys.executable
    subprocess.run([py, "-m", "bumpahead.cli", "seed-demo", "--db", str(db)], check=True, cwd=ROOT)
    cmd = [py, "-m", "bumpahead.cli", "serve", "--port", str(port), "--db", str(db)]
    proc = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(60):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=1)
            return proc
        except OSError:
            time.sleep(0.5)
    proc.terminate()
    raise RuntimeError("server did not start")


def with_playwright(base: str) -> bool:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return False
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for w, h in WIDTHS.items():
            page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
            for name in PAGES:
                page.goto(f"{base}/{name}.html", wait_until="networkidle")
                page.wait_for_timeout(1500)
                page.screenshot(path=str(OUT / f"{name}-{w}.png"), full_page=name != "ride")
            page.close()
        browser.close()
    return True


def with_headless_browser(base: str) -> bool:
    exe = next((b for b in BROWSERS if Path(b).exists() or shutil.which(b)), None)
    if exe is None:
        return False
    profile = tempfile.mkdtemp(prefix="bumpahead-shots-")
    for w, h in WIDTHS.items():
        if w < 500:
            print(f"skip {w} px: headless windows are at least 500 px wide (use Playwright)")
            continue
        for name in PAGES:
            shot = OUT / f"{name}-{w}.png"
            cmd = [
                exe,
                "--headless=new",
                "--disable-gpu",
                "--hide-scrollbars",
                "--no-first-run",
                f"--user-data-dir={profile}",
                "--virtual-time-budget=6000",
                f"--window-size={w},{h}",
                f"--screenshot={shot}",
                f"{base}/{name}.html",
            ]
            subprocess.run(cmd, timeout=90, capture_output=True, check=False)
    shutil.rmtree(profile, ignore_errors=True)
    return True


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    port = free_port()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:  # SQLite lock on Windows
        env_db = Path(tmp) / "shots.db"
        os.environ["BUMPAHEAD_MEDIA"] = str(Path(tmp) / "media")
        proc = start_server(env_db, port)
        try:
            base = f"http://127.0.0.1:{port}"
            if not (with_playwright(base) or with_headless_browser(base)):
                sys.exit("No Playwright and no Chrome/Edge found. Install Playwright, then retry.")
        finally:
            proc.terminate()
            proc.wait(timeout=10)
    print("screenshots (SYNTHETIC demo data) in", OUT)


if __name__ == "__main__":
    main()
