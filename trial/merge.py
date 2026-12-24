"""Bihar trial: one clean list of places from Disha's OpenStreetMap files, Overture and the government's rural survey.
Usage: merge.py <places/v1 folder> <pmgsy_facilities_bihar.csv>. Writes trial/bihar.csv.gz and trial/report.json."""
import collections, csv, difflib, functools, glob, gzip, json, math, os, re, statistics, sys, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__))

# ---------- words: Hindi and English names of one place should look the same
V = dict(zip('अआइईउऊऋएऐओऔऑ', 'a a i i u u ri e ai o au o'.split())); M = dict(zip('ािीुूृेैोौॉ', 'a i i u u ri e ai o au o'.split()))
C = dict(zip('कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसह', 'k kh g gh n ch chh j jh n t th d dh n t th d dh n p f b bh m y r l v s s s h'.split()))
HINDI = {'विद्यालय': 'vidyalaya', 'स्कूल': 'school', 'मंदिर': 'mandir', 'मन्दिर': 'mandir', 'हॉस्पिटल': 'hospital', 'अस्पताल': 'hospital', 'होटल': 'hotel', 'बैंक': 'bank',
         'डाकघर': 'post office', 'कोचिंग': 'coaching', 'थाना': 'thana', 'मस्जिद': 'masjid', 'कॉलेज': 'college', 'महाविद्यालय': 'college', 'मेडिकल': 'medical', 'मध्य': 'middle', 'प्राथमिक': 'primary', 'उच्च': 'high'}
def latin(s):
    s = unicodedata.normalize('NFC', s).replace('\u093c', '')
    for h, e in HINDI.items(): s = s.replace(h, e)
    out = []
    for i, c in enumerate(s):
        n = s[i + 1] if i + 1 < len(s) else ' '
        if c in C: out.append(C[c] + ('' if n in M or n == '्' or not ('\u0900' <= n <= '\u097f') else 'a'))
        elif c in V: out.append(V[c])
        elif c in M: out.append(M[c])
        elif c in 'ंँ': out.append('n')
        elif c not in '्ः': out.append(c)
    return ''.join(out)
SAME = {'mandir': 'temple', 'masjid': 'mosque', 'mashjid': 'mosque', 'centre': 'center', 'govt': 'government', 'ms': 'middle school', 'ps': 'primary school', 'hs': 'high school', 'ums': 'middle school',
        'vidyalay': 'vidyalaya', 'sbi': 'state bank of india', 'pnb': 'punjab national bank', 'boi': 'bank of india', 'bob': 'bank of baroda', 'cbi': 'central bank of india', 'hp': 'hindustan petroleum', 'iocl': 'indian oil', 'indianoil': 'indian oil',
        'restro': 'restaurant', 'smt': '', 'pvt': '', 'ltd': '', 'private': '', 'limited': '', 'the': '', 'and': '', 'of': '', 'shri': '', 'shree': '', 'sri': '', 'sree': '', 'jai': '', 'maa': '', 'ma': '', 'dr': ''}
KIND_WORDS = set('temple mosque school college hospital hotel restaurant bank branch atm post office petrol pump station center store shop coaching classes academy institute public high middle primary government clinic medical bihar patna india state national fuel railway bus stop police thana vidyalaya mahavidyalaya'.split())
def words(s):
    w = re.findall(r'[^\W_]+', unicodedata.normalize('NFKD', latin(s)).encode('ascii', 'ignore').decode().lower())
    w = ' '.join(SAME.get(x, x) for x in w)
    for a, b in (('sh', 's'), ('ph', 'f'), ('w', 'v'), ('ee', 'i'), ('oo', 'u'), ('aa', 'a'), ('chh', 'ch')): w = w.replace(a, b)
    return re.sub(r'\b(\w) (?=\w\b)', r'\1', w).split()   # K N College = KN College
