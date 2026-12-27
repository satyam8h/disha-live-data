#!/usr/bin/env bash
# places/make.sh <out folder>   Downloads the map of India (Geofabrik, or OpenStreetMap France) and builds the files.
# Needs osmium-tool, and KINDS (path to Disha's js/kinds.js).
set -euo pipefail
out=$1
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
# Where the map of India comes from. When one server does not answer, the next is asked, and after that all of them again.
# SOURCES="france" (or "geofabrik") takes only that one, to test it.
map_of() { case $1 in
  geofabrik) echo https://download.geofabrik.de/asia/india-latest.osm.pbf https://download.geofabrik.de/asia/india.poly;;
  france) echo https://download.openstreetmap.fr/extracts/asia/india.osm.pbf https://download.openstreetmap.fr/polygons/asia/india.poly;;
esac; }
# A download that crawls is dropped (under 3 MB/s for 45 seconds), so that the next server gets its turn. When none was quick in two rounds, a slow one will do.
get() { curl -fsSL --connect-timeout 20 --max-time 1500 --speed-limit "$3" --speed-time 45 -o "$2" "$1"; }
# A file only counts when it is whole, large enough for all of India, and not older than three weeks.
sound() {
  [ "$(stat -c %s "$work/india.osm.pbf")" -gt 1000000000 ] && grep -q '^END' "$work/india.poly" || { echo "too small"; return 1; }
  OSM_DATE=$(osmium fileinfo -g header.option.osmosis_replication_timestamp "$work/india.osm.pbf") || return 1
  [ -n "$OSM_DATE" ] || { echo "no date"; return 1; }
  [ "$(date -d "$OSM_DATE" +%s)" -gt "$(date -d '21 days ago' +%s)" ] || { echo "old: $OSM_DATE"; return 1; }
  if [ "$1" = france ]; then # it comes with its md5
    local sum; sum=$(curl -fsSL --retry 3 https://download.openstreetmap.fr/extracts/asia/india.osm.pbf.md5 | cut -c1-32)
    [ "$sum" = "$(md5sum < "$work/india.osm.pbf" | cut -c1-32)" ] || { echo "not the whole file"; return 1; }
  fi
}
found=
for n in 0 1 2 3; do
  sleep $((n * 90))
  for name in ${SOURCES:-geofabrik france}; do
    read -r map outline <<< "$(map_of "$name")"
    if get "$map" "$work/india.osm.pbf" $((n < 2 ? 3000000 : 700000)) && curl -fsSL --connect-timeout 20 --retry 2 -o "$work/india.poly" "$outline" && sound "$name"; then found=$name; break 2; fi
    echo "::warning::the map of India from $name did not come (round $((n + 1)))"
  done
done
[ -n "$found" ] || { echo "::error::no server has the map of India"; exit 1; }
echo "map of India from $found, of $OSM_DATE"
ls -lh "$work/india.osm.pbf"
# The outline of the area in that file: inside it, an empty search really means that nothing is mapped.
export OUTLINE="$work/india.poly"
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
