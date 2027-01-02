#!/usr/bin/env python3
"""Which place is a tourism video about? Only from its title, and only when that is clear; everything else is left out.

  python3 videos/match.py list.json <folder for the result> [review.txt]

A video belongs to a sight when the title has the sight's own name next to what it is ("Thangassery Beach", "माँ मुंडेश्वरी
मंदिर"), and there is one such place, or the title also names the town or district it is in. It belongs to a town, village or
district when the title starts with that name and is about nothing else. Festivals, food, songs, speeches and the like are no
videos of a place, except in the name of a temple or church. no.json: what a person looked at and turned down."""
import csv, gzip, io, json, math, os, re, sys, unicodedata, collections
here = os.path.dirname(os.path.abspath(__file__))
KIND = {
 'temple': 'temple mandir mandirs kovil kshetram kshethram kavu devasthan devasthanam dham मंदिर मन्दिर धाम ക്ഷേത്രം temples koil thirukovil devalaya devalayam devalay deul deula gudi basadi basti jinalaya derasar mandira mandiram devasthana devghar gompa ಮಂದಿರ ದೇವಸ್ಥಾನ ದೇವಾಲಯ கோயில் கோவில் ఆలయం దేవాలయం మందిరం મંદિર মন্দির ମନ୍ଦିର ਮੰਦਰ मंदिरा मंदिरे', 'church': 'church basilica cathedral forane shrine palli ചർച്ച് churches chapel', 'mosque': 'mosque masjid dargah mazar juma palli maqbara मस्जिद दरगाह मजार ziyarat imambara',
 'synagogue': 'synagogue', 'gurudwara': 'gurudwara gurdwara sahib गुरुद्वारा gurudwaras ਗੁਰਦੁਆਰਾ', 'falls': 'waterfall waterfalls falls jharna jalprapat vellachattam जलप्रपात झरना വെള്ളച്ചാട്ടം dhabdhaba dhabdaba jalapatham jalapatam jalpath dhara prapat ಜಲಪಾತ ଜଳପ୍ରପାତ ધોધ धबधबा జలపాతం', 'beach': 'beach ബീച്ച് beaches ಬೀಚ್ બીચ', 'dam': 'dam barrage बांध डैम dams reservoir jalashay jalasaya ಅಣೆಕಟ್ಟು', 'lake': 'lake jheel jhil pokhar pond talab tal kayal chira झील पोखर तालाब lakes taal tso cheruvu kere eri beel sarovar reservoir pat ಕೆರೆ તળાવ सरोवर ताल',
 'hill': 'hill hills peak pahad parvat mala para mudi rock pahar viewpoint point पहाड़ी पहाड़ पर्वत हिल betta gudda konda tekdi tibba tila pass ಬೆಟ್ಟ', 'museum': 'sangrahalaya sangrahalay vastusangrahalaya museum planetarium gallery संग्रहालय म्यूजियम museums સંગ્રહાલય', 'palace': 'palace kottaram mahal महल पैलेस പാലസ് palaces haveli rajbari rajwada vilas bhawan wada havelis ಅರಮನೆ', 'fort': 'fort kotta kila qila garh किला ഫോർട്ട് forts durga durg qilla killa kille gad fortress ಕೋಟೆ કિલ્લો दुर्ग', 'cave': 'cave caves gufa गुफा गुफाएं guha leni lena ಗುಹೆ गुंफा लेणी', 'stupa': 'stupa pagoda स्तूप chorten',
 'park': 'park garden gardens udyan पार्क उद्यान baug bagh vatika', 'wild': 'sanctuary reserve wildlife safari अभयारण्य सफारी abhayaranya zoo', 'island': 'island islands thuruthu thuruth dweep', 'bridge': 'bridge palam setu सेतु पुल pul', 'lighthouse': 'lighthouse', 'ghat': 'ghat ghats घाट', 'tomb': 'tomb makbara maqbara मकबरा', 'math': 'math mutt ashram monastery monastry vihar mahavihara मठ आश्रम gompa gonpa monasteries vihara xatra satra', 'ruins': 'ruins university mahavihara खंडहर विश्वविद्यालय archaeological remains', 'pillar': 'pillar stambh स्तंभ', 'kund': 'kund spring springs कुंड kunda pushkarni teertha tirth', 'memorial': 'memorial smarak bhavan bhawan house स्मारक भवन chhatri chhatris samadhi cenotaph', 'boat': 'backwaters backwater', 'well': 'stepwell baori baoli bawdi baori vav bawari बावड़ी વાવ', 'valley': 'valley ghati घाटी', 'gate': 'gate darwaza',
}
WORD = collections.defaultdict(set)
for k, ws in KIND.items():
    for w in ws.split(): WORD[w].add(k)
