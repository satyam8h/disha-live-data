"""Phone, website and address of the places that are ready to show, from Overture. One row for each listing.
Usage: contacts.py <state> [state ...]. Reads states/<state>.members.csv.gz, writes states/<state>.contacts.csv.gz"""
import sys, duckdb
R = '2026-12-16.0'
db = duckdb.connect(); db.execute("INSTALL httpfs; LOAD httpfs; SET s3_region='us-west-2'; SET preserve_insertion_order=false;")
db.execute('CREATE TABLE m (state VARCHAR, id VARCHAR)')
for s in sys.argv[1:]: db.execute(f"INSERT INTO m SELECT DISTINCT '{s}', overture FROM read_csv('states/{s}.members.csv.gz', header=true, all_varchar=true)")
db.execute(f"""CREATE TABLE c AS SELECT m.state, p.id, p.phones[1] AS phone, p.websites[1] AS web, p.addresses[1].freeform AS address, p.addresses[1].locality AS town, p.addresses[1].postcode AS pin
  FROM read_parquet('s3://overturemaps-us-west-2/release/{R}/theme=places/type=place/*', hive_partitioning=1) p JOIN m USING (id)
  WHERE p.bbox.xmin BETWEEN 68 AND 97.5 AND p.bbox.ymin BETWEEN 6 AND 37.5""")
for s in sys.argv[1:]:
    db.execute(f"COPY (SELECT * EXCLUDE state FROM c WHERE state='{s}' ORDER BY id) TO 'states/{s}.contacts.csv.gz' (HEADER)")
    print(s, db.execute(f"SELECT count(*), count(phone), count(web), count(address) FROM c WHERE state='{s}'").fetchall())
# all fourteen, 25 Dec 2026
# all of India, 25 Dec 2026