MORE = set("""guest house general insurance company science international jewellers construction enterprises motors electronics hall memorial family new care health sub additional referral community
 pharma lodge market kids emergency trauma consultant institute management research zone point mile zero shopping complex tola office global government higher secondary senior campus junction services service agency agencies traders trading textiles studio mall hostel girls boys inter private nursing home sweets cafe dhaba park garden training education degree utkramit utkramit utkarmit upgraded rajkiya rajkiyakrit krit plus branch cdm finance limited best
 marriage banquet residency palace oyo collection garments furniture hardware computer mobile automobiles auto dental care lab labs diagnostic diagnostics sarkar bhawan panchayat pacs district block head sahib wali wala devi baba bar foods eats library society english""".split())
KW = {y for x in KIND_WORDS | MORE for y in words(x)}
COMMON = set()  # words in very many Bihar names, filled in main()
PLACE = set()   # village, block and district words, filled in main()
LEVEL = [set(words(x)) for x in ('primary', 'middle', 'high', 'girls', 'boys')]
@functools.lru_cache(None)
def tok(a, b): return a == b or (min(len(a), len(b)) >= 4 and difflib.SequenceMatcher(None, a, b).ratio() >= .8)
BRANDS = [set(words(x)) - {'bank', 'of', 'insurance'} for x in ('axis', 'hdfc', 'icici', 'kotak', 'bandhan', 'canara', 'uco', 'indian bank', 'union', 'baroda', 'maharashtra', 'overseas', 'central', 'punjab', 'state bank', 'idbi', 'indusind', 'yes', 'ujjivan', 'utkarsh', 'jana', 'fino', 'airtel', 'gramin', 'cooperative', 'federal', 'esaf', 'bharat petroleum', 'hindustan petroleum', 'indian oil', 'reliance', 'nayara', 'essar', 'tata', 'bajaj', 'max', 'star')]
MONEY = {'bank', 'atm', 'insurance', 'fuel', 'finance office'}
@functools.lru_cache(None)
def brand(w, kind):
    if kind not in MONEY: return frozenset()
    t = set(w); f = {i for i, b in enumerate(BRANDS) if b <= t}
    if kind in ('bank', 'atm') and not f and {'india', 'bank'} <= t: f = {99}
    return frozenset(f)
@functools.lru_cache(None)
def level(w): return frozenset(i for i, l in enumerate(LEVEL) if l <= set(w))
def alike(a, b):
    """1 = the same words; 0 = different places. a and b are (words, kind)."""
    (A, ka), (B, kb) = a, b
    if not A or not B: return 0
    if A == B: return 1
    if ka in MONEY or kb in MONEY:
        x, y = brand(A, ka), brand(B, kb)
        if x and y and x != y or bool(x) != bool(y) and not (ka == kb == 'fuel'): return 0
        if ka == kb and x and x == y: return .9 if not ((set(A) ^ set(B)) - KW - PLACE and (set(A) - set(B) - KW) and (set(B) - set(A) - KW)) else 0
    if ka in ('school', 'college') and kb in ('school', 'college') and level(A) and level(B) and level(A) != level(B): return 0
    own = [[t for t in dict.fromkeys(X) if t not in KW and t not in PLACE and t not in COMMON and not t.isdigit()] for X in (A, B)]
    much = [{t for t in X if t in COMMON and t not in KW and t not in PLACE} for X in (A, B)]
    spots = [{t for t in X if t in PLACE} for X in (A, B)]
    if much[0] - much[1] and much[1] - much[0]: return 0
    if spots[0] and spots[1] and not any(tok(t, u) for t in spots[0] for u in spots[1]): return 0
    if own[0] and own[1]:
        x, y = sorted(own, key=len)
        if sum(any(tok(t, u) for u in y) for t in x) < len(x): return 0
        if len(x) >= 2 or len(y) == 1 and len(x[0]) >= 4 and not much[0] ^ much[1]: return .95
        return .85 if len(x[0]) >= 5 else .7
    if own[0] or own[1]: return 0
    if ka != kb or much[0] != much[1]: return 0
    if spots[0] and spots[1]: return .9 if ka not in ('hotel', 'food', 'business', 'shop', 'grocery') else 0
    return .8 if set(A) <= set(B) else 0

