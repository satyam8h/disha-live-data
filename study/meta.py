import subprocess
def sh(c): print('$',c); print(subprocess.run(c,shell=True,capture_output=True,text=True,errors='replace').stdout[:3000],flush=True)
for u in ['https://download.geofabrik.de/asia/india-latest.osm.pbf','https://download.openstreetmap.fr/extracts/asia/india.osm.pbf','https://download.openstreetmap.fr/extracts/asia/india-latest.osm.pbf','https://download.openstreetmap.fr/polygons/asia/india.poly','https://geo2day.com/asia/india.pbf','https://geo2day.com/asia/india.poly','https://osm.download.movisda.io/admin/IND-latest.osm.pbf']:
    sh(f"curl -sSIL -m 40 '{u}' 2>&1 | grep -iE '^HTTP|content-length|last-modified|curl|location'")
sh("curl -sL -m 40 https://download.openstreetmap.fr/extracts/asia/ | sed 's/<[^>]*>/ /g' | grep -i 'india' | head")
sh("curl -sL -m 40 https://download.openstreetmap.fr/extracts/asia/india/ | sed 's/<[^>]*>/ /g' | head -60")
sh("curl -sL -m 40 https://geo2day.com/asia/india.html | sed 's/<[^>]*>/ /g' | grep -v '^ *$' | head -30")
sh("curl -sL -m 40 https://osm.download.movisda.io/ | sed 's/<[^>]*>/ /g' | grep -v '^ *$' | head -30")
