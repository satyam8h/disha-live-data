"""Overture's places inside Bihar, by the state's outline. Whether there is a phone or website, not which one.
"same" is a short fingerprint of the phone, only to find the same place listed twice."""
import duckdb
R = '2026-12-16.0'
B = f's3://overturemaps-us-west-2/release/{R}/theme='
db = duckdb.connect()
db.execute("INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial; SET s3_region='us-west-2';")
db.execute(f"""CREATE TABLE bihar AS SELECT geometry AS g FROM read_parquet('{B}divisions/type=division_area/*', hive_partitioning=1)
  WHERE region='IN-BR' AND subtype='region' AND country='IN' LIMIT 1""")
print(db.execute('SELECT ST_Area(g), ST_XMin(g), ST_YMin(g), ST_XMax(g), ST_YMax(g) FROM bihar').fetchall())
db.execute(f"""COPY (SELECT p.id, p.names.primary AS name, p.basic_category AS kind, round(p.confidence,3) AS conf,
  round(ST_Y(p.geometry),6) AS lat, round(ST_X(p.geometry),6) AS lon, coalesce(len(p.phones),0)>0 AS phone, coalesce(len(p.websites),0)>0 AS web,
  left(md5('disha'||right(regexp_replace(p.phones[1],'[^0-9]','','g'),10)),8) AS same,
  p.addresses[1].locality AS town, p.addresses[1].postcode AS pin, p.sources[1].dataset AS source
  FROM read_parquet('{B}places/type=place/*', hive_partitioning=1) p, bihar
  WHERE p.bbox.xmin BETWEEN 83.2 AND 88.4 AND p.bbox.ymin BETWEEN 24.2 AND 27.6 AND p.confidence>=0.5
  AND coalesce(p.operating_status,'open')='open' AND ST_Within(p.geometry, bihar.g)) TO 'trial/overture.csv.gz' (HEADER)""")
db.execute("COPY (SELECT ST_AsGeoJSON(ST_Simplify(g,0.002)) FROM bihar) TO 'trial/bihar.txt' (HEADER false, QUOTE '', DELIMITER '\t')")
