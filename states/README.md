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

`python3 states/tiles.py <out folder>` writes the ready places that OpenStreetMap does not have yet (3,44,016) as small
files for Disha's `js/moreplaces.js`, and the phone numbers and websites for 9,239 of OpenStreetMap's own places. They are on the
branch `more-test`, for the test version of the app (branch `more-places` of disha-maps). They are not on GitHub Pages and
not part of the weekly build yet.

`contacts.py` fetches phone, website and address of the listings from Overture.
