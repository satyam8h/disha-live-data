"""Overture's places in some states, by each state's own outline. Usage: extract.py <state> [state ...], as in CODES. Whether there is a phone or website, not which one.
"same" is a short fingerprint of the phone, only to find one place listed twice."""
import sys, duckdb
# the codes a state has had: Overture may still use an older one
CODES = dict(bihar='IN-BR', uttar_pradesh='IN-UP', jharkhand='IN-JH', delhi='IN-DL', west_bengal='IN-WB', madhya_pradesh='IN-MP', rajasthan='IN-RJ', maharashtra='IN-MH',
  karnataka='IN-KA', tamil_nadu='IN-TN', telangana='IN-TS IN-TG', andhra_pradesh='IN-AP', kerala='IN-KL', gujarat='IN-GJ',
  punjab='IN-PB', haryana='IN-HR', odisha='IN-OD IN-OR', assam='IN-AS', chhattisgarh='IN-CG IN-CT', uttarakhand='IN-UK IN-UT', himachal_pradesh='IN-HP', jammu_and_kashmir='IN-JK', ladakh='IN-LA', goa='IN-GA',
  arunachal_pradesh='IN-AR', manipur='IN-MN', meghalaya='IN-ML', mizoram='IN-MZ', nagaland='IN-NL', sikkim='IN-SK', tripura='IN-TR', chandigarh='IN-CH', puducherry='IN-PY', dadra_nagar_haveli_daman_diu='IN-DH IN-DN IN-DD', andaman_nicobar='IN-AN', lakshadweep='IN-LD')
WANT = sys.argv[1:]
R = '2026-12-16.0'
B = f's3://overturemaps-us-west-2/release/{R}/theme='
db = duckdb.connect()
db.execute("INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial; SET s3_region='us-west-2'; SET preserve_insertion_order=false;")
db.execute(f"""CREATE TABLE a AS SELECT region, arg_max(geometry, ST_Area(geometry)) AS g FROM read_parquet('{B}divisions/type=division_area/*', hive_partitioning=1)
  WHERE country='IN' AND subtype='region' GROUP BY 1""")
have = [r[0] for r in db.execute('SELECT region FROM a ORDER BY 1').fetchall()]; print(have)
db.execute('CREATE TABLE st (state VARCHAR, g GEOMETRY)'); missing = []
for s in WANT:
    c = [x for x in CODES[s].split() if x in have]
    if not c: missing.append(s); continue
    db.execute("INSERT INTO st SELECT ?, ST_Union_Agg(g) FROM a WHERE region IN (" + ','.join(repr(x) for x in c) + ")", [s])
print('MISSING', missing)
W, S, E, N = db.execute('SELECT min(ST_XMin(g)), min(ST_YMin(g)), max(ST_XMax(g)), max(ST_YMax(g)) FROM st').fetchone()
print(db.execute('SELECT state, ST_XMin(g), ST_YMin(g), ST_XMax(g), ST_YMax(g) FROM st').fetchall())
db.execute(f"""CREATE TABLE p AS SELECT p.id, p.names.primary AS name, p.basic_category AS kind, round(p.confidence,3) AS conf, p.geometry AS geom,
  round(ST_Y(p.geometry),6) AS lat, round(ST_X(p.geometry),6) AS lon, coalesce(len(p.phones),0)>0 AS phone, coalesce(len(p.websites),0)>0 AS web,
  left(md5('disha'||right(regexp_replace(p.phones[1],'[^0-9]','','g'),10)),8) AS same,
  p.addresses[1].locality AS town, p.addresses[1].postcode AS pin, p.sources[1].dataset AS source
  FROM read_parquet('{B}places/type=place/*', hive_partitioning=1) p
  WHERE p.bbox.xmin BETWEEN {W} AND {E} AND p.bbox.ymin BETWEEN {S} AND {N} AND p.confidence>=0.5 AND coalesce(p.operating_status,'open')='open'""")
for s in WANT:
    if s in missing: continue
    w, so, e, n = db.execute('SELECT ST_XMin(g), ST_YMin(g), ST_XMax(g), ST_YMax(g) FROM st WHERE state=?', [s]).fetchone()
    db.execute(f"COPY (SELECT p.* EXCLUDE geom FROM p, st WHERE st.state='{s}' AND p.lon BETWEEN {w} AND {e} AND p.lat BETWEEN {so} AND {n} AND ST_Within(p.geom, st.g) ORDER BY id) TO 'states/{s}.overture.csv.gz' (HEADER)")
    db.execute(f"COPY (SELECT ST_AsGeoJSON(ST_Simplify(g,{0.002 if n - so > 1 else 0.0003})) FROM st WHERE state='{s}') TO 'states/{s}.outline.txt' (HEADER false, QUOTE '', DELIMITER '\t')")
    print(s, db.execute(f"SELECT count(*) FROM read_csv('states/{s}.overture.csv.gz')").fetchall())
