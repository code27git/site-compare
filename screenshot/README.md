# Page screenshot (Docker + headless Chromium)

`screenshot.py` takes exactly two URLs, typically the same page on two sites (e.g. live and staging), and saves a full-page PNG of each at two fixed viewports:

| Viewport | Settings | Output file |
|---|---|---|
| Mobile | Playwright `iPhone 13` profile: 390×844 CSS px, pixel ratio 3, mobile user agent, touch | `<slug>__mobile__<domain>.png` |
| Desktop | 1440×900, pixel ratio 1 | `<slug>__desktop__<domain>.png` |

`<slug>` is the URL path (`home` for the homepage), e.g. `about__desktop__www.libraryfutures.net.png`. Sorted by name, the production and staging captures of the same view sit next to each other. Files go to `/screenshots` inside the container.

## Build

```bash
docker build -t page-screenshot .
```

The image is based on `mcr.microsoft.com/playwright/python:v1.66.0-noble`, which ships Chromium and its fonts/system libraries. The `pip install playwright==1.66.0` line must stay at the same version as the image tag.

## Run

```bash
docker run --rm -v "$PWD/shots:/screenshots" page-screenshot \
  https://www.libraryfutures.net/about \
  https://lf-web-git-staging-nyu-engelberg.vercel.app/about
```

This writes four PNGs to `./shots`. Exit code is 0 when all four succeed and 1 if any failed (failures are listed on stderr; the rest still run).

## Behaviour

- Each page is scrolled through before capture so lazy-loaded images appear, then given 1 s to settle.
- Captures are cut off at 12,000 CSS px. Chromium cannot make an image taller than about 16,000 device pixels, so on long mobile pages the pixel ratio is lowered (3 → 2 → 1) to fit the whole page.
- Navigation errors are retried twice. A `networkidle` timeout (pages with long-polling or analytics) is not an error: the page is captured as loaded.
- Behind a proxy, pass it in with `-e HTTPS_PROXY=http://host:port`; the script hands it to Chromium, which does not read proxy variables on its own.