HONOUR = set('sree sri shri shree shrimad baba maa ma mata devi lord the of at in holy great st saint major mar swami thiru maha old new ancient historic famous national माँ मां बाबा श्री माता देवी'.split())
COMMON = set('shiva siva shiv vishnu krishna durga kali bhagavathy bhagavathi bhagavati bhagwati bhadrakali ganapathy ganapathi ganesh hanuman rama ram ayyappa subrahmanya subramanya murugan sastha shastha mahadeva mahadev narasimha sun surya jain jama juma mary marys george georges antony thomas sebastian joseph johns john peter paul csi catholic orthodox syrian marthoma jacobite roman dharmasastha dharmashastha sreekrishna padmanabha syro malabar lady our city town central public children childrens childrens district state national view sunset eco gandhi nehru ambedkar hill rock river water big small first best top beautiful hidden oldest floating glass hanging boat sea wind tea spice village temple forest tiger elephant bird wildlife buddha buddhist peace shanti world heritage south north east west lakshmi laxmi mahalakshmi mahalaxmi laxminarayan lakshminarayan radha balaji venkateswara venkateshwara venkatesh jagannath bhairav bhairavnath vaishno gayatri santoshi shani sai saibaba iskcon parvati saraswati renuka yellamma amman mariamman vinayak vinayagar siddhivinayak narayan narayana perumal anjaneya hanumanji bajrang rameshwar nath amba ambika chamunda sita lakshman guru nanak singh raja rani royal golden green blue black white red paintings painting art arts tribal sharda shitala kedareshwar jungle jeep himalayan himalaya lotus rose butterfly jyotirling jyotirlinga jyotirlingas shaktipeeth film theme historical snow sun moon star adventure water sunrise war independence freedom tribal science regional national government govt state railway कृष्ण शिव दुर्गा काली हनुमान राम सूर्य जैन बुद्ध महादेव'.split())
EVENT = re.compile(r'\b(festival|fest|mela|mahotsav\w*|utsav\w*|ulsavam|pooram|perunnal|onam|theyyam|theyyams|thira|padayani|mudiyettu|dance|music|song|songs|recipe|curry|cuisine|dish|food|swad|snacks?|sweet|yoga|ayurved\w*|treatment|kathakali|kalari\w*|koodiyattam|minister|cm|secretary|election|vot\w*|inaugurat\w*|tableau|competition|contest|training|workshop|conference|meeting|campaign|challenge|testimonial|league|race|marathon|tournament|trophy|khelo|games|puja|pooja|chhath|pitri ?paksh\w*|navratr\w*|holi|diwali|deepavali|christmas|eid|ramadan|budget|scheme|yojana|award|wedding|biennale|mart|ttf|satte|expo|fair|day|strides of development|swadesh darshan|responsible tourism|package|packages|promo|teaser|trailer|episode|blog express|history of|story of|legend|craft|weav\w*|handloom|mural|folk|tales?|circuit|circuits|delegation|delegates|students?|boat race|vallam ?kali|aanayottam|ezhunnallath\w*|nercha|melam|aarattu|arattu|kodiyettu|bharani|vela|thalappoli|garba|aarti|arti|health|covid|safety|cleaning|cleanliness|clean|nishagandhi|concert|performance|artist|singer)\b|महोत्सव|उत्सव|मेला|मंत्री|सचिव|पितृपक्ष|छठ|पूजा|योजना|नवरात्र|सावन|श्रावणी|प्रतियोगिता|गीत|होली|दिवाली|दिवस|व्यंजन|स्वाद|चुनाव|मतदान|नृत्य|लोक|\b(\w*utsav\w*|utsavam|live|speech|interview|day ?-?\d+|road ?show|summit|conclave|launch\w*|g20|jayanti|diwas|parv|kumbh|carnival|invest\w*|winners?|regist\w*|recruit\w*|webinar|exhibition|fashion|anthem|tvc|delicac\w*|chaat|saree|sari|silk|pottery|jatara|bathukamma|bihu|hornbill|sangai|losar|teej|gangaur|chaturthi|duss?[ea]h?ra|dasara|janmashtami|shivratri|ra[t]h ?yatra|republic|countdown|highlights|after ?movie|celebrat\w*|wishes|greetings|happy|quiz|band|singing|jeweller?y|embroidery|bangles?|leheriya|block ?print\w*|painting|toys?|tribe|tribes|testimonials?|tourists? (from|feedback|review)|visitors?|property|properties|resorts?|hotels?|homestays?|eco retreat|tent city|guest ?house|haritha|booking|offers?)\b|मेळ|उत्सव|जयंती|दर्शन यात्रा', re.I)
FILL = re.compile(r'^(bihar( tourism)?|kerala( tourism)?|blissful bihar|incredible india|360° ?video.*|360 ?degree.*|(kerala|ernakulam|thrissur|kannur|malappuram|kollam|kottayam|palakkad|kozhikode|thiruvananthapuram|alappuzha|idukki|wayanad|kasaragod|pathanamthitta) temples?|shorts?|unesco.*|dream ?destinations?|#.*|kerala 365|.*must ?visit.*|beautiful unexplored places.*|unexplored.*|aerial view.*|drone.*|travel.*|god\W?s own country.*|a? ?world heritage site|बिहार( पर्यटन)?|things to do.*)$', re.I)

