#!/usr/bin/env python3
"""Which place is a tourism video about? Only from its title, and only when that is clear; everything else is left out.

  python3 videos/match.py list.json out.json [review.txt]

A video belongs to a sight when the title has the sight's own name next to what it is ("Thangassery Beach", "माँ मुंडेश्वरी
मंदिर"), and there is one such place, or the title also names the town or district it is in. It belongs to a town, village or
district when the title starts with that name and is about nothing else. Festivals, food, songs, speeches and the like are no
videos of a place, except in the name of a temple or church. no.json: what a person looked at and turned down."""
import csv, gzip, io, json, math, os, re, sys, unicodedata, collections
here = os.path.dirname(os.path.abspath(__file__))
KIND = {
 'temple': 'temple mandir mandirs kovil kshetram kshethram kavu devasthan devasthanam dham मंदिर मन्दिर धाम ക്ഷേത്രം', 'church': 'church basilica cathedral forane shrine palli ചർച്ച്', 'mosque': 'mosque masjid dargah mazar juma palli maqbara मस्जिद दरगाह मजार',
 'synagogue': 'synagogue', 'gurudwara': 'gurudwara gurdwara sahib गुरुद्वारा', 'falls': 'waterfall waterfalls falls jharna jalprapat vellachattam जलप्रपात झरना വെള്ളച്ചാട്ടം', 'beach': 'beach ബീച്ച്', 'dam': 'dam barrage बांध डैम', 'lake': 'lake jheel jhil pokhar pond talab tal kayal chira झील पोखर तालाब',
 'hill': 'hill hills peak pahad parvat mala para mudi rock pahar viewpoint point पहाड़ी पहाड़ पर्वत हिल', 'museum': 'museum planetarium gallery संग्रहालय म्यूजियम', 'palace': 'palace kottaram mahal महल पैलेस പാലസ്', 'fort': 'fort kotta kila qila garh किला ഫോർട്ട്', 'cave': 'cave caves gufa गुफा गुफाएं', 'stupa': 'stupa pagoda स्तूप',
 'park': 'park garden gardens udyan पार्क उद्यान', 'wild': 'sanctuary reserve wildlife safari अभयारण्य सफारी', 'island': 'island islands thuruthu thuruth dweep', 'bridge': 'bridge palam setu सेतु पुल', 'lighthouse': 'lighthouse', 'ghat': 'ghat ghats घाट', 'tomb': 'tomb makbara maqbara मकबरा', 'math': 'math mutt ashram monastery monastry vihar mahavihara मठ आश्रम', 'ruins': 'ruins university mahavihara खंडहर विश्वविद्यालय', 'pillar': 'pillar stambh स्तंभ', 'kund': 'kund spring springs कुंड', 'memorial': 'memorial smarak bhavan bhawan house स्मारक भवन', 'boat': 'backwaters backwater',
}
WORD = collections.defaultdict(set)
for k, ws in KIND.items():
    for w in ws.split(): WORD[w].add(k)
