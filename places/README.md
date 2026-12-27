# Places in India

Food, fuel, ATMs, hospitals, hotels and 14 more kinds of place for "Explore nearby" in the
[Disha map app](https://github.com/satyam8h/disha-maps). Once a week `.github/workflows/places.yml` takes
Geofabrik's copy of OpenStreetMap (or OpenStreetMap France's, when that server is down or slow), keeps the kinds of place Disha searches for, cuts them into small
files and puts them on the `places` branch (one commit, replaced each time). The camera build, which
publishes this site every 3 hours, takes them along. If they are missing, it publishes the cameras
without them, and the app asks its backup services instead.

- https://satyam8h.github.io/disha-live-data/places/ : how many places there are
- `places/v1/index.json` : the squares that have a file, per kind of place, and `cover`, the squares inside the outline of the downloaded file: there "nothing found" is a true answer, elsewhere Disha asks other services
- `places/v1/<kind>/<level>_<x>_<y>.json` : `{ "p": [[id, lat, lon, tags], ...] }`, at most about 800 places
- `places/v1/alerts/` : railway crossings, toll plazas, speed breakers and rumble strips for alerts while driving (`alerts.mjs` says how to read the files)
- `places/v1/check.json` : what the app's own search finds in 18 metros, towns and villages

The kinds of place come from `js/kinds.js` in disha-maps, so the two always agree. If a build finds far
fewer places than the one before, or a metro misses something basic, the old files stay.

A place is missing? Add it to [OpenStreetMap](https://www.openstreetmap.org); it is here within about a week.

```
node --test places/*.test.mjs                               # no network needed
KINDS=../disha-maps/js/kinds.js places/make.sh out/v1       # downloads 1.7 GB; needs osmium-tool
APP=../disha-maps node places/check.mjs out/v1              # add LIVE=1 to compare with Overpass and Photon
```

The data is © OpenStreetMap contributors, under the
[Open Database License](https://opendatacommons.org/licenses/odbl/1-0/).