STATES = {'andaman_nicobar': 'andaman nicobar', 'dadra_nagar_haveli_daman_diu': 'daman diu silvassa', 'jammu_and_kashmir': 'jammu kashmir', 'andhra_pradesh': 'andhra', 'arunachal_pradesh': 'arunachal', 'himachal_pradesh': 'himachal', 'madhya_pradesh': 'madhyapradesh madhya', 'uttar_pradesh': 'uttarpradesh', 'tamil_nadu': 'tamilnadu tamil', 'west_bengal': 'westbengal bengal', 'odisha': 'odisha orissa'}
SPACED = re.compile(r'(madhya|uttar|west|tamil|andhra|arunachal|himachal)\s+(pradesh|bengal|nadu)', re.I)
def about(title):
    """The states that a title names, for a channel of all India."""
    t = SPACED.sub(lambda m: m[1] + m[2], title).lower()
    return [s for s in ALL if any(re.search(rf'(?<![a-z]){w}(?=tourism|[^a-z]|$)', t) for w in STATES.get(s, s.replace('_', ' ')).split())]
def filler(seg, state):
    """A part of the title that names the state, the series or the channel, and no place."""
    k = key(words(seg))
    return bool(FILL.match(seg)) or 'turism' in k or 'travel' in k or any(fold(w) in k for w in STATES.get(state, state.replace('_', '')).split()) or k in ('india', 'indi', 'incredibleindi', 'natur', 'sorts', 'rils', 'explor', 'vacation', 'viral', 'trending', 'vanderlust', 'heritag', 'histori', 'hidenem', 'dekoapnades', 'mptourism')

def fold(w):
    if re.search(r'[\u0900-\u0D7F]', w): return re.sub('[\u093c\u200c\u200d]', '', w).replace('ँ', 'ं').replace('न्', 'ं').replace('म्', 'ं')
    w = unicodedata.normalize('NFKD', w).encode('ascii', 'ignore').decode().lower(); w = re.sub(r"'s?$|[^a-z0-9]", '', w)
    for a, b in (('ph', 'f'), ('zh', 'l'), ('sh', 's'), ('th', 't'), ('dh', 'd'), ('bh', 'b'), ('kh', 'k'), ('gh', 'g'), ('ch', 'c'), ('jh', 'j'), ('ee', 'i'), ('oo', 'u'), ('ou', 'u'), ('w', 'v'), ('z', 's'), ('y', 'i')): w = w.replace(a, b)
    w = re.sub(r'(.)\1+', r'\1', w)
    return re.sub(r'(?<=[a-z]{3})[ah]+$', '', w)
def key(ws): return re.sub(r'(?<=[a-z]{5})[aeiou]$', '', ''.join(map(fold, ws)))   # "Bodh Gaya" and "Bodhgaya", "Chitrakot" and "Chitrakote"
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
    return key(ws), ks, ws