HONOUR = set('sree sri shri shree shrimad baba maa ma mata devi lord the of at in holy great st saint major mar swami thiru maha old new ancient historic famous माँ मां बाबा श्री माता देवी'.split())
COMMON = set('shiva siva shiv vishnu krishna durga kali bhagavathy bhagavathi bhagavati bhagwati bhadrakali ganapathy ganapathi ganesh hanuman rama ram ayyappa subrahmanya subramanya murugan sastha shastha mahadeva mahadev narasimha sun surya jain jama juma mary marys george georges antony thomas sebastian joseph johns john peter paul csi catholic orthodox syrian marthoma jacobite roman dharmasastha dharmashastha sreekrishna padmanabha syro malabar lady our city town central public children childrens childrens district state national view sunset eco gandhi nehru ambedkar hill rock river water big small first best top beautiful hidden oldest floating glass hanging boat sea wind tea spice village temple forest tiger elephant bird wildlife buddha buddhist peace shanti world heritage south north east west कृष्ण शिव दुर्गा काली हनुमान राम सूर्य जैन बुद्ध महादेव'.split())
EVENT = re.compile(r'\b(festival|fest|mela|mahotsav\w*|utsav\w*|ulsavam|pooram|perunnal|onam|theyyam|theyyams|thira|padayani|mudiyettu|dance|music|song|songs|recipe|curry|cuisine|dish|food|swad|snacks?|sweet|yoga|ayurved\w*|treatment|kathakali|kalari\w*|koodiyattam|minister|cm|secretary|election|vot\w*|inaugurat\w*|tableau|competition|contest|training|workshop|conference|meeting|campaign|challenge|testimonial|league|race|marathon|tournament|trophy|khelo|games|puja|pooja|chhath|pitri ?paksh\w*|navratr\w*|holi|diwali|deepavali|christmas|eid|ramadan|budget|scheme|yojana|award|wedding|biennale|mart|ttf|satte|expo|fair|day|strides of development|swadesh darshan|responsible tourism|package|packages|promo|teaser|trailer|episode|blog express|history of|story of|legend|craft|weav\w*|handloom|mural|folk|tales?|circuit|circuits|delegation|delegates|students?|boat race|vallam ?kali|aanayottam|ezhunnallath\w*|nercha|melam|aarattu|arattu|kodiyettu|bharani|vela|thalappoli|garba|aarti|arti|health|covid|safety|cleaning|cleanliness|clean|nishagandhi|concert|performance|artist|singer)\b|महोत्सव|उत्सव|मेला|मंत्री|सचिव|पितृपक्ष|छठ|पूजा|योजना|नवरात्र|सावन|श्रावणी|प्रतियोगिता|गीत|होली|दिवाली|दिवस|व्यंजन|स्वाद|चुनाव|मतदान|नृत्य|लोक', re.I)
FILL = re.compile(r'^(bihar( tourism)?|kerala( tourism)?|blissful bihar|incredible india|360° ?video.*|360 ?degree.*|(kerala|ernakulam|thrissur|kannur|malappuram|kollam|kottayam|palakkad|kozhikode|thiruvananthapuram|alappuzha|idukki|wayanad|kasaragod|pathanamthitta) temples?|shorts?|unesco.*|dream ?destinations?|#.*|kerala 365|.*must ?visit.*|beautiful unexplored places.*|unexplored.*|aerial view.*|drone.*|travel.*|god\W?s own country.*|a? ?world heritage site|बिहार( पर्यटन)?|things to do.*)$', re.I)

def fold(w):
    if re.search(r'[\u0900-\u0D7F]', w): return re.sub('[\u093c\u200c\u200d]', '', w).replace('ँ', 'ं').replace('न्', 'ं').replace('म्', 'ं')
    w = unicodedata.normalize('NFKD', w).encode('ascii', 'ignore').decode().lower(); w = re.sub(r"'s?$|[^a-z0-9]", '', w)
    for a, b in (('ph', 'f'), ('zh', 'l'), ('sh', 's'), ('th', 't'), ('dh', 'd'), ('bh', 'b'), ('kh', 'k'), ('gh', 'g'), ('ch', 'c'), ('jh', 'j'), ('ee', 'i'), ('oo', 'u'), ('ou', 'u'), ('w', 'v'), ('z', 's'), ('y', 'i')): w = w.replace(a, b)
    w = re.sub(r'(.)\1+', r'\1', w)
    return re.sub(r'(?<=[a-z]{3})[ah]+$', '', w)
TOK = re.compile(r"[\w\u0900-\u0D7F\u200c\u200d’']+")
words = lambda s: [x.replace('’', "'") for x in TOK.findall(s)]
low = lambda w: re.sub(r"'s?$", '', w.lower())
kinds_of = lambda w: WORD.get(low(w), set())
def core(name):
    """(own name, folded and without spaces; what it is) or None when nothing is its own."""
    ws, ks = [], set()
    for w in words(re.sub(r'\(.*?\)', ' ', name.split(',')[0])):
        k = kinds_of(w)
        if k: ks |= k
        elif low(w) not in HONOUR: ws.append(w)
    return ''.join(map(fold, ws)), ks, ws
