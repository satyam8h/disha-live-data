# Disha Live: camera catalogue

The list of public cameras behind **Disha Live** in the [Disha map app](https://github.com/satyam8h/disha-maps).
A GitHub Action rebuilds it every 3 hours and publishes it with GitHub Pages:

- https://satyam8h.github.io/disha-live-data/ : a summary page with the latest counts
- `v1/index.json` : every 4° square that has cameras, with counts, and the credits of each source
- `v1/tiles/<x>_<y>.json` : the cameras in one square
- `v1/world.json` : the live streams of places outside India, in one file, for the app's "Live around the world" list
- `v1/report.json` : the coverage report (what is listed, what was seen working)

## What goes in, and what never does

Only cameras that their owners publish for everyone, through an official API, an official open-data
list, or an official stream:

| Source | What it gives | Licence |
|---|---|---|
| Fintraffic (Finland) | road weather photos, about every 10 min | CC BY 4.0 |
| Transport for London | photos and short recent clips | TfL open data licence |
| Caltrans (California) | live video streams and photos | public data for third-party use |
| Hong Kong Transport Department | photos, about every 2 min | DATA.GOV.HK terms |
| DriveBC (British Columbia) | photos | Open Government Licence – BC |
| Transport for NSW (Australia) | photos | Creative Commons Attribution |
| Iowa DOT | live video streams and photos | CC BY 4.0 |
| Maryland CHART | live video streams | Maryland open data, with acknowledgement |
| Taiwan Highway Bureau | photos | Open Government Data License 1.0 |
| City of Austin | photos | public domain |
| City of Toronto | photos | Open Government Licence – Toronto |
| City of Calgary | photos | Open Government Licence – City of Calgary |
| Ontario 511 | photos (needs a free key) | Open Government Licence – Ontario |
| YouTube, picked by hand | official live streams (temples, roads) | YouTube's player and terms |
| AQI.in, picked by hand | a pin and a link to its live page, no picture (`sources/pages.json`) | feeds belong to AQI.in; link only |

Never: cameras found by scanning, unsecured or "exposed" cameras, private CCTV, anything behind a
login, plate readers, or anything that tracks people. Video is never copied, relayed or recorded:
the app loads every image and stream straight from its owner.

## Keys (optional)

Add them in the repository's **Settings → Secrets and variables → Actions**. Never put a key in a file.

- `YOUTUBE_API_KEY`: lets each build check whether the YouTube streams are live (free, YouTube Data API v3).
- `ON511_KEY`: turns on Ontario's cameras (free developer key from 511on.ca).
- `TFL_APP_KEY`: optional; TfL works without one.

## Running it

```
npm test                 # the builder's tests, no network needed
node builder/run.mjs     # build into _site/ (FULL_CHECK=1 checks every camera)
```

Each build checks 250 cameras per source, so every camera is checked within 2 days without bursts.
A full check (the "Check every camera" box when running the workflow by hand) sends thousands of
requests in under an hour; use it rarely. On 20 Dec 2026 a third full check in one day made
Caltrans's stream server refuse checks (HTTP 403) and DriveBC drop connections. Refused checks now
count as "not checked", never as broken, and those two servers get fewer requests at a time.

## Adding an official stream

Add it to `sources/youtube.json` with the channel id, the position, and `official`: a page of the
place itself (its website) that shows or links the same stream. Without that page it is not added.
A road, street, city or nature camera must be streamed by its own owner, or by the broadcaster that
runs it, on their own channel or website, and that channel must allow embedding.

Give `match` (words in the stream's title) with `video` when a channel has several streams or starts
them again under new addresses. Every hour `.github/workflows/streams.yml` finds the new address of a
stream that has moved (`finder/refresh.mjs`).

## The finder

Four times a day `.github/workflows/find.yml` searches YouTube for live cameras in India and writes
the likely ones to [report/found.md](report/found.md). It never adds a camera by itself: each one is
opened and checked first, by the rules above. It needs the `YOUTUBE_API_KEY` secret and uses 32 of
YouTube's 100 free searches a day. A channel that did not pass goes in `finder/reviewed.json`.

## Reporting a camera

If a camera should not be listed, [open an issue](https://github.com/satyam8h/disha-live-data/issues/new).

## Places in India

This site also carries the places behind Disha's nearby search, under `places/`. They have their own
weekly build: see [places/README.md](places/README.md).
