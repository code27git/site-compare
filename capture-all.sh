#!/bin/bash
# Screenshot every live/staging pair in url-map.csv with the page-screenshot image.
# Output: shots/<type>--<page>/ with mobile and desktop PNGs of both sites.
# Staging-only pages (empty live_url) are captured from staging alone.
set -u
cd "$(dirname "$0")"
tail -n +2 url-map.csv | while IFS=, read -r type path live staging; do
  slug=$(echo "$path" | sed 's#^/##; s#/$##; s#/#_#g'); slug=${slug:-home}
  dir="$PWD/shots/$type--$slug"; mkdir -p "$dir"
  echo "== $type $path"
  docker run --rm -v "$dir:/screenshots" page-screenshot "${live:-$staging}" "$staging" </dev/null
done