def metres(a, b): return math.hypot((a[0] - b[0]) * 111200, (a[1] - b[1]) * 111200 * math.cos(math.radians(a[0])))

BORING = re.compile(r'\b(recipe|minister|secretary|president|governor|election|training|package|murmu|budget|tableau)\b|मंत्री|सचिव|राष्ट्रपति|पुष्पवर्षा|pushp warsha', re.I)
PLACES = ('district', 'city', 'town', 'village', 'suburb', 'locality', 'island', 'islet')
NOSIGHT = re.compile(r'gas station|branch|parking|hotel|food|hall|market|aquarium|distributary|stream|shop|guest|toilet|apartment|wayside|lodg|picnic|hostel|river|canal|water$|wetland', re.I)
class Gazetteer:
    def __init__(self, rows):
        self.sights, self.towns = collections.defaultdict(list), collections.defaultdict(list)
        self.districts = {(r['state'], fold(r['name'])): r['name'] for r in rows if r['kind'] == 'district'}
        for r in rows:
            at = (float(r['lat']), float(r['lon']))
            for n in r['names'].split('|'):
                if r['kind'] in PLACES:
                    k = ''.join(map(fold, words(re.sub(r'\b(district|municipality|city|island)\b|जिला', '', n, flags=re.I))))
                    if len(k) >= 3: self.towns[r['state'], k].append((r, at))
                    if r['kind'] not in ('island', 'islet'): continue
                if NOSIGHT.search(r['kind']) and not re.search(r'lake|falls|dam|backwater|hotel$', n, re.I): continue
                c, ks, ws = core(n)
                if r['kind'] in ('island', 'islet'): ks = {'island'}
                for w, k in (('beach', 'beach'), ('waterfall', 'falls'), ('dam', 'dam'), ('peak', 'hill'), ('viewpoint', 'hill'), ('museum', 'museum'), ('fort', 'fort'), ('palace', 'palace'), ('protected', 'wild'), ('national_park', 'wild'), ('reserve', 'wild'), ('sanctuary', 'wild'), ('lake', 'lake'), ('temple', 'temple'), ('church', 'church'), ('cave', 'cave'), ('hill', 'hill'), ('mountain', 'hill')):
                    if w in r['kind'].lower(): ks = ks | {k}
                if len(c) >= 4:
                    for k in ks: self.sights[r['state'], c, k].append((r, at, ws))

    def named(self, state, title):
        """Towns and districts that the title names, for telling two places of one name apart."""
        ws, out = words(title), []
        for n in (1, 2, 3):
            for i in range(len(ws) - n + 1):
                k = ''.join(map(fold, ws[i:i + n])); near = ' '.join(ws[i:i + n])
                if len(k) < 4 or not (near[0].isupper() or ord(near[0]) > 0x900 or ws[i - 1:i] == ['#']): continue
                for r, at in self.towns.get((state, k), []):
                    if r['kind'] in ('district', 'city', 'town'): out.append((r, at))
        return out

def spots(cands):
    """The same place from several lists is one place."""
    groups = []
    for c in sorted(cands, key=lambda c: c[0]['kind'] not in ('attraction', 'museum', 'district', 'city', 'town')):
        g = next((g for g in groups if metres(g[0][1], c[1]) < (6000 if c[0]['kind'] in PLACES or 'wild' in c[0]['names'].lower() or 'lake' in c[0]['names'].lower() else 1500)), None)
        g.append(c) if g else groups.append([c])
    return groups
def elsewhere(gaz, state, title, at, own):
    """The title also names some village or town, and every one of that name is far from this spot."""
    ws, mine = words(title), ''.join(map(fold, own))
    for n in (1, 2):
        for i in range(len(ws) - n + 1):
            part = ws[i:i + n]; k = ''.join(map(fold, part))
            if len(k) < 5 or not part[0][0].isupper() or all(low(x) in COMMON or low(x) in HONOUR or kinds_of(x) for x in part): continue
            if k in mine: continue
            if any(re.search(r'kerala|bihar|malabar|india|heritage|paradise', x, re.I) for x in part): continue
            c = gaz.towns.get((state, k))
            if c and min(metres(a, at) for r, a in c) > (70000 if any(r['kind'] == 'district' for r, _ in c) else 25000): return True
    return False