# ---------- type: from the name first, because Overture's own type is often wrong
RULES = [(k, re.compile(p, re.I)) for k, p in [
  ('gas agency', r'\bindane\b|gramin vitrak|\bhp gas\b|bharat ?gas|gas (agency|service)|गैस'),
  ('insurance', r'insurance|\bergo\b|\blic\b|बीमा'),
  ('atm', r'\batms?\b|एटीएम'),
  ('coaching', r'coaching|tution|tuition|\bclasses\b|कोचिंग|क्लासेस|tutorial'),
  ('college', r'\bcollege\b|university|polytechnic|\biti\b|महाविद्यालय|विश्वविद्यालय|कॉलेज|mahavidyalaya'),
  ('school', r'\bschool\b|vidyalaya?\b|\bmadarsa|madrasa|\bvidya (mandir|niketan)|विद्यालय|स्कूल|kindergarten|\bu\.?m\.?s\.?\b|shishu mandir|शिशु मंदिर|पाठशाला|maktab'),
  ('post office', r'post office|डाकघर|डाक घर'),
  ('police', r'police (station|thana|chowki|outpost)|\bthana\b(?! (road|chowk))|पुलिस|थाना'),
  ('fuel', r'petrol(eum)?|filling station|\bfuel\b|indian ?oil|\bbpcl\b|\bhpcl\b|nayara|\bjio-?bp\b|पेट्रोल|service station'),
  ('bank', r'\bbank\b(?! (road|colony|mor|more))|बैंक'),
  ('medicine shop', r'pharma\b|pharmacy|chemist|drug|medicos?\b|medical (store|hall|shop|agency)|मेडिकल|jan ?aushadhi|medicine|दवा'),
  ('lab', r'path ?labs?\b|patholog|diagnostic|x-?ray|ultrasound|\bscan\b|जांच|pathkind|redcliffe'),
  ('hospital', r'hospital|nursing home|health cent|\bphc\b|\bchc\b|अस्पताल|हॉस्पिटल|स्वास्थ्य केंद्र|medical college'),
  ('clinic', r'clinic|dental|dentist|\bdr\.? |physio|homoeo|homeo|क्लिनिक|\beye (care|cent)|ayurved'),
  ('railway station', r'railway station|junction railway|\bhalt\b|रेलवे स्टेशन'),
  ('bus stop', r'bus (stop|stand)|bus station|बस स्टैंड'),
  ('mosque', r'masjid|mosque|मस्जिद|dargah|दरगाह|mazar|imambara|eidgah|idgah'),
  ('temple', r'\bmandir\b|temple|मंदिर|मन्दिर|devi ?sthan|\bkali ?sthan|shivala|thakur ?bari|ठाकुरबाड़ी|brahm ?(baba )?sthan|\bmath\b|gurudwara|gurdwara|\bstupa\b|monastery'),
  ('church', r'church|chapel|गिरजाघर'),
  ('hall', r'marriage|banquet|vivah|utsav (hall|bhawan)|community hall|विवाह'),
  ('hotel', r'\bhotel\b|\boyo\b|guest house|\blodge\b|\binn\b|resort|dharam?shala|होटल|\bhostel\b'),
  ('food', r'restaurant|dhaba|ढाबा|\bcafe\b|café|sweets|mithai|mishthan|biryani|pizza|bakery|\bfast food\b|\bkitchen\b(?! equip)|रेस्टोरेंट|भोजनालय|bhojnalaya|litti|momo|\bchai\b|burger'),
  ('gym', r'\bgym\b|fitness'), ('salon', r'salon|parlou?r|beauty|\bspa\b|सैलून'),
  ('cinema', r'cinema|talkies|\binox\b|\bpvr\b|multiplex'),
  ('library', r'library|पुस्तकालय'),
  ('panchayat', r'panchayat (bhawan|bhavan|office|sarkar)|पंचायत (भवन|सरकार)|block office|circle office|प्रखंड कार्यालय|collectorate|registry office'),
  ('finance office', r'\bfinance\b(?!.*(motors|auto))|finserv'), ('clothes and shoes', r'garment|cloth|saree|sari\b|fashion|textile|vastralaya|shoes?\b|footwear|boutique|tailor|वस्त्र|\bcollection\b|jewell?er|ज्वेलर्स|abhushan|alankar|swarn|आभूषण'),
  ('mobile and electronics', r'\bmobiles?\b|electronics|computer|telecom|communication|electric|\bcctv\b|laptop|मोबाइल|battery|batteries|इलेक्ट्र'),
  ('vehicles', r'motors?\b|automobile|\bauto\b|honda|bajaj|\btvs\b|hero\b|suzuki|mahindra|tyres?\b|\bcars?\b|\bbikes?\b|royal enfield|garage|ऑटो|toto|e-?rickshaw|tractor'),
  ('hardware and building', r'hardware|cement|paint|tiles|steel|furniture|sanitary|marble|plywood|फर्नीचर|हार्डवेयर|nuvoco|\biron\b|building material'),
  ('grocery', r'kirana|general stores?|grocery|\bmart\b|super ?market|किराना|जनरल स्टोर|patanjali|dairy|sudha milk|ration|vegetable|bhandar|भंडार'),
  ('studio', r'studio|photo|स्टूडियो'), ('park', r'\bpark\b(?! (road|plaza|inn|hotel))|garden|पार्क|उद्यान'),
  ('computer and online centre', r'cyber|\bcsc\b|online|सुविधा|suvidha|vasudha')]]