def metres(a, b): return math.hypot((a[0] - b[0]) * 111200, (a[1] - b[1]) * 111200 * math.cos(math.radians(a[0])))

BORING = re.compile(r'\b(speech|MPT|couple from|in love with|is mesmeri[sz]ed|m(r|s|rs)\.|has this message|full video|\w*ke ?kisse|buffet|stage play|thrown open|mla|mlc|garu|collector|hon\W?ble|interview|testimonials?|press|g20|concert|summit|conclave|inaugurat\w*|curtain raiser|road ?show|resorts?|hotels?|homestays?|property|properties|haritha|guest ?house|package|registration|tourists? from|visited|ipl|recipe|minister|secretary|president|governor|election|training|package|murmu|budget|tableau)\b|मंत्री|सचिव|राष्ट्रपति|पुष्पवर्षा|pushp warsha', re.I)
NO_NAME = re.compile(r'western ghats?|eastern ghats?|coconut|fish market|water ?sports|play ?ground|folklore|heritage walk|light (and|&) sound|boating|parasailing|view ?point$|selfie|jungle safari$|incredible india', re.I)   # names on the map that are no name of one place
PERSON = re.compile(r'^((chh?atrapati )?shivaji( maharaj)?|mahatma gandhi|sardar (vallabhbhai )?patel|maharana pratap|rabindranath( tagore)?|swami vivekanand\w*|guru (gobind|nanak|tegh)\b.*|(babasaheb )?ambedkar|lord \w+|birsa munda|rani (laxmi|lakshmi) ?bai|tipu sultan|subhas\w* ?ch.*|narendra modi|lal bahadur.*|ahilya\w*( devi)?( holkar)?|sant \w+|gautam\w* buddh?a?)$', re.I)   # a statue or park of that name is not what the title means
NO_TOWN = {'tanki', 'rains', 'rain', 'sonar', 'hils', 'hom', 'paradis', 'bac', 'bridg', 'nature', 'islan'}   # "Thank you", "Rains"
PLACES = ('district', 'city', 'town', 'village', 'suburb', 'locality', 'island', 'islet')
NOSIGHT = re.compile(r'gas station|branch|parking|hotel|food|hall|market|aquarium|distributary|stream|shop|guest|toilet|apartment|wayside|lodg|picnic|hostel|river|canal|water$|wetland', re.I)
class Gazetteer:
    """The places of one state."""
    def __init__(self, rows, state):
        self.sights, self.towns = collections.defaultdict(list), collections.defaultdict(list)
        own_state = re.compile('|'.join(w.replace('pradesh', r'\s?pradesh').replace('bengal', r'\s?bengal').replace('nadu', r'\s?nadu') for w in STATES.get(state, state.replace('_', ' ')).split()) + r'|pradesh|tourism', re.I)
        for r in rows:
            at = (float(r['lat']), float(r['lon']))
            for n in r['names'].split('|'):
                if r['kind'] in PLACES:
                    k = key(words(re.sub(r'\b(district|municipality|city|island)\b|जिला', '', n, flags=re.I)))
                    if len(k) >= 3 and k not in NO_TOWN: self.towns[k].append((r, at))
                    if r['kind'] not in ('island', 'islet'): continue
                if NO_NAME.search(n) or NOSIGHT.search(r['kind']) and not re.search(r'lake|falls|dam|backwater|hotel$', n, re.I): continue
                if own_state.search(n) and len(''.join(x for x in core(own_state.sub(' ', n))[2] if low(x) not in COMMON)) < 4: continue   # "Temples of Andhra Pradesh"
                c, ks, ws = core(n)
                if r['kind'] in ('island', 'islet'): ks = {'island'}
                for w, k in (('beach', 'beach'), ('waterfall', 'falls'), ('dam', 'dam'), ('peak', 'hill'), ('viewpoint', 'hill'), ('museum', 'museum'), ('fort', 'fort'), ('palace', 'palace'), ('protected', 'wild'), ('national_park', 'wild'), ('reserve', 'wild'), ('sanctuary', 'wild'), ('lake', 'lake'), ('temple', 'temple'), ('church', 'church'), ('cave', 'cave'), ('hill', 'hill'), ('mountain', 'hill'), ('monastery', 'math'), ('gurudwara', 'gurudwara'), ('mosque', 'mosque'), ('zoo', 'wild'), ('glacier', 'glacier'), ('valley', 'valley'), ('tomb', 'tomb'), ('mausoleum', 'tomb'), ('mpass', 'hill'), ('pass', 'hill'), ('bridge', 'bridge'), ('lighthouse', 'lighthouse'), ('stupa', 'stupa'), ('park', 'park'), ('garden', 'park'), ('castle', 'palace'), ('saddle', 'hill')):
                    if w in r['kind'].lower(): ks = ks | {k}
                if r['kind'] == 'attraction' and not core(n)[1] and len(c) >= 6: ks = ks | {'other'}
                if not ks and re.search(r'attraction|archaeolog|monument|ruins|city_gate|heritage|asi|listed', r['kind'], re.I): ks = {'other'}   # "Charminar": only by its whole name
                if len(c) >= 3:
                    for k in ks: self.sights[c, k].append((r, at, ws))

    def named(self, title):
        """Towns and districts that the title names, for telling two places of one name apart."""
        ws, out = words(title), []
        for n in (1, 2, 3):
            for i in range(len(ws) - n + 1):
                k = key(ws[i:i + n]); near = ' '.join(ws[i:i + n])
                if len(k) < 4 or not (near[0].isupper() or ord(near[0]) > 0x900 or ws[i - 1:i] == ['#']): continue
                for r, at in self.towns.get(k, []):
                    if r['kind'] in ('district', 'city', 'town'): out.append((r, at))
        return out

