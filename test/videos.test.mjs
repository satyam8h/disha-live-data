import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { readChannel } from '../videos/fetch.mjs';

test('videos: the whole list is read, and what may not be shown is left out', async () => {
  const video = (id, more = {}) => ({ id, snippet: { title: ` Golghar  ${id}`, publishedAt: '2026-01-02T00:00:00Z' }, contentDetails: { duration: 'PT1M5S' }, status: { embeddable: true, privacyStatus: 'public' }, ...more });
  const all = { a: video('a'), b: video('b', { status: { embeddable: false, privacyStatus: 'public' } }), c: video('c', { status: { embeddable: true, privacyStatus: 'public', madeForKids: true } }), d: video('d', { contentDetails: { duration: 'PT9S', regionRestriction: { blocked: ['IN'] } } }) };
  const get = async (url, { headers }) => {
    const u = new URL(url); assert.ok(!url.includes('KEY')); assert.equal(headers['x-goog-api-key'], 'KEY');
    if (u.pathname.endsWith('playlistItems')) { assert.equal(u.searchParams.get('playlistId'), 'UUxyz'); const two = u.searchParams.get('pageToken'); return { items: (two ? ['c', 'd'] : ['a', 'b']).map((videoId) => ({ contentDetails: { videoId } })), ...(two ? {} : { nextPageToken: '2' }) }; }
    return { items: u.searchParams.get('id').split(',').map((i) => all[i]) };
  };
  const r = await readChannel({ c: 'UCxyz' }, { key: 'KEY', get });
  assert.equal(r.all, 4); assert.deepEqual(r.videos, [{ v: 'a', c: 'UCxyz', t: 'Golghar a', d: '', s: 65, y: '2026-01-02' }]);
});

test('videos: titles go to the right place, or nowhere', () => {
  const py = `
import csv,gzip,io,json,sys
sys.path.insert(0,'videos')
import match as m
G={}
def g(s):
    if s not in G: G[s]=m.Gazetteer(list(csv.DictReader(io.TextIOWrapper(gzip.open(f'videos/places/{s}.csv.gz'),encoding='utf8'))),s)
    return G[s]
print(json.dumps([[r['name'] for s in ([s] if s!='*' else m.about(t)) for r,*_ in m.match(g(s),s,t)] for s,t in json.load(sys.stdin)]))`;
  const cases = [
    ['bihar', 'Baba Hariharnath Temple | The Spiritual Soul of Sonepur Mela, Bihar', /Hariharnath/],
    ['bihar', 'Darbhanga House, Patna | The Royal Heritage of Bihar on the Banks of the Ganga', /^Darbhanga House$/],
    ['bihar', 'Vishwa shanti stupa | Vaishali | AR VR', /Shanti Stupa/], ['bihar', 'Tutla Bhawani Waterfall | Rohtas', /^Rohtas$/],
    ['kerala', 'Thangassery Fort | #RediscoverTheHeritage | Kerala 365 | Kerala Tourism', /Thangassery/], ['kerala', 'Munnar | #BucketListDestinations | Kerala 365 | Kerala Tourism', /^Munnar$/],
    ['kerala', 'Ambalappuzha Sreekrishna Temple | Kerala Temples Series #1', null], ['kerala', 'Prawns Ilayada | Malabar Cuisine | Kerala Culinary Tourism', null], ['bihar', 'महिला रोजगार योजना', null],
    ['bihar', 'Shri Abhay Kumar Singh, Tourism Secretary at Kesaria Stupa | Bihar Tourism', null], ['bihar', 'August in Bihar | Let Your Journey Set the Mood', null], ['kerala', 'Festivals of Kerala', null],
    ['rajasthan', 'Discover Bhangarh Fort | Rajasthan Tourism | Rajasthan', /Bhangarh/], ['gujarat', 'Gir National Park | Khushboo Gujarat Ki - Hindi | Gujarat Tourism', /^Gir National Park$/], ['andhra_pradesh', 'Borra Caves | #andhrapradesh #travel', /^Borra Cave/],
    ['uttar_pradesh', 'Monsoon Unveils the Most Enchanting Side of the Taj Mahal', /^Taj Mahal$/], ['ladakh', 'Pangong Tso', /angong/], ['karnataka', 'ಬೀದರ್ ಕೋಟೆ, ಬೀದರ್ ಜಿಲ್ಲೆ.', /Bidar Fort/],
    ['*', 'Munnar || Kerala || Incredible India', /^Munnar$/], ['*', 'Different Faces Of India - Rich Culture Unplugged!', null],
    ['andhra_pradesh', 'Why Andhra Pradesh Is Your Next Holiday Destination | Holiday in Andhra Pradesh', null], ['madhya_pradesh', 'Thank you, @someone, for sharing your amazing experience with us!', null], ['haryana', '#SurajKundKeKisse Episode 30 l Crafts from Cape Verde', null],
    ['andhra_pradesh', 'MP C.M. Ramesh Garu Speech at Anakapalle Utsav Muthyalamma Palem Beach Event', null], ['jharkhand', 'Visit from Sikkim | Film City', null],
  ];
  const got = JSON.parse(execFileSync('python3', ['-c', py], { input: JSON.stringify(cases.map((c) => c.slice(0, 2))) }));
  cases.forEach(([, title, want], i) => (want ? assert.match(got[i].join(';'), want, title) : assert.deepEqual(got[i], [], title)));
});
