"""Words and types: when two names mean one place, and what kind of place a name is. English and Hindi names."""
import difflib, functools, re, unicodedata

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
KIND_WORDS = set('temple mosque school college hospital hotel restaurant bank branch atm post office petrol pump station center store shop coaching classes academy institute public high middle primary government clinic medical bihar jharkhand uttar pradesh india state national fuel railway bus stop police thana vidyalaya mahavidyalaya'.split())
def words(s):
    w = re.findall(r'[^\W_]+', unicodedata.normalize('NFKD', latin(s)).encode('ascii', 'ignore').decode().lower())
    w = ' '.join(SAME.get(x, x) for x in w)
    for a, b in (('sh', 's'), ('ph', 'f'), ('w', 'v'), ('ee', 'i'), ('oo', 'u'), ('aa', 'a'), ('chh', 'ch')): w = w.replace(a, b)
    return re.sub(r'\b(\w) (?=\w\b)', r'\1', w).split()   # K N College = KN College
MORE = set("""guest house general insurance company science international jewellers construction enterprises motors electronics hall memorial family new care health sub additional referral community
 pharma lodge market kids emergency trauma consultant institute management research zone point mile zero shopping complex tola office global government higher secondary senior campus junction services service agency agencies traders trading textiles studio mall hostel girls boys inter private nursing home sweets cafe dhaba park garden training education degree utkramit utkramit utkarmit upgraded rajkiya rajkiyakrit krit plus branch cdm finance limited best
 intercollege marble granite tiles fruit fruits juice laundry dry clean cleaners drycleaners tour tours travel travels physiotherapy pathology blood test tyre tyres steel cement paint paints tractor tractors photo optical opticals gold diamond security packers movers property properties consultancy tuition spa salon beauty parlour family diagnostics homeo homoeopathic ayurvedic mall plaza financial life stand headquarter headquarters ghar bhavan building market bazar bazaar marriage banquet residency palace oyo collection garments furniture hardware computer mobile automobiles auto dental care lab labs diagnostic diagnostics sarkar bhawan panchayat pacs district block head sahib wali wala devi baba bar foods eats library society english""".split())
KW = {y for x in KIND_WORDS | MORE for y in words(x)}
COMMON = set()  # words in very many names of this state, filled by build.py
PLACE = set()   # village, block, town and district words, filled by build.py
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
    if spots[0] and spots[1]:
        x, y = sorted(spots, key=len)
        if not any(tok(t, u) for t in x for u in y) or not (own[0] and own[1]) and not all(any(tok(t, u) for u in y) for t in x): return 0   # Tandon Hospital, Kheri is not Lakhimpur Kheri Hospital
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
  ('clinic', r'clinic|\bivf\b|fertility|opticals?\b|\boptics\b|optician|eye ?wear|lens ?kart|dental|dentist|\bdr\.? |physio|homoeo|homeo|क्लिनिक|\beye (care|cent)|ayurved'),
  ('metro station', r'metro station|मेट्रो स्टेशन'),
  ('railway station', r'railway station|junction railway|\bhalt\b|रेलवे स्टेशन'),
  ('bus stop', r'bus (stop|stand)|bus station|बस स्टैंड'),
  ('mosque', r'masjid|mosque|मस्जिद|dargah|दरगाह|mazar|imambara|eidgah|idgah'),
  ('temple', r'\bmandir\b|temple|मंदिर|मन्दिर|devi ?sthan|\bkali ?sthan|shivala|thakur ?bari|ठाकुरबाड़ी|brahm ?(baba )?sthan|\bmath\b|\bstupa\b|monastery|\bbalaji dham\b'),
  ('gurudwara', r'gurudwara|gurdwara|gurudwar|गुरुद्वारा'),
  ('church', r'church|chapel|गिरजाघर'),
  ('hall', r'marriage|banquet|vivah|utsav (hall|bhawan)|community hall|विवाह'),
  ('hotel', r'\bhotel\b|\boyo\b|guest house|\blodge\b|\binn\b|resort|dharam?shala|होटल|\bhostel\b'),
  ('food', r'restaurant|dhaba|ढाबा|\bcafe\b|café|sweets|mithai|mishthan|biryani|pizza|bakery|\bfast food\b|\bkitchen\b(?! equip)|रेस्टोरेंट|भोजनालय|bhojnalaya|litti|momo|\bchai\b|burger|\brestro\b|eatery|tandoor|ice ?cream|juice|chaat|\bdosa\b|bikaner'),
  ('travel agency', r'\b(holidays|travels?|tours?|tourism)\b'), ('gym', r'\bgym\b|fitness'), ('salon', r'salon|parlou?r|beauty|\bspa\b|सैलून'),
  ('cinema', r'cinema|talkies|\binox\b|\bpvr\b|multiplex'),
  ('library', r'library|पुस्तकालय'),
  ('panchayat', r'panchayat (bhawan|bhavan|office|sarkar)|पंचायत (भवन|सरकार)|block office|circle office|प्रखंड कार्यालय'),
  ('government office', r'collectorate|registry office|district administration|zila (prashasan|parishad)|\btehsil\b|\btahsil\b|nagar (nigam|palika|panchayat|parishad)|vikas bhawan|vikas bhavan|\b(sdo|bdo|sdm|dm) office|municipal corporation|तहसील|नगर (निगम|पालिका|पंचायत)'),
  ('finance office', r'\bfinance\b(?!.*(motors|auto))|finserv|financial services|fincorp|\bloans?\b|muthoot|manappuram|microfin'), ('clothes and shoes', r'garment|cloth|saree|sari\b|fashion|textile|vastralay|shoes?\b|footwear|boutique|tailor|वस्त्र|\bcollection\b|jewell?er|ज्वेलर्स|abhushan|alankar|swarn|आभूषण'),
  ('mobile and electronics', r'\bmobiles?\b|electronics|computer|telecom|communication|electric|\bcctv\b|laptop|मोबाइल|battery|batteries|इलेक्ट्र'),
  ('vehicles', r'\b(hyundai|kia|maruti|datsun|toyota|volkswagen|skoda|renault|nissan)\b|motors?\b|automobile|\bauto\b|honda|bajaj|\btvs\b|hero\b|suzuki|mahindra|tyres?\b|\bcars?\b|\bbikes?\b|royal enfield|garage|ऑटो|toto|e-?rickshaw|tractor'),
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
OV.update({'real_estate_service': 'property dealer', 'travel_service': 'travel agency', 'shipping_or_delivery_service': 'courier', 'legal_service': 'lawyer', 'printing_service': 'printing shop', 'manufacturer': 'factory', 'supplier_or_distributor': 'wholesaler', 'home_service': 'home services', 'professional_service': 'office', 'sport_or_fitness_facility': 'gym', 'resort': 'hotel', 'veterinarian': 'animal hospital', 'pet_service': 'pet shop', 'child_care_or_day_care': 'school', 'bar': 'food', 'bakery': 'food', 'sikh_place_of_worship': 'gurudwara', 'jain_place_of_worship': 'temple', 'community_center': 'hall'})
OV.update({'corporate_or_business_office': 'office', 'technical_service': 'home services', 'b2b_service': 'office', 'b2b_office_and_professional_service': 'office', 'building_or_construction_service': 'office', 'telecommunications_service': 'mobile and electronics', 'attorney_or_law_firm': 'lawyer', 'complementary_and_alternative_medicine': 'clinic', 'design_service': 'office',
  'b2b_transportation_and_storage_service': 'courier', 'flowers_and_gifts_store': 'shop', 'physical_medicine_and_rehabilitation': 'clinic', 'campus_building': 'college', 'reproductive_perinatal_and_womens_care': 'clinic', 'arts_crafts_and_hobby_store': 'shop', 'laundry_service': 'laundry', 'research_institute': 'college', 'music_venue': 'hall', 'surgery': 'clinic', 'fueling_station': 'fuel', 'medical_service': 'clinic', 'personal_care_and_beauty_store': 'shop',
  'animal_or_pet_service': 'pet shop', 'wholesaler': 'wholesaler', 'lounge': 'food', 'fitness_studio': 'gym', 'animal_and_pet_store': 'pet shop', 'behavioral_or_mental_health_clinic': 'clinic', 'non_alcoholic_beverage_venue': 'food', 'department_store': 'shop', 'pediatric_clinic': 'clinic', 'specialized_medical_facility': 'clinic', 'private_lodging': 'hotel', 'event_venue': 'hall', 'food_and_drink': 'food', 'vehicle_service': 'vehicles', 'primary_care_or_general_clinic': 'clinic', 'dance_club': 'food', 'bed_and_breakfast': 'hotel',
  'toys_and_games_store': 'shop', 'office_supply_store': 'shop', 'courthouse': 'court', 'musical_instrument_and_pro_audio_store': 'shop', 'food_truck_stand': 'food', 'amusement_park': 'park', 'smoothie_juice_bar': 'food', 'art_gallery': 'sight', 'performing_arts_venue': 'hall', 'embassy': 'government office', 'parking': 'parking'})
