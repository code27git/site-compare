# Page screenshot (Docker + headless Chromium)

`screenshot.py` opens each URL in headless Chromium (via Playwright) and saves two PNGs:

| Viewport | Default | Output file |
|---|---|---|
| Mobile | Playwright `iPhone 13` profile: 390×844 CSS px, pixel ratio 3, mobile user agent, touch | `<slug>__mobile.png` |
| Desktop | 1440×900, pixel ratio 1 (same as `site-comparison/scripts/shot.js`) | `<slug>__desktop.png` |

`<slug>` is the host + path, e.g. `www.libraryfutures.net_about`.

## Build

```bash
docker build -t page-screenshot .
```

The image is based on `mcr.microsoft.com/playwright/python:v1.66.0-noble`, which ships Chromium and its fonts/system libraries. The `pip install playwright==1.66.0` line must stay at the same version as the image tag.

## Run

Mount a host folder at `/screenshots` to collect the files:

```bash
# Viewport-only screenshots (what you see above the fold)
docker run --rm -v "$PWD/shots:/screenshots" page-screenshot https://www.libraryfutures.net/

# Full scrollable page, live vs staging
docker run --rm -v "$PWD/shots:/screenshots" page-screenshot --full-page \
  https://www.libraryfutures.net/about \
  https://lf-web-git-staging-nyu-engelberg.vercel.app/about
```

Add `--shm-size=1g` to `docker run` if you capture many large pages in one go.

## Options

| Flag | Default | Meaning |
|---|---|---|
| `--out DIR` | `/screenshots` | Output folder inside the container |
| `--full-page` | off | Capture the whole page; scrolls through it first so lazy-loaded images appear |
| `--max-height PX` | 12000 | Cap for `--full-page` captures, in CSS px |
| `--wait MS` | 1000 | Extra wait after the page loads, for animations/fonts |
| `--timeout MS` | 45000 | Navigation timeout |
| `--mobile-device NAME` | `iPhone 13` | Any Playwright device name, e.g. `Pixel 7`, `iPhone 15 Pro`, `Galaxy S9+` |
| `--desktop-size WxH` | `1440x900` | Desktop viewport |
| `--only mobile\|desktop` | both | Capture just one viewport |
| `--ignore-https-errors` | off | Accept self-signed or invalid certificates |

Exit code is 0 when every capture succeeded and 1 if any failed (failures are listed on stderr; other URLs still run).

## Notes

- Chromium cannot produce an image taller than about 16,000 device pixels. For tall full-page mobile captures the script lowers the pixel ratio (3 → 2 → 1) so the whole page fits, and prints a note when it does.
- Navigation errors are retried twice. A `networkidle` timeout (pages with long-polling or analytics) is not an error: the page is captured as loaded.
- Behind a proxy, pass it in with `-e HTTPS_PROXY=http://host:port`; the script hands it to Chromium, which does not read proxy variables on its own.
- Running locally without Docker: `pip install playwright && playwright install chromium`, then `python screenshot.py URL --out ./shots`.
