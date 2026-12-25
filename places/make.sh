#!/usr/bin/env bash
# places/make.sh <out folder>   Downloads India from Geofabrik and builds the files.
# Needs osmium-tool, and KINDS (path to Disha's js/kinds.js).
set -euo pipefail
out=$1
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
# A download that crawls (under 3 MB/s for 45 seconds) is dropped and tried again.
get() { for n in 1 2 3 4 5 6; do curl -fsSL --connect-timeout 20 --speed-limit 3000000 --speed-time 45 -o "$2" "$1" && return 0; echo "try $n failed"; sleep $((n * 60)); done; return 1; }
get https://download.geofabrik.de/asia/india-latest.osm.pbf "$work/india.osm.pbf"
ls -lh "$work/india.osm.pbf"
# The outline of the area in that file: inside it, an empty search really means that nothing is mapped.
curl -fsSL --retry 4 --retry-delay 20 -o "$work/india.poly" https://download.geofabrik.de/asia/india.poly
export OUTLINE="$work/india.poly"
OSM_DATE=$(osmium fileinfo -g header.option.osmosis_replication_timestamp "$work/india.osm.pbf")
export OSM_DATE
node "$here/filters.mjs" > "$work/filters.txt"
osmium tags-filter --no-progress -o "$work/places.osm.pbf" -e "$work/filters.txt" "$work/india.osm.pbf"
"$here/alerts.sh" "$work/india.osm.pbf" "$out/alerts"
# Towns and villages for states/names.py, not for the site. Nothing else waits for them.
if [ -n "${TOWNS:-}" ]; then "$here/towns.sh" "$work/india.osm.pbf" "$TOWNS" || { echo "::warning::no list of towns"; rm -f "$TOWNS"; }; fi
rm "$work/india.osm.pbf"
osmium export --no-progress --add-unique-id=type_id -f geojsonseq -x print_record_separator=false -o "$work/places.geojsonseq" "$work/places.osm.pbf"
ls -lh "$work"
node --max-old-space-size=8000 "$here/build.mjs" "$work/places.geojsonseq" "$out"
rm -rf "$work"