OV = {'bank_or_credit_union': 'bank', 'atm': 'atm', 'hindu_place_of_worship': 'temple', 'buddhist_place_of_worship': 'temple', 'muslim_place_of_worship': 'mosque', 'christian_place_of_worship': 'church', 'hospital': 'hospital',
  'place_of_learning': 'school', 'high_school': 'school', 'elementary_school': 'school', 'middle_school': 'school', 'preschool': 'school', 'college_university': 'college', 'tutoring_service': 'coaching', 'specialty_school': 'coaching', 'education': 'coaching', 'educational_service': 'coaching',
  'fashion_and_apparel_store': 'clothes and shoes', 'electronics_store': 'mobile and electronics', 'hardware_home_and_garden_store': 'hardware and building', 'restaurant': 'food', 'casual_eatery': 'food', 'cafe': 'food', 'fast_food_restaurant': 'food', 'coffee_shop': 'food', 'food_service': 'food',
  'hotel': 'hotel', 'lodging': 'hotel', 'resort': 'hotel', 'gas_station': 'fuel', 'diagnostics_imaging_or_lab_service': 'lab', 'pharmacy_and_drug_store': 'medicine shop', 'food_and_beverage_store': 'grocery', 'convenience_store': 'grocery', 'vehicle_dealer': 'vehicles', 'auto_dealer': 'vehicles', 'automotive_service': 'vehicles', 'vehicle_parts_store': 'vehicles',
  'personal_or_beauty_service': 'salon', 'dental_clinic': 'clinic', 'health_care': 'clinic', 'outpatient_care_facility': 'clinic', 'specialized_health_care': 'clinic', 'vision_or_eye_care_clinic': 'clinic', 'train_station': 'railway station', 'public_transit_facility_or_service': 'bus stop', 'gym': 'gym', 'police_station': 'police', 'library': 'library',
  'movie_theater': 'cinema', 'park': 'park', 'event_or_party_service': 'hall', 'government_office': 'government office', 'financial_service': 'finance office', 'shopping_mall': 'shop', 'shopping': 'shop', 'natural_gas_utility_provider': 'gas agency', 'museum': 'sight', 'monument': 'sight', 'airport': 'airport', 'stadium_arena': 'stadium', 'books_music_and_video_store': 'shop', 'sporting_goods_store': 'shop', 'warehouse_club_store': 'shop', 'specialty_store': 'shop'}
