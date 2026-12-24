# Bihar trial (not used by the app)

One list of places for Bihar, joined from three open sources. A test only: nothing here is published to Disha.

- `extract.py` gets Overture's places inside Bihar (runs once in GitHub Actions).
- `merge.py` corrects types, leaves out pages that are not places, joins repeats, and writes `bihar.csv.gz` and `report.json`.
- `trust`: high = in OpenStreetMap or in two sources; good = Overture score 0.77 or more, or the government survey; low = the rest.
- `spot`: unsure = the listings disagree by more than 800 m, or four or more places sit on one identical point.

Sources: © OpenStreetMap contributors (ODbL); Overture Maps Foundation places, with data from Meta, Microsoft, Foursquare and others; PMGSY Rural Facilities Dataset, Ministry of Rural Development, 2020 (GODL-India). Because it includes OpenStreetMap data, the joined list is under the ODbL.
- `proof/`: outside checks (bank branch list from razorpay/ifsc, one visit to 600 places' own sites). `finish.py` uses them and India Post's directory to write `bihar-final.csv.gz`; nothing is deleted, doubtful places only become low trust.
