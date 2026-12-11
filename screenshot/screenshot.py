#!/usr/bin/env python3
"""Screenshot one or more URLs with headless Chromium at a mobile and a desktop viewport.

Usage:
    python screenshot.py URL [URL ...] [--out DIR] [--full-page] [--max-height PX] [--wait MS]
                         [--mobile-device NAME] [--desktop-size WxH] [--only mobile|desktop]
                         [--ignore-https-errors]

Output files are written as <out>/<slug>__mobile.png and <out>/<slug>__desktop.png.
"""
import argparse
import os
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright, Error as PlaywrightError

DEFAULT_MOBILE_DEVICE = "iPhone 13"      # 390x844 CSS px, DPR 3, mobile UA, touch
DEFAULT_DESKTOP_SIZE = "1440x900"        # matches the site-comparison shot.js


def slugify(url: str) -> str:
    p = urlparse(url)
    s = f"{p.netloc}{p.path}".rstrip("/") or p.netloc
    if p.query:
        s += "_" + p.query
    return re.sub(r"[^A-Za-z0-9._-]+", "_", s).strip("_") or "page"


def scroll_through(page):
    """Scroll to the bottom and back so lazy-loaded images and animations fire."""
    page.evaluate(
        """async () => {
            for (let y = 0; y < document.body.scrollHeight; y += 600) {
                window.scrollTo(0, y);
                await new Promise(r => setTimeout(r, 80));
            }
            window.scrollTo(0, 0);
        }"""
    )


MAX_DEVICE_PX = 16000  # Chromium cannot capture an image taller than ~16384 device pixels


def load(page, url, timeout_ms, retries=2):
    for attempt in range(retries + 1):
        try:
            page.goto(url, wait_until="networkidle", timeout=timeout_ms)
            return
        except PlaywrightError as e:
            # networkidle can time out on pages with long-polling/analytics; keep what loaded.
            if "Timeout" in str(e):
                print(f"  warning: networkidle timed out for {url}, capturing anyway", file=sys.stderr)
                return
            if attempt == retries:
                raise
            print(f"  retrying {url} after: {str(e).splitlines()[0]}", file=sys.stderr)
            page.wait_for_timeout(2000 * (attempt + 1))


def capture(browser, url, context_opts, path, full_page, wait_ms, timeout_ms, max_height):
    opts = dict(context_opts)
    for _ in range(3):
        context = browser.new_context(**opts)
        try:
            page = context.new_page()
            load(page, url, timeout_ms)
            if not full_page:
                page.wait_for_timeout(wait_ms)
                page.screenshot(path=str(path))
                return
            scroll_through(page)
            page.wait_for_timeout(wait_ms)
            height = min(page.evaluate("document.documentElement.scrollHeight"), max_height)
            dpr = opts.get("device_scale_factor", 1)
            if height * dpr > MAX_DEVICE_PX and dpr > 1:
                # Too tall for Chromium at this pixel ratio: reopen with a lower one that fits.
                opts["device_scale_factor"] = max(1, MAX_DEVICE_PX // height)
                print(f"  note: page is {height}px tall, lowering pixel ratio {dpr} -> "
                      f"{opts['device_scale_factor']} so the full page fits", file=sys.stderr)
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
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("urls", nargs="+", help="Page URL(s) to capture")
    ap.add_argument("--out", default="/screenshots", help="Output directory (default: /screenshots)")
    ap.add_argument("--full-page", action="store_true", help="Capture the full scrollable page, not just the viewport")
    ap.add_argument("--max-height", type=int, default=12000,
                    help="With --full-page, cap the capture at this many CSS px (default 12000)")
    ap.add_argument("--wait", type=int, default=1000, help="Extra ms to wait after load before capturing (default 1000)")
    ap.add_argument("--timeout", type=int, default=45000, help="Navigation timeout in ms (default 45000)")
    ap.add_argument("--mobile-device", default=DEFAULT_MOBILE_DEVICE,
                    help=f"Playwright device profile for mobile (default '{DEFAULT_MOBILE_DEVICE}'), e.g. 'Pixel 7'")
    ap.add_argument("--desktop-size", default=DEFAULT_DESKTOP_SIZE, help=f"Desktop viewport WxH (default {DEFAULT_DESKTOP_SIZE})")
    ap.add_argument("--ignore-https-errors", action="store_true", help="Accept invalid/self-signed TLS certificates")
    ap.add_argument("--only", choices=["mobile", "desktop"], help="Capture only one of the two viewports")
    args = ap.parse_args()

    try:
        dw, dh = (int(x) for x in args.desktop_size.lower().split("x"))
    except ValueError:
        ap.error("--desktop-size must look like 1440x900")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    failures = 0
    with sync_playwright() as pw:
        if args.mobile_device not in pw.devices:
            ap.error(f"unknown device '{args.mobile_device}'. Examples: iPhone 13, iPhone 15 Pro, Pixel 7, Galaxy S9+")
        mobile_opts = dict(pw.devices[args.mobile_device])
        mobile_opts.pop("default_browser_type", None)
        desktop_opts = {"viewport": {"width": dw, "height": dh}, "device_scale_factor": 1}
        for o in (mobile_opts, desktop_opts):
            o["ignore_https_errors"] = args.ignore_https_errors

        variants = [("mobile", mobile_opts), ("desktop", desktop_opts)]
        if args.only:
            variants = [v for v in variants if v[0] == args.only]

        # --no-sandbox is needed when Chromium runs as root in a container.
        launch = {"headless": True, "args": ["--no-sandbox", "--disable-dev-shm-usage"]}
        # Chromium ignores proxy env vars, so pass HTTPS_PROXY through explicitly if set.
        proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
        if proxy:
            launch["proxy"] = {"server": proxy}
        browser = pw.chromium.launch(**launch)
        try:
            for url in args.urls:
                slug = slugify(url)
                for name, opts in variants:
                    path = out / f"{slug}__{name}.png"
                    try:
                        capture(browser, url, opts, path, args.full_page, args.wait, args.timeout, args.max_height)
                        print(f"ok   {name:7s} {url} -> {path}")
                    except Exception as e:  # keep going with the other URLs/viewports
                        failures += 1
                        print(f"FAIL {name:7s} {url}: {str(e).splitlines()[0]}", file=sys.stderr)
        finally:
            browser.close()

    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
