#!/usr/bin/env python3
"""Full-page screenshots of two URLs at a mobile and a desktop viewport.

Usage:
    python screenshot.py URL1 URL2

Each URL is captured twice:
    mobile   Playwright's "iPhone 13" profile (390x844, pixel ratio 3, mobile user agent, touch)
    desktop  1440x900, pixel ratio 1

PNGs are written to /screenshots as <slug>__<mobile|desktop>__<domain>.png, where
<slug> is the URL's path ("home" for the homepage), so sorting by name puts the
same view of both sites side by side, e.g.
    about__desktop__lf-web-git-staging-nyu-engelberg.vercel.app.png
    about__desktop__www.libraryfutures.net.png
"""
import os
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright, Error as PlaywrightError

OUT_DIR = Path("/screenshots")
MOBILE_DEVICE = "iPhone 13"
DESKTOP = {"viewport": {"width": 1440, "height": 900}, "device_scale_factor": 1}
MAX_HEIGHT = 12000      # CSS px; very long pages are cut off here
MAX_DEVICE_PX = 16000   # Chromium cannot capture an image taller than ~16384 device pixels
WAIT_MS = 1000          # settle time after load, for fonts and animations
TIMEOUT_MS = 45000      # navigation timeout
RETRIES = 2             # extra attempts after a navigation error


def slugify(url):
    """Path part of the URL, e.g. /events/foo/ -> events_foo; the homepage is "home"."""
    p = urlparse(url)
    s = p.path.strip("/")
    if p.query:
        s += "_" + p.query
    return re.sub(r"[^A-Za-z0-9._-]+", "_", s).strip("_") or "home"


def load(page, url):
    for attempt in range(RETRIES + 1):
        try:
            page.goto(url, wait_until="networkidle", timeout=TIMEOUT_MS)
            return
        except PlaywrightError as e:
            # networkidle can time out on pages with long-polling/analytics; keep what loaded.
            if "Timeout" in str(e):
                print(f"  warning: networkidle timed out for {url}, capturing anyway", file=sys.stderr)
                return
            if attempt == RETRIES:
                raise
            print(f"  retrying {url} after: {str(e).splitlines()[0]}", file=sys.stderr)
            page.wait_for_timeout(2000 * (attempt + 1))


def capture(browser, url, context_opts, path):
    opts = dict(context_opts)
    for _ in range(3):
        context = browser.new_context(**opts)
        try:
            page = context.new_page()
            load(page, url)
            # Scroll to the bottom and back so lazy-loaded images and animations fire.
            page.evaluate("""async () => {
                for (let y = 0; y < document.body.scrollHeight; y += 600) {
                    window.scrollTo(0, y);
                    await new Promise(r => setTimeout(r, 80));
                }
                window.scrollTo(0, 0);
            }""")
            page.wait_for_timeout(WAIT_MS)
            height = min(page.evaluate("document.documentElement.scrollHeight"), MAX_HEIGHT)
            dpr = opts.get("device_scale_factor", 1)
            if height * dpr > MAX_DEVICE_PX and dpr > 1:
                # Too tall for Chromium at this pixel ratio: reopen with a lower one that fits.
                opts["device_scale_factor"] = max(1, MAX_DEVICE_PX // height)
                continue
            height = min(height, MAX_DEVICE_PX // max(1, int(dpr)))
            width = page.viewport_size["width"]
            page.screenshot(path=str(path), full_page=True,
                            clip={"x": 0, "y": 0, "width": width, "height": height})
            return
        finally:
            context.close()
    raise RuntimeError("page height kept changing; could not fit a full-page capture")


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: screenshot.py URL1 URL2")
    urls = sys.argv[1:]
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    failures = 0
    with sync_playwright() as pw:
        mobile = dict(pw.devices[MOBILE_DEVICE])
        mobile.pop("default_browser_type", None)
        viewports = [("mobile", mobile), ("desktop", DESKTOP)]

        # --no-sandbox is needed when Chromium runs as root in a container.
        launch = {"headless": True, "args": ["--no-sandbox", "--disable-dev-shm-usage"]}
        # Chromium ignores proxy env vars, so pass HTTPS_PROXY through if the container has one.
        proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
        if proxy:
            launch["proxy"] = {"server": proxy}
        browser = pw.chromium.launch(**launch)
        try:
            for url in urls:
                for name, opts in viewports:
                    path = OUT_DIR / f"{slugify(url)}__{name}__{urlparse(url).netloc}.png"
                    try:
                        capture(browser, url, opts, path)
                        print(f"ok   {name:7s} {url} -> {path}")
                    except Exception as e:  # keep going with the other captures
                        failures += 1
                        print(f"FAIL {name:7s} {url}: {str(e).splitlines()[0]}", file=sys.stderr)
        finally:
            browser.close()

    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