def fits(at, r, named):
    d = [n for n, _ in named if n['kind'] == 'district']; t = [(n, a) for n, a in named if n['kind'] != 'district']
    return any(n['name'] == r['district'] for n in d) or any(metres(a, at) < 25000 for _, a in t)

def by_hand():
    """sights.csv: well-known sights that the lists lack or name differently. The title column is a pattern, and may hold '|' itself."""
    out = []
    for line in open(os.path.join(here, 'sights.csv'), encoding='utf8').read().splitlines()[1:]:
        p = line.split('|'); state, (kind, lat, lon, reach, names), title = p[0], p[-5:], '|'.join(p[1:-5])
        out.append((state, re.compile(title, re.I), {'kind': kind, 'name': names.split('/')[0], 'names': names.replace('/', '|'), 'district': '', 'reach': int(reach)}, (float(lat), float(lon))))
    return out

def match(gaz, state, title):
    """-> [(place row, spot, all its names, why)], at most two, or []."""
    flat = re.sub(r'#(\w+)', lambda m: ' | ' + re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', m[1]) + ' | ', title)
    segs = [s.strip() for s in re.split(r'[|:,()"“”!?.\u0964]|\s[–—-]+\s|\s&\s|\band\b', flat) if s.strip()]
    hand = [(h[2], h[3]) for h in HAND if h[0] == state and h[1].search(title)]
    if hand: return [(row, at, row['names'].split('|'), 'hand') for row, at in hand] if len(hand) <= 2 and not BORING.search(title) else []
    named, found = gaz.named(state, flat), []
    for s in segs:
        ws = words(s)
        for i, w in enumerate(ws):
            for kind in kinds_of(w):
                best = None
                for a in range(max(0, i - 5), i):          # "Sree Padmanabhaswamy Temple"
                    own = [x for x in ws[a:i] if low(x) not in HONOUR and not kinds_of(x)]
                    if not own or len(own) != len([x for x in ws[a:i] if low(x) not in HONOUR and not (kinds_of(x) and kind in kinds_of(x))]): continue
                    c = gaz.sights.get((state, ''.join(map(fold, own)), kind))
                    if c: best = (own, c); break
                if not best:
                    own = [x for x in ws if low(x) not in HONOUR and not kinds_of(x)]  # "Church of St. Thomas, Palayur", "Dam Odhni"
                    c = gaz.sights.get((state, ''.join(map(fold, own)), kind)); best = (own, c) if c and len(own) > 0 else None
                if not best: continue
                own, c = best; plain = all(low(x) in COMMON for x in own); alone = spots(c)
                ok = [g for g in alone if fits(g[0][1], g[0][0], named)] if named else alone
                if plain and not [g for g in ok if named and any(metres(a, g[0][1]) < 8000 for n, a in named if n['kind'] != 'district')]: continue
                if named and not ok: continue          # it is somewhere else than the title says
                if len(ok) != 1 or elsewhere(gaz, state, flat, ok[0][0][1], own): continue
                # "Ambalappuzha Sreekrishna Temple" is not just any Krishna temple of that district
                before = ws[max(0, i - 7):i]; first = next((n for n, x in enumerate(before) if x == own[0]), 0)
                if plain and [x for x in before[:first] if low(x) not in HONOUR and not kinds_of(x) and x[0].isupper()]: continue
                found.append((ok[0], 'sight', len(own)))
    # long names of their own need no word for what they are: "Meesapulimala", "Jatayu Earth's Center"
    if not found:
        for s in segs[:2]:
            ws = [x for x in words(s) if low(x) not in HONOUR]
            if not ws or len(ws) > 4: continue
            k = ''.join(map(fold, ws)); c = [x for kind in KIND for x in gaz.sights.get((state, k, kind), [])]
            if len(k) < 7 or not c or all(low(x) in COMMON for x in ws) or gaz.towns.get((state, k)): continue
            alone = spots(c); ok = [g for g in alone if fits(g[0][1], g[0][0], named)] if named else alone
            if len(ok) == 1 and not elsewhere(gaz, state, flat, ok[0][0][1], ws): found.append((ok[0], 'name', len(ws))); break
    out = {}
    for g, why, n in found: out.setdefault((round(g[0][1][0], 2), round(g[0][1][1], 2)), (g, why))
    if len(out) > 2: return []
    if out:
        if BORING.search(title): return []
        return [(g[0][0], g[0][1], sorted({n for r, *_ in g for n in r['names'].split('|')}), why) for g, why in out.values()]
    # a sight that no list has, in a town or district that the title names apart: on the card of that town
    sight = any(kinds_of(w) for s in segs for w in words(s)) and not EVENT.search(title) and not BORING.search(title) and not re.search(r'\bhotel|bstdc|homestay|winner|contest', title, re.I)
    if sight and state == 'kerala' and any(kinds_of(w) & {'temple', 'church', 'mosque'} for s in segs for w in words(s)): sight = False   # too many, and the card of a city is no list of temples
    if sight:
        c = {fold(r['name']): (r, a) for s in segs for r, a in gaz.towns.get((state, ''.join(map(fold, words(s)))), []) if r['kind'] in ('district', 'city', 'town') and fold(r['name']) != 'kerala'}
        m = re.search(r'\b(?:in|of|at|near)\s+([A-Z]\w+)', flat) if not c else None
        if m: c = {fold(r['name']): (r, a) for r, a in gaz.towns.get((state, fold(m[1])), []) if r['kind'] in ('district', 'city', 'town')}
        one = {}
        for k, v in c.items():   # the same town in two scripts is one town
            if not any(metres(v[1], w[1]) < 25000 and v[0]['district'] == w[0]['district'] and (v[0]['kind'] == 'district') == (w[0]['kind'] == 'district') for w in one.values()): one[k] = v
        if all(v[0]['kind'] == 'district' for v in one.values()) and len({v[0]['district'] for v in one.values()} - {''}) == 1: one = dict(list(one.items())[:1])
        c = one
        if len(c) == 2: c = {k: v for k, v in c.items() if v[0]['kind'] != 'district'} or c   # "Rajgir | Nalanda"
        if len(c) == 1:
            k = next(iter(c)); every = [x for x in gaz.towns.get((state, k), []) if x[0]['kind'] in ('district', 'city', 'town')]
            head = min(every, key=lambda x: ('city', 'town', 'district').index(x[0]['kind'])) if every else next(iter(c.values())); return [(head[0], head[1], [head[0]['name'], *head[0]['names'].split('|')], 'in')]
    # a town, village or district, when the title starts with it and has nothing else in mind
    if EVENT.search(title) or not segs: return []
    rest = [s for s in segs if not FILL.match(s)]
    if not rest: return []
    head = re.sub(r'^(explore|discover|visit|experience|welcome to|a visit to|a day in|glimpses? of|beauty of|the beauty of|explore the beauty of|trip to|to|magical|beautiful|scenic|mesmeri[sz]ing|enchanting|evening in|morning in|village life in|life in|drone view of|aerial view of)\s+', '', rest[0], flags=re.I)
    k = ''.join(map(fold, words(head))); c = gaz.towns.get((state, k))
    if not c or len(k) < 4 or any(kinds_of(w) for s in rest for w in words(s)): return []
    alone = spots(c); others = [(r, a) for r, a in named if fold(r['name']) != fold(head)]
    ok = [g for g in alone if fits(g[0][1], g[0][0], others)] if others else alone
    if len(ok) > 1: ok = [g for g in ok if any(r['kind'] in ('district', 'city', 'town') for r, _ in g)] or ok
    if len(ok) != 1: # a district and its main town are one for this
        big = [g for g in ok if any(r['kind'] == 'district' for r, _ in g)]
        if not big: return []
        ok = big[:1] + [g for g in ok if g is not big[0] and metres(g[0][1], big[0][0][1]) < 60000 and any(r['kind'] in ('city', 'town') for r, _ in g)][:1]
    return [(g[0][0], g[0][1], sorted({n for r, _ in g for n in r['names'].split('|')}), 'area') for g in ok]

HAND = by_hand()

def main():
    rows = list(csv.DictReader(io.TextIOWrapper(gzip.open(os.path.join(here, 'gazetteer.csv.gz')), encoding='utf8')))
    gaz = Gazetteer(rows); chan = {c['c']: c for c in json.load(open(os.path.join(here, 'channels.json')))}
    f = os.path.join(here, 'no.json'); no = json.load(open(f)) if os.path.exists(f) else {}
    L = json.load(open(sys.argv[1]))['videos']; out, lines = [], []
    for v in L:
        if v['v'] in no or not 8 <= v['s'] <= 1800: continue
        for r, at, names, why in match(gaz, chan[v['c']]['state'], v['t']):
            out.append({**v, 'lat': at[0], 'lon': at[1], 'kind': r['kind'], 'name': r['name'], 'names': names, 'why': why, 'reach': r.get('reach', 0)})
            lines.append(f"{v['v']} {why:5} {r['kind'][:12]:12} {r['name'][:34]:34} [{r['district'][:10]}] <- {v['t'][:105]}")
    if len(sys.argv) > 3: open(sys.argv[3], 'w').write('\n'.join(sorted(lines, key=lambda x: (x[12:17], x[31:65]))))
    at = json.load(open(sys.argv[1]))['at']; groups = collections.defaultdict(list)
    for o in out: groups[chan[o['c']]['state'], o['kind'] in PLACES, round(o['lat'], 3), round(o['lon'], 3), o['name'] if o['kind'] in PLACES else ''].append(o)
    os.makedirs(sys.argv[2], exist_ok=True); n = 0
    for st in sorted({c['state'] for c in chan.values()}):
        places = []
        for (s, area, *_), vs in sorted(groups.items(), key=lambda g: str(g[0])):
            if s != st: continue
            # best first: about the place itself, no festival, neither seconds long nor a film, newest
            vs.sort(key=lambda o: (o['why'] == 'in', bool(EVENT.search(o['t'])), not 25 <= o['s'] <= 600, [-int(x) for x in o['y'].split('-')]))
            k, kind = [], vs[0]['kind']
            for o in vs:
                if not any(words(o['t'])[:4] == words(x['t'])[:4] for x in k): k.append(o)
            k = k[:4]; n += len(k)
            reach = vs[0]['reach'] or {'district': 60000, 'city': 15000, 'town': 9000}.get(kind, 5000 if area else 15000 if re.search(r'reserve|protected|wild|lake|water$|island', kind) else 1500)
            names = [x for x in dict.fromkeys(x for o in vs for x in [o['name'], *o['names']]) if len(x) < 90][:12]
            places.append({'la': vs[0]['lat'], 'lo': vs[0]['lon'], 'r': reach, **({'a': 1} if area else {'k': next((x for x in ('beach', 'waterfall', 'temple', 'peak', 'hill', 'dam', 'museum', 'fort', 'palace', 'park', 'island', 'church', 'cave', 'lake') if x in kind), '')}), 'n': names, 'v': [[o['v'], o['t'], o['s'], int(o['y'][:4]), o['c']] for o in k]})
        json.dump({'at': at, 'by': {c['c']: c['name'] for c in chan.values() if c['state'] == st}, 'places': places}, open(os.path.join(sys.argv[2], f'{st}.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
        print(st, len(places), 'places')
    print(len(L), 'videos,', len({o['v'] for o in out}), 'matched,', n, 'shown', collections.Counter(o['why'] for o in out))
    if len(L) < 100 or n < 50: sys.exit('Too little: the old files stay')
if __name__ == '__main__': main()
