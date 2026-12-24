"""Overture's places in some states, by each state's own outline. Usage: extract.py <state> [state ...], as in CODES. Whether there is a phone or website, not which one.
"same" is a short fingerprint of the phone, only to find one place listed twice."""
import sys, duckdb
CODES = dict(bihar='IN-BR', uttar_pradesh='IN-UP', jharkhand='IN-JH', delhi='IN-DL', west_bengal='IN-WB', madhya_pradesh='IN-MP', rajasthan='IN-RJ', maharashtra='IN-MH',
  karnataka='IN-KA', tamil_nadu='IN-TN', telangana='IN-TS', andhra_pradesh='IN-AP', kerala='IN-KL', gujarat='IN-GJ')
WANT = sys.argv[1:]
R = '2026-12-16.0'
B = f's3://overturemaps-us-west-2/release/{R}/theme='
db = duckdb.connect()
db.execute("INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial; SET s3_region='us-west-2'; SET preserve_insertion_order=false;")
# (Telangana has had two codes)
db.execute(f"""CREATE TABLE st AS SELECT replace(region, 'IN-TG', 'IN-TS') AS region, arg_max(geometry, ST_Area(geometry)) AS g FROM read_parquet('{B}divisions/type=division_area/*', hive_partitioning=1)
  WHERE country='IN' AND subtype='region' AND region IN ({','.join(repr(CODES[s]) for s in WANT)}, 'IN-TG') GROUP BY 1""")
W, S, E, N = db.execute('SELECT min(ST_XMin(g)), min(ST_YMin(g)), max(ST_XMax(g)), max(ST_YMax(g)) FROM st').fetchone()
assert db.execute('SELECT count(*) FROM st').fetchone()[0] == len(WANT), db.execute('SELECT region FROM st').fetchall()
print(db.execute('SELECT region, ST_XMin(g), ST_YMin(g), ST_XMax(g), ST_YMax(g) FROM st').fetchall())
db.execute(f"""CREATE TABLE p AS SELECT p.id, p.names.primary AS name, p.basic_category AS kind, round(p.confidence,3) AS conf, p.geometry AS geom,
  round(ST_Y(p.geometry),6) AS lat, round(ST_X(p.geometry),6) AS lon, coalesce(len(p.phones),0)>0 AS phone, coalesce(len(p.websites),0)>0 AS web,
  left(md5('disha'||right(regexp_replace(p.phones[1],'[^0-9]','','g'),10)),8) AS same,
  p.addresses[1].locality AS town, p.addresses[1].postcode AS pin, p.sources[1].dataset AS source
  FROM read_parquet('{B}places/type=place/*', hive_partitioning=1) p
  WHERE p.bbox.xmin BETWEEN {W} AND {E} AND p.bbox.ymin BETWEEN {S} AND {N} AND p.confidence>=0.5 AND coalesce(p.operating_status,'open')='open'""")
for s in WANT:
    r = CODES[s]
    db.execute(f"COPY (SELECT p.* EXCLUDE geom FROM p, st WHERE st.region='{r}' AND ST_Within(p.geom, st.g) ORDER BY id) TO 'states/{s}.overture.csv.gz' (HEADER)")
    db.execute(f"COPY (SELECT ST_AsGeoJSON(ST_Simplify(g,0.002)) FROM st WHERE region='{r}') TO 'states/{s}.outline.txt' (HEADER false, QUOTE '', DELIMITER '\t')")
    print(s, db.execute(f"SELECT count(*) FROM read_csv('states/{s}.overture.csv.gz')").fetchall())
