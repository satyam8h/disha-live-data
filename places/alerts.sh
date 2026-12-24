#!/usr/bin/env bash
# places/alerts.sh <india.osm.pbf> <out folder>   Railway crossings, tolls and speed breakers. Needs osmium-tool.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
osmium tags-filter --no-progress -o "$work/alerts.osm.pbf" "$1" n/railway=level_crossing nwr/barrier=toll_booth n/traffic_calming
osmium export --no-progress --add-unique-id=type_id -f geojsonseq -x print_record_separator=false -o "$work/alerts.geojsonseq" "$work/alerts.osm.pbf"
node "$here/alerts.mjs" "$work/alerts.geojsonseq" "$2"
rm -rf "$work"