def spots(cands, plain=False):
    """The same place from several lists is one place. The lists put it up to some kilometres apart; that is trusted for a name of its own, not for one more Shiva temple."""
    groups = []
    for c in sorted(cands, key=lambda c: c[0]['kind'] not in ('attraction', 'museum', 'district', 'city', 'town')):
        g = next((g for g in groups if metres(g[0][1], c[1]) < (6000 if c[0]['kind'] in PLACES or re.search('wild|lake|park|reserve|sanctuary|protected|valley', (c[0]['names'] + c[0]['kind']).lower()) or not plain else 1500) or re.search('park|reserve|sanctuary|protected|dam|lake|water', g[0][0]['kind']) and re.search('park|reserve|sanctuary|protected|dam|lake|water', c[0]['kind']) and not plain and metres(g[0][1], c[1]) < 20000), None)
        g.append(c) if g else groups.append([c])
    return groups
def elsewhere(gaz, state, title, at, own):
    """The title also names some village or town, and every one of that name is far from this spot."""
    ws, mine = words(title), key(own)
    for n in (1, 2):
        for i in range(len(ws) - n + 1):
            part = ws[i:i + n]; k = key(part)
            if len(k) < 5 or not part[0][0].isupper() or all(low(x) in COMMON or low(x) in HONOUR or kinds_of(x) for x in part): continue
            if k in mine: continue
            if any(re.search(r'kerala|bihar|malabar|india|heritage|paradise|tourism|pradesh', x, re.I) or filler(x, state) for x in part): continue
            c = gaz.towns.get(k)
            if c and min(metres(a, at) for r, a in c) > (70000 if any(r['kind'] == 'district' for r, _ in c) else 25000): return True
    return False
