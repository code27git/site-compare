# site-compare

Tools for comparing the live and staging Library Futures websites.

## Contents

- [`screenshot/`](screenshot/): Dockerised headless Chromium script that captures a page at a mobile and a desktop viewport.
- [`url-map.csv`](url-map.csv): live/staging URL pairs to compare: every main index and section page, plus one page of each content type (post, event, publication, person, research-network page, annual report, statement, internship cohort, redirect). Rows with an empty `live_url` are pages that exist only on staging.

Screenshot every pair in the map (after building the image in `screenshot/`):

```bash
./capture-all.sh
```

This writes `shots/<type>--<page>/` folders with mobile and desktop PNGs of both sites.