WEAK = {'arts_and_entertainment', 'historic_site', 'social_or_community_service', 'community_and_government', 'civic_organization', 'political_organization', 'religious_organization', 'youth_organization', 'sport_league', 'media_service', 'river', '', 'public_fountain', 'community_center', 'wellness_service', 'sports_and_recreation', 'farm', 'travel_and_transportation'}
def kind(name, given):
    n = latin(name) if False else name
    for k, r in RULES:
        if r.search(n): return k
    return OV.get(given) or ('' if given in WEAK else 'business')

near = lambda a, b: math.hypot((a['lat'] - b['lat']) * 111000, (a['lon'] - b['lon']) * 100200)   # metres, at Bihar's latitude
FAR = collections.defaultdict(lambda: 250, {'post office': 2500, 'school': 700, 'college': 900, 'hospital': 600, 'railway station': 1500, 'police': 1500, 'temple': 300, 'panchayat': 2500, 'government office': 700, 'cinema': 800, 'bank': 150, 'atm': 60, 'bus stop': 400, 'gas agency': 200, 'insurance': 60})
GROUP = [{'school', 'college', 'coaching'}, {'hospital', 'clinic', 'lab', 'medicine shop'}, {'hotel', 'food', 'hall'}, {'temple', 'mosque', 'church', 'sight'}, {'panchayat', 'government office', 'police'}, {'shop', 'business', 'grocery', 'clothes and shoes', 'mobile and electronics', 'hardware and building', 'vehicles', 'studio', 'salon', 'computer and online centre'}, {'park', 'sight'}, {'bank', 'finance office'}, {'fuel', 'gas agency'}]
def fits(a, b): return a == b or any(a in g and b in g for g in GROUP) or 'business' in (a, b)

