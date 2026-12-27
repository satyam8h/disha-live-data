import duckdb, gzip, os
c = duckdb.connect(); c.execute("INSTALL httpfs; LOAD httpfs; SET s3_region='us-west-2'")
P = "read_parquet('s3://overturemaps-us-west-2/release/2026-12-16.0/theme=places/type=place/*')"
for r in c.execute(f"DESCRIBE SELECT * FROM {P}").fetchall(): print(r[0], str(r[1])[:200])
open('ids.txt', 'w').write(gzip.open('study/ids.txt.gz', 'rt').read())
c.execute("CREATE TABLE ids AS SELECT column0 AS id FROM read_csv('ids.txt', header=false, columns={'column0':'VARCHAR'})")
c.execute(f"CREATE TABLE i AS SELECT replace(id, '-', '') AS id, names.primary AS name, operating_status AS st, confidence AS cf, sources, bbox.xmin AS lon, bbox.ymin AS lat, categories.primary AS cat, phones[1] AS phone FROM {P} WHERE bbox.xmin BETWEEN 68 AND 97.6 AND bbox.ymin BETWEEN 6 AND 37.6 AND addresses[1].country = 'IN'")
print('India', c.execute("SELECT st, count(*) FROM i GROUP BY 1 ORDER BY 2 DESC").fetchall())
print('ours', c.execute("SELECT st, count(*) FROM i JOIN ids ON i.id = substr(ids.id, 2) GROUP BY 1 ORDER BY 2 DESC").fetchall())
print('sources of status, ours', c.execute("SELECT st, s.dataset, s.property, count(*) FROM (SELECT st, unnest(sources) AS s FROM i JOIN ids ON i.id = substr(ids.id, 2)) GROUP BY ALL ORDER BY 4 DESC LIMIT 25").fetchall())
c.execute("COPY (SELECT i.id, name, st, cf, lat, lon, cat, phone FROM i JOIN ids ON i.id = substr(ids.id, 2) WHERE st IS NOT NULL AND st <> 'open') TO 'out/closed.csv' (HEADER)")
c.execute("COPY (SELECT i.id FROM i JOIN ids ON i.id = substr(ids.id, 2) WHERE st = 'open') TO 'out/open.csv' (HEADER)")
