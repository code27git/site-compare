# site-compare

Tools for comparing the live and staging Library Futures websites.

## Contents

- [`screenshot/`](screenshot/): Dockerised headless Chromium script that captures a page at a mobile and a desktop viewport.
- [`url-map.csv`](url-map.csv): live/staging URL pairs to compare: every main index and section page, plus one page of each content type (post, event, publication, person, research-network page, annual report, statement, internship cohort, redirect). Rows with an empty `live_url` are pages that exist only on staging.

Screenshot every pair in the map (after building the image in `screenshot/`):

```bash
./capture-all.sh
```

All PNGs land in `shots/`, named `<slug>__<mobile|desktop>__<domain>.png`, so the production and staging captures of each view sort next to each other.
