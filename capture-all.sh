#!/bin/bash
# Screenshot every live/staging pair in url-map.csv with the page-screenshot image.
# All PNGs go to one folder, shots/, named <slug>__<mobile|desktop>__<domain>.png,
# so production and staging captures of the same view sort next to each other.
# Staging-only pages (empty live_url) are captured from staging alone.
set -u
cd "$(dirname "$0")"
mkdir -p shots
tail -n +2 url-map.csv | while IFS=, read -r type path live staging; do
  echo "== $type $path"
  docker run --rm -v "$PWD/shots:/screenshots" page-screenshot "${live:-$staging}" "$staging" </dev/null
done
