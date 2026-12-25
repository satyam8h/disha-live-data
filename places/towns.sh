#!/usr/bin/env bash
# places/towns.sh <india.osm.pbf> <out.tsv.gz>   see towns.py
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
osmium tags-filter --no-progress -o "$work/s.osm.pbf" "$1" n/place=city,town,municipality,village,hamlet,suburb,quarter,neighbourhood,locality wr/place=city,town,municipality,village,suburb
osmium export --no-progress -f geojsonseq -x print_record_separator=false --geometry-types=point,polygon -o "$work/s.geojsonseq" "$work/s.osm.pbf"
osmium tags-filter --no-progress -o "$work/b.osm.pbf" "$1" r/admin_level=4,5
osmium export --no-progress -f geojsonseq -x print_record_separator=false --geometry-types=polygon -o "$work/b.geojsonseq" "$work/b.osm.pbf"
python3 "$here/towns.py" "$work/s.geojsonseq" "$work/b.geojsonseq" "$2"
rm -rf "$work"