def main():
    rep = collections.OrderedDict(); drop = collections.Counter()
    ring = json.load(open(HERE + '/bihar.txt')); polys = [ring['coordinates']] if ring['type'] == 'Polygon' else ring['coordinates']
    def inside(la, lo):
        c = False
        for p in polys:
            r = p[0]
            for (x1, y1), (x2, y2) in zip(r, r[1:]):
                if (y1 > la) != (y2 > la) and lo < (x2 - x1) * (la - y1) / (y2 - y1) + x1: c = not c
        return c
    # villages, so that a village's own page isn't taken for a place
    gov = list(csv.DictReader(open(sys.argv[2]))); villages = {' '.join(words(r['Habitation Name'])) for r in gov} | {' '.join(words(r['Block'])) for r in gov} | {' '.join(words(r['District'])) for r in gov}

    names = collections.Counter(w for v in villages for w in v.split())
    PLACE.update(w for w in names if len(w) >= 4 and w not in KW and w not in words('shiv ram krishna hanuman durga kali laxmi gandhi'))
    P = []
    OSM = {'atm': 'atm', 'banks': 'bank', 'cafes': 'food', 'cinema': 'cinema', 'ev': 'charging', 'fuel': 'fuel', 'grocery': 'grocery', 'gyms': 'gym', 'hospital': 'hospital', 'hotels': 'hotel', 'parking': 'parking', 'parks': 'park', 'pharmacy': 'medicine shop', 'restaurants': 'food', 'shopping': 'shop', 'sights': 'sight', 'toilets': 'toilets', 'transit': 'bus stop', 'worship': 'temple'}
    seen = {}
    for f in glob.glob(sys.argv[1] + '/*/*.json'):
        k = f.split('/')[-2]
        if k not in OSM: continue
        for i, la, lo, t in json.load(open(f))['p']:
            if i in seen or not (24.2 < la < 27.6 and 83.2 < lo < 88.4) or not inside(la, lo): continue
            seen[i] = 1; n = t.get('name:en') or t.get('name') or ''; g = OSM[k]
            if k == 'worship': g = {'muslim': 'mosque', 'christian': 'church'}.get(t.get('religion'), 'temple')
            if k == 'transit' and t.get('railway') in ('station', 'halt'): g = 'railway station'
            if k == 'hospital' and t.get('amenity') in ('clinic', 'doctors'): g = 'clinic'
            P.append(dict(src='osm', id=i, name=n, alt=t.get('name:hi') or '', kind=g, lat=la, lon=lo, phone=bool(t.get('phone') or t.get('contact:phone')), web=bool(t.get('website') or t.get('contact:website')), hours=bool(t.get('opening_hours')), conf=1, same=''))
    rep['openstreetmap (Disha now)'] = len(P)
    raw = list(csv.DictReader(gzip.open(HERE + '/overture.csv.gz', 'rt'))); rep['overture, score 0.5 or more'] = len(raw)
    piles = collections.defaultdict(set)
    for r in raw: piles[r['lat'][:8], r['lon'][:8]].add(' '.join(words(r['name'])))
    for r in raw:
        n = re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', r['name'])).strip(); w = words(n); c = float(r['conf']); k = kind(n, r['kind'])
        letters = re.sub(r'[^\w]', '', n)
        why = ('no usable name' if len(letters) < 3 else 'village or area, not a place' if ' '.join(w) in villages and k in ('', 'business', 'shop', 'food', 'grocery', 'hotel', 'park', 'hall') else
               'village or area, not a place' if re.fullmatch(r'.*\b(chowk|chauk|tola|nagar|colony|mohalla|village|road|gola|panchayat|चौक|गांव|गाँव|ग्राम|पंचायत)', n, re.I) and k in ('', 'business', 'park', 'shop') else
               'group, person or party page' if re.search(r'\b(party|morcha|yuva|sena|sangh|samiti|sangathan|foundation|trust|ngo|fans?|friends|group of|news|official|sarpanch|mukhiya|neta|vlogs?)\b|मोर्चा|पार्टी|युवा|सेना|संघ|समिति|मुखिया|सरपंच|प्रत्याशी|उम्मीदवार|न्यूज', n, re.I) and k in ('', 'business') else
               'type unknown' if not k else 'agent, not an office' if k == 'insurance' and 'agent' in n.lower() else '')
        if why: drop[why] += 1; continue
        P.append(dict(src='overture', id=r['id'], name=n, alt='', kind=k, lat=float(r['lat']), lon=float(r['lon']), phone=r['phone'] == 'true', web=r['web'] == 'true', hours=False, conf=c, same=r['same'], pile=len(piles[r['lat'][:8], r['lon'][:8]]) >= 4))
    # the government's survey (2020): only kinds people look for
    G = {'High School - General': 'school', 'High School - Girls': 'school', 'Higher Secondary School': 'school', 'Degree College': 'college', 'ITI': 'college', 'Bank': 'bank', 'Primary Health Centre': 'hospital', 'Community Health Centre': 'hospital', 'Bedded Hospital': 'hospital', 'Veterinary Hospital': 'animal hospital', 'Fuel Station': 'fuel', 'Panchayat Headquarter': 'panchayat', 'Block Headquarter': 'government office', 'Bus Stand': 'bus stop', 'Mandi (Notified)': 'market', 'Cold Storage': 'cold store'}
    B = collections.defaultdict(list)
    for r in gov: B[r['District'], r['Block']].append((float(r['Lattitude']), float(r['Longitude'])))
    mid = {k: (statistics.median(a for a, _ in v), statistics.median(b for _, b in v)) for k, v in B.items()}
    rep['government survey'] = len(gov)
    for n0, r in enumerate(gov):
        k = G.get(r['Facility Subcategory'].strip()); la, lo = float(r['Lattitude']), float(r['Longitude']); m = mid[r['District'], r['Block']]
        n = re.sub(r'\s+', ' ', r['Facility Name']).strip(); h = r['Habitation Name'].strip().title()
        if not k: drop['government: kind not needed'] += 1; continue
        if not inside(la, lo) or math.hypot((la - m[0]) * 111, (lo - m[1]) * 100) > 25: drop['government: position far from its own block'] += 1; continue
        own = set(words(n)) - KW - {str(i) for i in range(100)} - set(words('higher secondary bhawan panchayat phc pump degree health bus stand block headquarter animal veterinary'))
        gen = {'school': 'School', 'college': 'College', 'bank': 'Bank', 'hospital': 'Health Centre', 'animal hospital': 'Animal Hospital', 'fuel': 'Petrol Pump', 'panchayat': 'Panchayat Bhawan', 'government office': 'Block Office', 'bus stop': 'Bus Stand', 'market': 'Mandi', 'cold store': 'Cold Storage'}[k]
        if k == 'panchayat' or not own and k != 'bank': n = f'{gen}, {h}'
        elif own and not (set(words(n)) & KW) and k not in ('bank',): n = f'{n} {gen}' if not re.search(gen.split()[0] + r'|v\w*d\w*l\w*y|sc\w*l\b|college|collage|inter|hosp|h\.?s\.?\b|phc|chc|pump|oil|petrol', n, re.I) else n
        P.append(dict(src='gov', id=f'g{n0}', name=n.title() if n.isupper() or n.islower() else n, alt='', kind=k, lat=la, lon=lo, phone=False, web=False, hours=False, conf=.7, same=''))
    print(len(P), drop)

    # ---------- join: the same place listed twice, in one source or in two
    top = list(range(len(P)))
    def find(i):
        while top[i] != i: top[i] = top[top[i]]; i = top[i]
        return i
    for p in P: p['w'] = (tuple(words(p['name'])), p['kind']); p['w2'] = (tuple(words(p['alt'])), p['kind']) if p['alt'] else None
    df = collections.Counter(w for p in P if p['w'][0] for w in set(p['w'][0])); COMMON.update(w for w, n in df.items() if n > 100); PLACE.update(w for w in words(' '.join(r['town'] for r in raw)) if len(w) >= 4 and df[w] >= 20 and w not in KW and w in names)
    size = collections.Counter(p['same'] for p in P if p['same']); by = collections.defaultdict(list); grid = collections.defaultdict(list); why = collections.Counter(); pairs = []
    def sim(a, b): return max(alike(a['w'], b['w']), alike(a['w2'], b['w']) if a['w2'] else 0, alike(a['w'], b['w2']) if b['w2'] else 0)
    def join(i, j, reason, s=1):
        x, y = find(i), find(j)
        if x != y: top[x] = y; why[reason] += 1; pairs.append((reason, i, j, s))
    for i, p in enumerate(P):
        if p['same'] and size[p['same']] <= 12: by[p['same']].append(i)
    for L in by.values():
        for a in range(len(L)):
            for b in range(a):
                i, j = L[a], L[b]; s = sim(P[i], P[j]); d = near(P[i], P[j])
                if s >= .8 and fits(P[i]['kind'], P[j]['kind']) and (d < 1500 or (d < 15000 and s >= .95)): join(i, j, 'same phone and name', s)
    CELL = .012
    for i, p in enumerate(P): grid[int(p['lat'] / CELL), int(p['lon'] / CELL)].append(i)
    CH = lambda p: p['kind'] in ('bank', 'atm', 'fuel', 'insurance', 'gas agency', 'panchayat')
    for (y, x), L in list(grid.items()):
        N = [j for a in (-1, 0, 1) for b in (-1, 0, 1) for j in grid.get((y + a, x + b), ())]
        for i in L:
            p = P[i]
            for j in N:
                if j >= i: continue
                q = P[j]
                if not fits(p['kind'], q['kind']): continue
                d = near(p, q); lim = max(FAR[p['kind']], FAR[q['kind']])
                if d > min(lim, 1300): continue
                if not p['name'] or not q['name']:   # an unnamed map point beside a named place of the same kind
                    if p['kind'] == q['kind'] and p['src'] != q['src'] and d <= 25 and p['kind'] in ('atm', 'fuel', 'bank'): join(i, j, 'unnamed point beside a named one')
                    continue
                if d > 60 and p['src'] == q['src'] == 'osm': continue
                if p['same'] and q['same'] and p['same'] != q['same'] and d > 120 and p['kind'] not in ('school', 'college', 'temple') and p['w'] != q['w']: continue
                s = sim(p, q); need = .8 if d < 60 else .88 if d < 300 else .94
                if CH(p) and not (set(p['w'][0]) - KW - PLACE or set(q['w'][0]) - KW - PLACE): need = .8 if d < 80 else 2
                if p['src'] == q['src'] and s < 1 and p['kind'] not in MONEY:   # one source, different wording: be strict
                    if s < .9 or p['kind'] != q['kind'] or s == .9 and d > 60: continue
                if s >= need: join(i, j, 'near, with the same name', s)
    G2 = collections.defaultdict(list)
    for i in range(len(P)): G2[find(i)].append(i)
    out = []
    for L in G2.values():
        L = [P[i] for i in L]; rank = {'osm': 0, 'overture': 1, 'gov': 2}
        spot = min(L, key=lambda p: (p['src'] != 'osm', p.get('pile', False), p['src'] == 'gov', -p['conf']))
        named = [p for p in L if p['name']]; best = min(named, key=lambda p: (rank[p['src']], -p['conf'])) if named else L[0]
        spread = max(near(spot, p) for p in L)
        srcs = {p['src'] for p in L}; k = best['kind'] if best['kind'] != 'business' else next((p['kind'] for p in L if p['kind'] != 'business'), 'business')
        c = max(p['conf'] for p in L)
        if k == 'airport': c = 0   # Overture's Bihar airports are mostly repeats and mistakes
        trust = 'high' if len(srcs) > 1 or srcs == {'osm'} else 'good' if srcs == {'gov'} or c >= .77 else 'low'
        spotok = 'osm' in srcs or not (spot.get('pile') or spread > 800)
        out.append(dict(id=best['id'], name=best['name'], hindi=next((p['alt'] for p in L if p['alt']), ''), kind=k, lat=spot['lat'], lon=spot['lon'], trust=trust, spot='ok' if spotok else 'unsure', phone=int(any(p['phone'] for p in L)), web=int(any(p['web'] for p in L)), hours=int(any(p['hours'] for p in L)), sources='+'.join(sorted(srcs)), listed=len(L)))
    out.sort(key=lambda r: (r['kind'], r['name']))
    rep['left out'] = dict(drop); rep['joined'] = dict(why); rep['places'] = len(out); n = len(out)
    rep['sources'] = dict(collections.Counter(r['sources'] for r in out).most_common()); rep['trust'] = dict(collections.Counter(r['trust'] for r in out)); rep['spot'] = dict(collections.Counter(r['spot'] for r in out))
    rep['phone %'] = round(100 * sum(r['phone'] for r in out) / n, 1); rep['kinds'] = dict(collections.Counter(r['kind'] for r in out).most_common())
    ready = [r for r in out if r['trust'] != 'low' and r['spot'] == 'ok']; rep['ready to show (high or good trust, position ok)'] = len(ready); rep['ready with phone'] = sum(r['phone'] for r in ready)
    boxes = {'Patna': (85.02, 25.55, 85.28, 25.66), 'Danapur': (85.0, 25.6, 85.08, 25.66), 'Sonepur': (85.12, 25.655, 85.22, 25.745), 'Sakra': (85.46, 25.9, 85.66, 26.08)}
    osm = [p for p in P if p['src'] == 'osm']; ib = lambda r, b: b[0] <= r['lon'] <= b[2] and b[1] <= r['lat'] <= b[3]
    rep['areas'] = {a: {'Disha now': sum(ib(p, b) for p in osm), 'ready': sum(ib(r, b) for r in ready), 'with phone': sum(ib(r, b) and r['phone'] for r in ready)} for a, b in boxes.items()}
    with gzip.open(HERE + '/bihar.csv.gz', 'wt', newline='') as f:
        w = csv.DictWriter(f, list(out[0])); w.writeheader(); w.writerows(out)
    json.dump(rep, open(HERE + '/report.json', 'w'), indent=1, ensure_ascii=False)
    return P, out, pairs, find, rep
if __name__ == '__main__': print(json.dumps(main()[4], indent=1, ensure_ascii=False))
