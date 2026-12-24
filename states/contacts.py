"""Phone, website and address of the places that are ready to show, from Overture. One row for each listing."""
import duckdb
R = '2026-12-16.0'
db = duckdb.connect(); db.execute("INSTALL httpfs; LOAD httpfs; SET s3_region='us-west-2';")
db.execute("CREATE TABLE m AS SELECT DISTINCT overture AS id FROM read_csv('states/*.members.csv.gz', header=true, all_varchar=true)")
db.execute(f"""COPY (SELECT p.id, p.phones[1] AS phone, p.websites[1] AS web, p.addresses[1].freeform AS address, p.addresses[1].locality AS town, p.addresses[1].postcode AS pin
  FROM read_parquet('s3://overturemaps-us-west-2/release/{R}/theme=places/type=place/*', hive_partitioning=1) p JOIN m USING (id)
  WHERE p.bbox.xmin BETWEEN 76.7 AND 88.4 AND p.bbox.ymin BETWEEN 21.9 AND 30.5 ORDER BY p.id) TO 'states/contacts.csv.gz' (HEADER)""")
print(db.execute("SELECT count(*), count(phone), count(web), count(address) FROM read_csv('states/contacts.csv.gz', header=true, all_varchar=true)").fetchall())
