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

`python3 states/tiles.py <out folder> <OpenStreetMap folder>` writes the ready places that OpenStreetMap does not have yet (18,22,081 in
all of India on 25 Dec 2026) as small packed files (gzip) for Disha's `js/moreplaces.js`, and the phone numbers and websites for 1,00,421 of
OpenStreetMap's own places. They are made
every week by `places.yml` and served at https://satyam8h.github.io/disha-live-data/places/more/v2/. Each time, places that
OpenStreetMap has got since are left out. The lists themselves (`<state>.csv.gz`) are not made again by that: for a new release of
Overture, `extract.py`, `build.py` and `contacts.py` have to be run by hand.

Before that, each approximate place is tested against its own address: where 16,837 roads and areas are is learned from the
addresses themselves. Of 263,908 places that could be tested this way, 87% were within 1 km of the road or area they name, 7% were
1 to 2 km away and 5% further. The 12,630 approximate ones that were further than 2 km are left out. The other places name no
road or area that could be learned, so this says nothing about them.

`contacts.py <state> ...` fetches phone, website and address of the listings from Overture.

What was read from Overture (`<state>.overture.csv.gz`, needed by `build.py`) is on the branches `four-states`, `states-2`, `states-3` and `states-4`.

## Added with West Bengal, Madhya Pradesh, Rajasthan and Maharashtra

- Bengali and Marathi names (and the other Indian scripts, letter by letter) are compared with English ones.
- Pages of students, fans and alumni, and names that are only a person's, are left out.
- Default spots: some lists put places they can't locate at the middle of the city. Where 5 or more listings within 150 m belong to a
  PIN code far away, a place whose own address does not fit there is held back (11,008 in the eight states).
- Rajasthan's official list of bank branches is not complete: even banks from OpenStreetMap are within 1 km of it only 55% of the time.

## Added with Karnataka, Tamil Nadu, Telangana, Andhra Pradesh, Kerala and Gujarat

- Kannada, Tamil, Telugu, Malayalam and Gujarati names are compared with English ones. Tamil writes one letter for k and g, for t and d
  and for p and b, so many Tamil names still find no partner: then a place can be in the list twice.
- Default spots are also found in busy centres now: by what lies within 25 m of a place.
- A place whose own address is over 10 km away, in a town that does not fit either, is held back, also when a branch of the same bank
  happens to be near.

## Added with the rest of India

- Punjabi, Odia and Assamese names are compared with English ones. Urdu, Manipuri and Santali letters are not read yet.
- Military bases, camps and stations are left out, because maps of them are restricted. Schools, hospitals and banks with such a name stay.

## Names from far away

`names.py` makes `names/` beside the files of places: a dictionary of all their names, and of 11.8 lakh cities, towns, villages and
hamlets, cut into files of about 35 kB. The app reads one to three of them to find "SBI Ranchi" or a village from anywhere in India.
`fold.py` is the rule that makes "Choudhary Vidhyalaya" and "चौधरी विद्यालय" alike; the app has the same rule in js/fold.js.

- Towns and villages: OpenStreetMap, and the habitations of the Ministry of Rural Development (PMGSY Rural Connectivity Datasets, 2022,
  Government Open Data License - India, from github.com/datameet/pmgsy-geosadak). `habitations.tsv.gz` was made once, by `habitations.py`.
- Of 1,63,634 habitations with an OpenStreetMap settlement of the same name within about 6 km, 92% are within 1 km of it.
- Tried with 400 random places outside the search's own neighbourhood, typed as "name town": the place itself was in the list for 315,
  another branch of it in that town for 39. Of 300 random villages typed with their district, 285 were found.
- Weak: chains with hundreds of branches, and towns whose name many places share.

## Opening hours and photos on the cards

`hours.csv.gz` (place id, name, company, hours) comes from the companies' own branch pages as [All the Places](https://www.alltheplaces.xyz/) collects them (CC0), run of 12 December 2026. A branch was joined to a place of the same company close by. Left out: "24/7" on bank branches (that is the ATM), branch hours on ATMs, places with two different answers, places that already have hours. Indian banks do not list that they close on the second and fourth Saturday of the month; `Sa[2,4] off` was added to those that open on Saturdays.

`photos.csv.gz` (place id, name, file, author, licence) names photos of [Wikimedia Commons](https://commons.wikimedia.org/). They were found in three ways: the place's own Wikidata item in OpenStreetMap; a Wikidata item with the same name within 700 m; a photo taken within 200 m whose title names the place. Only JPEG photos under CC BY, CC BY-SA, CC0, FAL, GODL-India or in the public domain, never marked as showing a person. The app shows the author and the licence on the photo and links to the original. Of 189 photos from the second and third way that were looked at, about 4 did not show the place.

`tiles.py` puts both into the place files, and only while a place still has the same name. The lists are made by hand and need a refresh about once a month.
