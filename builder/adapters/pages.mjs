// Cameras that may only be watched on their owner's website, picked by hand in sources/pages.json.
// The catalogue carries a name, a rough position and a link to the owner's page: never an address
// of the picture or the video itself, so nothing from these cameras loads inside Disha.

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
export const LIST_FILE = path.join(HERE, '..', '..', 'sources', 'pages.json');

export const readPages = (src, file = LIST_FILE) => JSON.parse(fs.readFileSync(file, 'utf8')).cameras.filter((e) => e.src === src);

/** The adapter for one owner's cameras. */
export const pagesOf = (src) => ({
  async fetchCameras({ entries = readPages(src) } = {}) {
    return {
      cameras: entries.map(({ id, name, about, by, region, cc, cat, lat, lon, page }) => ({ id, src, name, about, by, region, cc, cat, lat, lon, page, views: [] })),
      skipped: [],
    };
  },
});
