# Four states (not used by the app yet)

One checked list of places each for Bihar, Uttar Pradesh, Jharkhand and Delhi.

- `extract.py` gets Overture's places for each state (release 2026-12-16.0, run once in GitHub Actions).
- `rules.py` decides when two names mean one place, and what kind of place it is.
- `build.py <state> <data folder>` joins the sources, checks every spot, and writes `<state>.csv.gz` and `<state>.json` (the counts).

## What the columns mean

- `trust`: high = in OpenStreetMap or in two sources; good = Overture score 0.77 or more, the government survey, or found in an official list; low = the rest, not to be shown.
- `spot`: exact, survey (government field survey, 2020), approximate (show it as approximate), rough (only the town is known), hold (don't show). `why` gives the reason.
- Ready to show = trust not low, and spot is exact, survey or approximate.

## Sources

© OpenStreetMap contributors (ODbL); Overture Maps Foundation places, with data from Meta, Microsoft, Foursquare and others; PMGSY Rural Facilities Dataset, Ministry of Rural Development, 2020 (GODL-India). Because it includes OpenStreetMap data, the joined list is under the ODbL.

Used only to check places, with no position or text copied: Reserve Bank of India banking outlets, India Post offices (Bhuvan and the PIN directory), UDISE schools, DataMeet PIN code areas.

## Files for the app

`python3 states/tiles.py <out folder>` writes the ready places that OpenStreetMap does not have yet (3,41,807) as small
files for Disha's `js/moreplaces.js`, and the phone numbers and websites for 9,239 of OpenStreetMap's own places. They are made
every week by `places.yml` and served at https://satyam8h.github.io/disha-live-data/places/more/v1/. Each time, places that
OpenStreetMap has got since are left out. The lists themselves (`<state>.csv.gz`) are not made again by that: for a new release of
Overture, `extract.py`, `build.py` and `contacts.py` have to be run by hand.

Before that, each approximate place is tested against its own address: where 2,809 roads and areas are is learned from the
addresses themselves. Of 44,145 places that could be tested this way, 88% were within 1 km of the road or area they name, 7% were
1 to 2 km away and 5% further. The 2,209 approximate ones that were further than 2 km are left out. The other places name no
road or area that could be learned, so this says nothing about them.

`contacts.py` fetches phone, website and address of the listings from Overture.

What was read from Overture (`<state>.overture.csv.gz`, needed by `build.py`) is on the branch `four-states`.