WEAK -= {'community_center'}; WEAK |= {'canal', 'mountain', 'lake', 'river', 'place_of_worship', 'family_service', 'sport_or_recreation_club', 'public_utility', 'environmental_or_ecological_service'}
ACADEMY = re.compile(r'\bacademy\b(?!.*(sport|cricket|dance|music|gun|martial))|\binstitute\b(?!.*medical)', re.I)
NEARBY = re.compile(r'(?<=...)[\s,(-]+\b(near|opp|opposite|behind|next to|beside)\b.*', re.I)
def kind(name, given):
    name = NEARBY.sub('', name)   # 'Hotel Grand near Railway Station' is a hotel
    for k, r in RULES:
        if r.search(name): return k
    k = OV.get(given) or ('' if given in WEAK else 'business')
    return 'coaching' if k in ('business', 'shop', 'office', 'grocery') and ACADEMY.search(name) else k
FAR = {'post office': 1300, 'school': 700, 'college': 900, 'hospital': 600, 'railway station': 1300, 'police': 1300, 'temple': 300, 'panchayat': 1300, 'government office': 700, 'cinema': 800, 'bank': 150, 'atm': 60, 'bus stop': 330, 'gas agency': 200, 'insurance': 60, 'metro station': 400}   # metres; 250 for the rest
SHOPS = {'shop', 'business', 'grocery', 'clothes and shoes', 'mobile and electronics', 'hardware and building', 'vehicles', 'studio', 'salon', 'computer and online centre', 'office', 'factory', 'wholesaler', 'home services', 'printing shop', 'travel agency', 'property dealer', 'courier', 'lawyer', 'pet shop', 'laundry'}
GROUPS = [{'school', 'college', 'coaching'}, {'hospital', 'clinic', 'lab', 'medicine shop'}, {'hotel', 'food', 'hall'}, {'temple', 'mosque', 'church', 'gurudwara', 'sight'}, {'panchayat', 'government office', 'police'}, SHOPS, {'park', 'sight'}, {'bank', 'finance office'}, {'fuel', 'gas agency'}]
@functools.lru_cache(None)
def fits(a, b): return a == b or any(a in g and b in g for g in GROUPS) or 'business' in (a, b)