def best_of(groups, named, plain=False):
    """Several places of one name: the one in the town that the title names, or the only one that the world knows under that name."""
    if len(groups) < 2: return groups
    towns = [a for n, a in named if n['kind'] != 'district']
    if towns:
        near = [g for g in groups if any(metres(a, g[0][1]) < 6000 for a in towns)]
        if len(near) == 1: return near
    if plain: return groups
    fame = sorted(((max(len(r['names'].split('|')) for r, *_ in g), i) for i, g in enumerate(groups)), reverse=True)
    return [groups[fame[0][1]]] if fame[0][0] >= 5 and fame[1][0] <= 2 else groups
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
    title = unicodedata.normalize('NFKC', title)
    flat = re.sub(r'#(\w+)', lambda m: ' | ' + re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', m[1]) + ' | ', title)
    segs = [s.strip() for s in re.split(r'[|:,()"“”!?.\u0964]|\s[–—-]+\s|\s&\s|\band\b', flat) if s.strip()]
    hand = [(h[2], h[3]) for h in HAND if h[0] == state and h[1].search(title)]
    if hand: return [(row, at, row['names'].split('|'), 'hand') for row, at in hand] if len(hand) <= 2 and not BORING.search(title) else []
    named, found = gaz.named(flat), []
    for s in segs:
        ws = words(s)
        for i, w in enumerate(ws):
            for kind in kinds_of(w):
                best = None
                for a in range(max(0, i - 5), i):          # "Sree Padmanabhaswamy Temple"
                    own = [x for x in ws[a:i] if low(x) not in HONOUR and not kinds_of(x)]
                    if not own or len(own) != len([x for x in ws[a:i] if low(x) not in HONOUR and not (kinds_of(x) and kind in kinds_of(x))]): continue
                    c = gaz.sights.get((key(own), kind))
                    if not c and len(own) == 1 and not low(own[0]) in COMMON: c = gaz.sights.get((key(own), 'other'))   # "Rushikonda Beach", on the map only "Rushikonda"
                    if c: best = (own, c); break
                if not best:
                    own = [x for x in ws if low(x) not in HONOUR and not kinds_of(x)]  # "Church of St. Thomas, Palayur", "Dam Odhni"
                    c = gaz.sights.get((key(own), kind)); best = (own, c) if c and len(own) > 0 else None
                if not best: continue
                own, c = best; plain = all(low(x) in COMMON for x in own); alone = spots(c, plain)
                ok = [g for g in alone if fits(g[0][1], g[0][0], named)] if named else alone
                if plain and not [g for g in ok if named and any(metres(a, g[0][1]) < 8000 for n, a in named if n['kind'] != 'district')]: continue
                if named and not ok: continue          # it is somewhere else than the title says
                ok = best_of(ok, named, plain)
                if len(ok) != 1 or elsewhere(gaz, state, flat, ok[0][0][1], own): continue
                # "Ambalappuzha Sreekrishna Temple" is not just any Krishna temple of that district
                before = ws[max(0, i - 7):i]; first = next((n for n, x in enumerate(before) if x == own[0]), 0)
                if plain and [x for x in before[:first] if low(x) not in HONOUR and not kinds_of(x) and x[0].isupper()]: continue
                found.append((ok[0], 'sight' if s is segs[0] or len(segs) > 1 and s is segs[1] and filler(segs[0], state) else 'also', len(own)))
    # long names of their own need no word for what they are: "Meesapulimala", "Statue of Unity", "Charminar at night"
    if not found and not EVENT.search(title):
        for s in segs[:3]:
            ws = [x for x in words(s) if low(x) not in HONOUR]; hit = None
            for n in range(min(4, len(ws)), 0, -1):
                for i in range(len(ws) - n + 1):
                    part = ws[i:i + n]; k = key(part); whole = n == len(ws)
                    if len(k) < (7 if whole else 9) or not (part[0][0].isupper() or ord(part[0][0]) > 0x900) or all(low(x) in COMMON or kinds_of(x) for x in part) or gaz.towns.get(k): continue
                    if not whole and not [x for x in part if low(x) not in COMMON and not kinds_of(x) and not gaz.towns.get(key([x]))]: continue   # only "Ahmedabad City"
                    if NO_NAME.search(' '.join(part)) or PERSON.match(' '.join(part)): continue
                    said = {k for x in words(s) for k in kinds_of(x)}
                    c = [x for kind in (*(k for k in KIND if k not in ('bridge', 'gate', 'memorial', 'ghat')), 'other', 'glacier') for x in gaz.sights.get((k, kind), []) if not said or kind in said or kind == 'other']
                    if {kind for kind in KIND if (k, kind) in gaz.sights} - {'museum'}: c = [x for x in c if 'museum' not in (x[0]['kind'] + x[0]['name']).lower()]   # the park, not the museum of the park
                    if not c: continue
                    alone = spots(c); ok = [g for g in alone if fits(g[0][1], g[0][0], named)] if named else alone
                    ok = best_of(ok, named)
                    if len(ok) == 1 and not elsewhere(gaz, state, flat, ok[0][0][1], part): hit = (ok[0], 'name' if whole else 'part', n); break
                if hit: break
            if hit: found.append(hit); break
    out = {}
    for g, why, n in found: out.setdefault((round(g[0][1][0], 2), round(g[0][1][1], 2)), (g, why))
    if len(out) > 2: return []
    if out:
        if BORING.search(title): return []
        return [(g[0][0], g[0][1], sorted({n for r, *_ in g for n in r['names'].split('|')}), why) for g, why in out.values()]
    # a sight that no list has, in a town or district that the title names apart: on the card of that town
    sight = any(kinds_of(w) for s in segs for w in words(s)) and not EVENT.search(title) and not BORING.search(title) and not re.search(r'\bhotel|bstdc|homestay|winner|contest', title, re.I)
    if sight and state != 'bihar' and any(kinds_of(w) & {'temple', 'church', 'mosque'} for s in segs for w in words(s)): sight = False   # too many, and the card of a city is no list of temples
    if sight:
        c = {key(words(r['name'])): (r, a) for s in segs for r, a in gaz.towns.get(key(words(s)), []) if r['kind'] in ('district', 'city', 'town') and not filler(r['name'], state)}
        m = re.search(r'\b(?:in|of|at)\s+([A-Z]\w+)', flat) if not c else None
        if m: c = {key(words(r['name'])): (r, a) for r, a in gaz.towns.get(key([m[1]]), []) if r['kind'] in ('district', 'city', 'town')}
        one = {}
        for k, v in c.items():   # the same town in two scripts is one town
            if not any(metres(v[1], w[1]) < 25000 and v[0]['district'] == w[0]['district'] and (v[0]['kind'] == 'district') == (w[0]['kind'] == 'district') for w in one.values()): one[k] = v
        if all(v[0]['kind'] == 'district' for v in one.values()) and len({v[0]['district'] for v in one.values()} - {''}) == 1: one = dict(list(one.items())[:1])
        c = one
        if len(c) == 2: c = {k: v for k, v in c.items() if v[0]['kind'] != 'district'} or c   # "Rajgir | Nalanda"
        if len(c) == 1:
            k = next(iter(c)); every = [x for x in gaz.towns.get(k, []) if x[0]['kind'] in ('district', 'city', 'town')]
            head = min(every, key=lambda x: ('city', 'town', 'district').index(x[0]['kind'])) if every else next(iter(c.values())); return [(head[0], head[1], [head[0]['name'], *head[0]['names'].split('|')], 'in')]
    # a town, village or district, when the title starts with it and has nothing else in mind
    if EVENT.search(title) or not segs: return []
    rest = [s for s in segs if not filler(s, state)]
    if not rest: return []
    head = re.sub(r'^(explore|discover|visit|experience|welcome to|a visit to|a day in|glimpses? of|beauty of|the beauty of|explore the beauty of|trip to|to|magical|beautiful|scenic|mesmeri[sz]ing|enchanting|evening in|morning in|village life in|life in|must[- ]see attractions of|places to visit in|best places to visit in|top places to visit in|things to do in|top attractions (?:of|in)|escape to|escape|a trip to|journey to|tour of|come to|exploring|drone view of|aerial view of)\s+', '', rest[0], flags=re.I)
    k = key(words(head)); c = gaz.towns.get(k)
    if not c or len(k) < 4 or any(kinds_of(w) for s in rest for w in words(s)): return []
    alone = spots(c); others = [(r, a) for r, a in named if key(words(r['name'])) != key(words(head))]
    ok = [g for g in alone if fits(g[0][1], g[0][0], others)] if others else alone
    if len(ok) > 1: ok = [g for g in ok if any(r['kind'] in ('district', 'city', 'town') for r, _ in g)] or ok
    if len(ok) != 1: # a district and its main town are one for this
        big = [g for g in ok if any(r['kind'] == 'district' for r, _ in g)]
        if not big: return []
        ok = big[:1] + [g for g in ok if g is not big[0] and metres(g[0][1], big[0][0][1]) < 60000 and any(r['kind'] in ('city', 'town') for r, _ in g)][:1]
    return [(g[0][0], g[0][1], sorted({n for r, _ in g for n in r['names'].split('|')}), 'area') for g in ok]

def what(kind, names):
    """What the place is, for the app: from the lists' own word for it, else from its names."""
    told = ('beach', 'waterfall', 'temple', 'peak', 'hill', 'dam', 'museum', 'fort', 'palace', 'park', 'island', 'church', 'cave', 'lake', 'bridge', 'stupa', 'monastery', 'mosque')
    k = next((x for x in told if x in kind), '')
    if k: return k
    n = collections.Counter(k for x in names for w in words(x) for k in kinds_of(w)).most_common(1)
    return {'falls': 'waterfall', 'math': 'monastery'}.get(n[0][0], n[0][0]) if n and {'falls': 'waterfall', 'math': 'monastery'}.get(n[0][0], n[0][0]) in told else ''
HAND = by_hand()
ALL = sorted(f[:-7] for f in os.listdir(os.path.join(here, 'places')) if f.endswith('.csv.gz')) if os.path.isdir(os.path.join(here, 'places')) else []

def main():
    gaz = {}
    def places_of(state):
        if state not in gaz: gaz[state] = Gazetteer(list(csv.DictReader(io.TextIOWrapper(gzip.open(os.path.join(here, 'places', f'{state}.csv.gz')), encoding='utf8'))), state)
        return gaz[state]
    chan = {c['c']: c for c in json.load(open(os.path.join(here, 'channels.json')))}
    f = os.path.join(here, 'no.json'); no = json.load(open(f)) if os.path.exists(f) else {}
    L = json.load(open(sys.argv[1]))['videos']; out, lines = [], []
    for v in L:
        if v['v'] in no or not 8 <= v['s'] <= 1800: continue
        own = chan[v['c']]['state']; states = [own] if own != '*' else about(v['t'])
        if len(states) != 1: continue
        for r, at, names, why in match(places_of(states[0]), states[0], v['t']):
            out.append({**v, 'state': states[0], 'lat': at[0], 'lon': at[1], 'kind': r['kind'], 'name': r['name'], 'names': names, 'why': why, 'reach': r.get('reach', 0)})
            lines.append(f"{states[0]}\t{v['v']} {why:5} {r['kind'][:12]:12} {r['name'][:34]:34} [{r['district'][:10]}] <- {v['t'][:105]}")
    if len(sys.argv) > 3: open(sys.argv[3], 'w').write('\n'.join(sorted(lines, key=lambda x: (x.split('\t')[0], x.split('\t')[1][12:17], x.split('\t')[1][31:65]))))
    at = json.load(open(sys.argv[1]))['at']; groups = collections.defaultdict(list)
    for o in out: groups[o['state'], o['kind'] in PLACES, round(o['lat'], 3), round(o['lon'], 3), o['name'] if o['kind'] in PLACES else ''].append(o)
    os.makedirs(sys.argv[2], exist_ok=True); n = 0
    for st in sorted({o['state'] for o in out}):
        places = []
        for (s, area, *_), vs in sorted(groups.items(), key=lambda g: str(g[0])):
            if s != st: continue
            # best first: about the place itself, no festival, neither seconds long nor a film, newest
            vs.sort(key=lambda o: (o['why'] in ('in', 'also', 'part'), bool(EVENT.search(o['t'])), not 25 <= o['s'] <= 600, [-int(x) for x in o['y'].split('-')]))
            k, kind = [], vs[0]['kind']
            for o in vs:
                if not any(words(o['t'])[:4] == words(x['t'])[:4] for x in k): k.append(o)
            k = k[:4]; n += len(k)
            reach = vs[0]['reach'] or {'district': 60000, 'city': 15000, 'town': 9000}.get(kind, 5000 if area else 15000 if re.search(r'reserve|protected|wild|lake|water$|island', kind) else 1500)
            names = [x for x in dict.fromkeys(x for o in vs for x in [o['name'], *o['names']]) if len(x) < 90][:12]
            places.append({'la': vs[0]['lat'], 'lo': vs[0]['lon'], 'r': reach, **({'a': 1} if area else {'k': what(kind, names)}), 'n': names, 'v': [[o['v'], o['t'], o['s'], int(o['y'][:4]), o['c']] for o in k]})
        json.dump({'at': at, 'by': {c['c']: c['name'] for c in chan.values() if c['state'] in (st, '*')}, 'places': places}, open(os.path.join(sys.argv[2], f'{st}.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
        print(st, len(places), 'places')
    print(len(L), 'videos,', len({o['v'] for o in out}), 'matched,', n, 'shown', collections.Counter(o['why'] for o in out))
    if len(L) < 100 or n < 50: sys.exit('Too little: the old files stay')
if __name__ == '__main__': main()
