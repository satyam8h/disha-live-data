"""Words and types: when two names mean one place, and what kind of place a name is. English and Hindi names."""
import difflib, functools, os, re, unicodedata
BENGAL = os.environ.get('STATE') in ('west_bengal', 'assam', 'tripura')   # Bengali writes b for both b and v
SOUTH = os.environ.get('STATE') in ('karnataka', 'tamil_nadu', 'telangana', 'andhra_pradesh', 'kerala')   # there one writes Geetha and Gita, Azhagar and Alagar

# ---------- words: Hindi and English names of one place should look the same
V = dict(zip('अआइईउऊऋएऐओऔऑ', 'a a i i u u ri e ai o au o'.split())); M = dict(zip('ािीुूृेैोौॉ', 'a i i u u ri e ai o au o'.split()))
C = dict(zip('कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसह', 'k kh g gh n ch chh j jh n t th d dh n t th d dh n p f b bh m y r l v s s s h'.split()))
HINDI = {'विद्यालय': 'vidyalaya', 'स्कूल': 'school', 'मंदिर': 'mandir', 'मन्दिर': 'mandir', 'हॉस्पिटल': 'hospital', 'अस्पताल': 'hospital', 'होटल': 'hotel', 'बैंक': 'bank',
         'डाकघर': 'post office', 'कोचिंग': 'coaching', 'थाना': 'thana', 'मस्जिद': 'masjid', 'कॉलेज': 'college', 'महाविद्यालय': 'college', 'मेडिकल': 'medical', 'मध्य': 'middle', 'प्राथमिक': 'primary', 'उच्च': 'high',
  # Marathi
  'शाळा': 'school', 'हायस्कूल': 'high school', 'दवाखाना': 'clinic', 'रुग्णालय': 'hospital', 'बँक': 'bank', 'बॅंक': 'bank', 'बॅँक': 'bank', 'वाचनालय': 'library', 'ग्रंथालय': 'library', 'मंगल कार्यालय': 'marriage hall', 'ग्रामपंचायत': 'gram panchayat', 'हॉटेल': 'hotel', 'पोस्ट ऑफिस': 'post office', 'पोलीस': 'police', 'कन्या': 'girls', 'स्वीट्स': 'sweets', 'क्लासेस': 'classes', 'पंचायत': 'panchayat',
  # Bengali
  'মহাবিদ্যালয়': 'college', 'বিদ্যালয়': 'vidyalaya', 'বিদ্যাপীঠ': 'vidyapith', 'স্কুল': 'school', 'হাসপাতাল': 'hospital', 'মন্দির': 'mandir', 'মসজিদ': 'masjid', 'ব্যাংক': 'bank', 'ব্যাঙ্ক': 'bank', 'ডাকঘর': 'post office', 'থানা': 'thana', 'কলেজ': 'college', 'হোটেল': 'hotel', 'প্রাথমিক': 'primary', 'উচ্চ': 'high', 'বালিকা': 'girls', 'মেডিকেল': 'medical', 'মেডিক্যাল': 'medical',
  'ফার্মেসী': 'pharmacy', 'ফার্মেসি': 'pharmacy', 'স্টোর্স': 'store', 'স্টোর': 'store', 'রেস্টুরেন্ট': 'restaurant', 'কোচিং': 'coaching', 'মিষ্টান্ন': 'mistanna', 'ভাণ্ডার': 'bhandar', 'ভান্ডার': 'bhandar', 'জুয়েলার্স': 'jewellers', 'বস্ত্রালয়': 'vastralaya', 'পঞ্চায়েত': 'panchayat', 'পুলিশ': 'police', 'লাইব্রেরি': 'library', 'লাইব্রেরী': 'library', 'আশ্রম': 'ashram', 'ইলেকট্রনিক্স': 'electronics', 'মোবাইল': 'mobile', 'টেলার্স': 'tailors', 'রেল স্টেশন': 'railway station'}
HINDI.update({
  # Punjabi
  'ਪ੍ਰਾਇਮਰੀ ਸਕੂਲ': 'primary school', 'ਸਕੂਲ': 'school', 'ਸਰਕਾਰੀ': 'government', 'ਗੁਰਦੁਆਰਾ': 'gurudwara', 'ਗੁਰੂਦੁਆਰਾ': 'gurudwara', 'ਮੰਦਰ': 'mandir', 'ਮੰਦਿਰ': 'mandir', 'ਹਸਪਤਾਲ': 'hospital', 'ਬੈਂਕ': 'bank', 'ਹੋਟਲ': 'hotel', 'ਕਾਲਜ': 'college', 'ਢਾਬਾ': 'dhaba', 'ਪੰਚਾਇਤ': 'panchayat', 'ਥਾਣਾ': 'thana', 'ਡਾਕਘਰ': 'post office', 'ਮੈਡੀਕਲ': 'medical', 'ਸਟੋਰ': 'store', 'ਮਸਜਿਦ': 'masjid', 'ਮਸੀਤ': 'masjid', 'ਸਾਹਿਬ': 'sahib',
  # Odia
  'ମହାବିଦ୍ୟାଳୟ': 'college', 'ବିଦ୍ୟାଳୟ': 'vidyalaya', 'ବିଦ୍ୟାପୀଠ': 'vidyapith', 'ସ୍କୁଲ': 'school', 'ମନ୍ଦିର': 'mandir', 'ଡାକ୍ତରଖାନା': 'hospital', 'ଚିକିତ୍ସାଳୟ': 'hospital', 'ହସ୍ପିଟାଲ': 'hospital', 'ବ୍ୟାଙ୍କ': 'bank', 'ହୋଟେଲ': 'hotel', 'ଥାନା': 'thana', 'ଡାକଘର': 'post office', 'ପଞ୍ଚାୟତ': 'panchayat', 'ପ୍ରାଥମିକ': 'primary', 'ଉଚ୍ଚ': 'high', 'କଲେଜ': 'college', 'ମେଡିକାଲ': 'medical',
  # Assamese, where it differs from Bengali
  'মন্দিৰ': 'mandir', 'নামঘৰ': 'namghar', 'প্ৰাথমিক': 'primary', 'মছজিদ': 'masjid', 'বেংক': 'bank', 'ডাকঘৰ': 'post office', 'চিকিৎসালয়': 'hospital', 'হাস্পতাল': 'hospital', 'হাস্পাতাল': 'hospital', 'হাইস্কুল': 'high school',
  # Gujarati
  'પ્રાથમિક શાળા': 'primary school', 'શાળા': 'school', 'વિદ્યાલય': 'vidyalaya', 'હાઇસ્કૂલ': 'high school', 'હાઈસ્કૂલ': 'high school', 'સ્કૂલ': 'school', 'હોસ્પિટલ': 'hospital', 'મંદિર': 'mandir', 'બેંક': 'bank', 'બેન્ક': 'bank', 'હોટેલ': 'hotel', 'હોટલ': 'hotel', 'દવાખાનું': 'clinic', 'મસ્જિદ': 'masjid', 'પોલીસ': 'police', 'પોસ્ટ ઓફિસ': 'post office', 'કોલેજ': 'college', 'ક્લાસીસ': 'classes', 'મેડિકલ': 'medical', 'પંચાયત': 'panchayat', 'સ્ટોર': 'store', 'કન્યા': 'girls',
  # Telugu
  'ఉన్నత పాఠశాల': 'high school', 'ప్రాథమిక పాఠశాల': 'primary school', 'పాఠశాల': 'school', 'స్కూల్': 'school', 'కళాశాల': 'college', 'కాలేజీ': 'college', 'ఆసుపత్రి': 'hospital', 'ఆస్పత్రి': 'hospital', 'హాస్పిటల్': 'hospital', 'దేవాలయం': 'temple', 'దేవస్థానం': 'temple', 'ఆలయం': 'temple', 'బ్యాంక్': 'bank', 'బ్యాంకు': 'bank', 'హోటల్': 'hotel', 'మసీదు': 'masjid', 'చర్చి': 'church', 'గ్రంథాలయం': 'library', 'పోలీస్ స్టేషన్': 'police station', 'పోస్ట్ ఆఫీస్': 'post office', 'పంచాయతీ': 'panchayat', 'పంచాయతి': 'panchayat', 'కల్యాణ మండపం': 'marriage hall', 'కళ్యాణ మండపం': 'marriage hall', 'మెడికల్': 'medical', 'స్వీట్స్': 'sweets',
  # Kannada
  'ಪ್ರೌಢಶಾಲೆ': 'high school', 'ಪ್ರೌಢ ಶಾಲೆ': 'high school', 'ಪ್ರಾಥಮಿಕ ಶಾಲೆ': 'primary school', 'ಶಾಲೆ': 'school', 'ಸ್ಕೂಲ್': 'school', 'ಮಹಾವಿದ್ಯಾಲಯ': 'college', 'ವಿದ್ಯಾಲಯ': 'vidyalaya', 'ಕಾಲೇಜು': 'college', 'ಕಾಲೇಜ್': 'college', 'ಆಸ್ಪತ್ರೆ': 'hospital', 'ದೇವಸ್ಥಾನ': 'temple', 'ದೇವಾಲಯ': 'temple', 'ದೇಗುಲ': 'temple', 'ಬ್ಯಾಂಕ್': 'bank', 'ಹೋಟೆಲ್': 'hotel', 'ಮಸೀದಿ': 'masjid', 'ಗ್ರಂಥಾಲಯ': 'library', 'ಪೊಲೀಸ್ ಠಾಣೆ': 'police station', 'ಅಂಚೆ ಕಚೇರಿ': 'post office', 'ಅಂಚೆ ಕಛೇರಿ': 'post office', 'ಪಂಚಾಯತಿ': 'panchayat', 'ಪಂಚಾಯತ್': 'panchayat', 'ಪಂಚಾಯಿತಿ': 'panchayat', 'ಕಲ್ಯಾಣ ಮಂಟಪ': 'marriage hall', 'ಮೆಡಿಕಲ್': 'medical',
  # Tamil
  'பள்ளிவாசல்': 'masjid', 'மேல்நிலைப் பள்ளி': 'higher secondary school', 'மேல்நிலைப்பள்ளி': 'higher secondary school', 'உயர்நிலைப் பள்ளி': 'high school', 'உயர்நிலைப்பள்ளி': 'high school', 'தொடக்கப் பள்ளி': 'primary school', 'தொடக்கப்பள்ளி': 'primary school', 'நடுநிலைப் பள்ளி': 'middle school', 'நடுநிலைப்பள்ளி': 'middle school', 'பள்ளி': 'school', 'ஸ்கூல்': 'school', 'கல்லூரி': 'college', 'மருத்துவமனை': 'hospital', 'திருக்கோவில்': 'temple', 'திருக்கோயில்': 'temple', 'கோவில்': 'temple', 'கோயில்': 'temple', 'தேவாலயம்': 'church', 'ஆலயம்': 'temple', 'வங்கி': 'bank', 'ஹோட்டல்': 'hotel', 'உணவகம்': 'restaurant', 'நூலகம்': 'library', 'காவல் நிலையம்': 'police station', 'அஞ்சல் நிலையம்': 'post office', 'அஞ்சலகம்': 'post office', 'திருமண மண்டபம்': 'marriage hall', 'மெடிக்கல்': 'medical', 'ஊராட்சி': 'panchayat',
  # Malayalam
  'സ്കൂൾ': 'school', 'വിദ്യാലയം': 'vidyalaya', 'കോളേജ്': 'college', 'കോളജ്': 'college', 'ആശുപത്രി': 'hospital', 'ഹോസ്പിറ്റൽ': 'hospital', 'ക്ഷേത്രം': 'temple', 'അമ്പലം': 'temple', 'മസ്ജിദ്': 'masjid', 'ബാങ്ക്': 'bank', 'ഹോട്ടൽ': 'hotel', 'വായനശാല': 'library', 'പോലീസ് സ്റ്റേഷൻ': 'police station', 'പോസ്റ്റ് ഓഫീസ്': 'post office', 'പഞ്ചായത്ത്': 'panchayat', 'ഓഡിറ്റോറിയം': 'auditorium', 'മെഡിക്കൽ': 'medical', 'ചർച്ച്': 'church'})
def plain(s):
    """one way of writing where Unicode has two: Malayalam's final letters, joiners, nuktas"""
    for a, b in zip('ൺൻർൽൾൿ', ('ണ്', 'ന്', 'ര്', 'ല്', 'ള്', 'ക്')): s = s.replace(a, b)
    return unicodedata.normalize('NFC', s.replace('\u200c', '').replace('\u200d', '')).replace('\u093c', '')
HINDI = dict(sorted(((plain(a), b) for a, b in HINDI.items()), key=lambda x: -len(x[0])))   # the longest first
C.update({'ळ': 'l', 'ऱ': 'r', 'ऩ': 'n', 'ऴ': 'zh'}); V.update({'ऍ': 'a', 'ॲ': 'a', 'ऎ': 'e', 'ऒ': 'o'}); M.update({'ॅ': 'a', 'ॆ': 'e', 'ॊ': 'o'})
def one_script(s):
    """The scripts of India are built alike in Unicode: Bengali, Gujarati, Tamil and so on, each letter as its Devanagari twin"""
    out = []
    for i, c in enumerate(s):
        o = ord(c)
        if c == 'ৎ': out.append('त्')
        elif c in 'ৰৱ': out.append('र' if c == 'ৰ' else 'व')
        elif c == 'ੱ': pass   # Punjabi's sign for a double letter
        elif c == 'ੰ': out.append('ं')
        elif c in 'ୟୱ': out.append('य' if c == 'ୟ' else 'व')
        elif c in 'ଯ' and s[max(i - 1, 0):i] != '୍': out.append('ज')
        elif c == 'য' and s[i + 1:i + 2] != '়' and s[max(i - 1, 0):i] != '্': out.append('ज')   # Jadavpur, not Yadavpur
        elif 0x980 <= o < 0xD80:
            t = chr(0x900 + o % 0x80); out.append(t)
            # in the scripts of the south a word's last consonant keeps its a: Rama, not Ram
            if o >= 0xB80 and t == 'ं' and not ('\u0900' <= (s[i + 1:i + 2] or ' ') <= '\u0dff'): out[-1] = 'म्'   # Ramalayam
            if o >= 0xB80 and t in C and not ('\u0900' <= (s[i + 1:i + 2] or ' ') <= '\u0dff'): out.append('ा')
        else: out.append(c)
    return re.sub('[०-९]', lambda m: str(ord(m[0]) - 0x966), unicodedata.normalize('NFC', ''.join(out))).replace('\u093c', '')
def latin(s):
    if s.isascii(): return s
    s = plain(s)
    for h, e in HINDI.items(): s = s.replace(h, f' {e} ')
    s = one_script(s)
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
        'restro': 'restaurant', 'smt': '', 'pvt': '', 'ltd': '', 'private': '', 'limited': '', 'the': '', 'and': '', 'of': '', 'shri': '', 'shree': '', 'sri': '', 'sree': '', 'jai': '', 'maa': '', 'ma': '', 'dr': '',
        **dict.fromkeys(('bidyalay', 'bidyalaya', 'bidyaloy', 'vidyaloy', 'vidyalya', 'vidhyalay', 'vidhyalaya', 'vidhalaya'), 'vidyalaya'), **dict.fromkeys(('bidyapith', 'vidyapeeth', 'bidyapeeth', 'vidhyapeeth'), 'vidyapith'), 'mahabidyalaya': 'mahavidyalaya', 'mahavidyalay': 'mahavidyalaya', 'mondir': 'temple', 'mosjid': 'mosque',
        **dict.fromkeys(('uccha', 'ucch', 'uchcha', 'uchch'), 'high'), 'prathamik': 'primary', 'prathmik': 'primary', 'balika': 'girls', 'kanya': 'girls', 'rugnalay': 'hospital', 'rugnalaya': 'hospital', 'dawakhana': 'clinic', 'davakhana': 'clinic', 'highschool': 'high school', 'zp': 'zilla parishad', 'zila': 'zilla', 'jilha': 'zilla', 'grampanchayat': 'gram panchayat', 'grampanchyat': 'gram panchayat', 'shaskiya': 'government', 'shashkiya': 'government', 'sarkari': 'government', 'cooperative': 'cooperative', 'sahakari': 'cooperative',
        **dict.fromkeys(('kovil', 'koil', 'koyil', 'devasthanam', 'devasthana', 'devastana', 'devalaya', 'devalayam', 'alayam', 'kshetram', 'kshethram', 'thirukovil'), 'temple'), 'masid': 'mosque', 'pallivasal': 'mosque', **dict.fromkeys(('patasala', 'pathasala', 'pathashala', 'padasala', 'shale', 'shala'), 'school'), **dict.fromkeys(('kalasala', 'kalashala', 'kalaasala'), 'college'), 'aspatre': 'hospital',
        'hss': 'higher secondary school', 'gsss': 'government senior secondary school', 'ggsss': 'government girls senior secondary school', 'gss': 'government secondary school', 'gps': 'government primary school', 'gms': 'government middle school', 'gurdwara': 'gurudwara', 'gurudwar': 'gurudwara', 'mandira': 'temple', 'vidyapitha': 'vidyapith', 'bidyapitha': 'vidyapith', 'prathamika': 'primary', 'sr': 'senior', 'sen': 'senior', 'sec': 'secondary', 'secy': 'secondary', 'ghss': 'government higher secondary school', 'ghs': 'government high school', 'zphs': 'zilla parishad high school', 'zpss': 'zilla parishad secondary school', 'mpps': 'mandal parishad primary school', 'mpups': 'mandal parishad upper primary school', 'glps': 'government lower primary school', 'gups': 'government upper primary school', 'gmps': 'government model primary school', 'pums': 'panchayat union middle school', 'pups': 'panchayat union primary school', 'matric': 'matriculation', **dict.fromkeys(('panchayath', 'panchayathi', 'panchayati', 'panchayti', 'panchayt'), 'panchayat')}
KIND_WORDS = set('temple mosque school college hospital hotel restaurant bank branch atm post office petrol pump station center store shop coaching classes academy institute public high middle primary government clinic medical bihar jharkhand uttar pradesh india state national fuel railway bus stop police thana vidyalaya mahavidyalaya'.split())
def words(s):
    w = re.findall(r'[^\W_]+', unicodedata.normalize('NFKD', latin(s)).encode('ascii', 'ignore').decode().lower())
    w = ' '.join(SAME.get(x, x) for x in w)
    for a, b in (('sh', 's'), ('ph', 'f'), ('w', 'v'), ('ee', 'i'), ('oo', 'u'), ('aa', 'a'), ('chh', 'ch')): w = w.replace(a, b)
    if BENGAL: w = w.replace('v', 'b')
    if SOUTH: w = w.replace('zh', 'l').replace('th', 't').replace('dh', 'd')
    return re.sub(r'\b(\w) (?=\w\b)', r'\1', w).split()   # K N College = KN College
MORE = set("""guest house general insurance company science international jewellers construction enterprises motors electronics hall memorial family new care health sub additional referral community
 pharma lodge market kids emergency trauma consultant institute management research zone point mile zero shopping complex tola office global government higher secondary senior campus junction services service agency agencies traders trading textiles studio mall hostel girls boys inter private nursing home sweets cafe dhaba park garden training education degree utkramit utkramit utkarmit upgraded rajkiya rajkiyakrit krit plus branch cdm finance limited best
 intercollege marble granite tiles fruit fruits juice laundry dry clean cleaners drycleaners tour tours travel travels physiotherapy pathology blood test tyre tyres steel cement paint paints tractor tractors photo optical opticals gold diamond security packers movers property properties consultancy tuition spa salon beauty parlour family diagnostics homeo homoeopathic ayurvedic mall plaza financial life stand headquarter headquarters ghar bhavan building market bazar bazaar marriage banquet residency palace oyo collection garments furniture hardware computer mobile automobiles auto dental care lab labs diagnostic diagnostics sarkar bhawan panchayat pacs district block head sahib wali wala devi baba bar foods eats library society english madhyamik zilla parishad gram karyalay karyalaya kendra lawn lawns tutorial tutorials ashram jewellery clothing footwear variety stores hardwares enterprise mart bakery mistanna mishtan misthan sangh trust cooperative credit patsanstha lower upper elementary matriculation cbse english medium kalyana mandapam mantapa mantap mahal auditorium function convention silks textile textiles readymades provision provisions super bakes bakers mess tiffin bhavan stall point medicals enterprises associates mandal union mart cool senior sahib gurudwara namghar homestay cottage camp camps theka wine""".split())
KW = {y for x in KIND_WORDS | MORE for y in words(x)}
COMMON = set()  # words in very many names of this state, filled by build.py
PLACE = set()   # village, block, town and district words, filled by build.py
LEVEL = [set(words(x)) for x in ('primary', 'middle', 'high', 'girls', 'boys')]
@functools.lru_cache(None)
def tok(a, b): return a == b or (min(len(a), len(b)) >= 4 and difflib.SequenceMatcher(None, a, b).ratio() >= .8)
BRANDS = [set(words(x)) - {'bank', 'of', 'insurance'} for x in ('axis', 'hdfc', 'icici', 'kotak', 'bandhan', 'canara', 'uco', 'indian bank', 'south indian', 'karur vysya', 'city union', 'tamilnad mercantile', 'dhanlaxmi', 'csb', 'union', 'baroda', 'maharashtra', 'overseas', 'central', 'punjab', 'state bank', 'idbi', 'indusind', 'yes', 'ujjivan', 'utkarsh', 'jana', 'fino', 'airtel', 'gramin', 'cooperative', 'federal', 'esaf', 'bharat petroleum', 'hindustan petroleum', 'indian oil', 'reliance', 'nayara', 'essar', 'tata', 'bajaj', 'max', 'star')]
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
  ('computer and online centre', r'sewa kendra|suwidha cent|(cyber|net|internet) ?caf[eé]'), ('mobile and electronics', r'samsung.*caf[eé]|smart ?caf[eé]'),
  ('gas agency', r'bharath ?gas|hp ?gas\b|bharatgas|gas agencies|gas seva|\bindane\b|gramin vitrak|\bhp gas\b|bharat ?gas|gas (agency|service)|गैस'),
  ('insurance', r'insurance|\bergo\b|\blic\b|बीमा'),
  ('atm', r'\batms?\b|एटीएम'),
  ('coaching', r'\btutions?\b|coaching|tution|tuition|\bclasses\b|कोचिंग|क्लासेस|tutorial'),
  ('college', r'kala(s|sh)ala\b|\bpu college|maha[bv]idyalay|\bcolleges\b|\bcollege\b|university|polytechnic|\biti\b|महाविद्यालय|विश्वविद्यालय|कॉलेज|mahavidyalaya'),
  ('school', r'\b(gsss|ggsss|gss|ggss|gms|gmsss|ghps)\b|\bsr\.? ?sec|\bsen\.? ?sec|senior secondary|\bl\.? ?p\.? school|\bm\.? ?e\.? school|jatiya (bi|vi)dyalay|prathamika|gurukul|\b(ghss|hss|ghs|zphs|zpss|mpps|mpups|glps|gups|gmps|pums|pups|amlps|aups|gmups|gwlps)\b|pa(a)?t?ha?(s|sh)ala\b|matric(ulation)?\b|prau?dha ?shale|\bhigher secondary\b|[bv]idyal[ao]y|vidhyalay|hi-?school|highschool|(prathamik|prathmik|madhyamik|kanya|ashram|jeevan|z\.?p\.?|kendra) ?shala\b|शाळा|[bv]idyap(i|ee)th|[bv]idya ?mandir|sishu (niketan|bharati)|\bschool\b|vidyalaya?\b|\bmadarsa|madrasa|\bvidya (mandir|niketan)|विद्यालय|स्कूल|kindergarten|\bu\.?m\.?s\.?\b|shishu mandir|शिशु मंदिर|पाठशाला|maktab'),
  ('post office', r'dak ?ghar|tapal karyalay|post office|डाकघर|डाक घर'),
  ('police', r'police ch(ow|ou|au)k[ie]?[yi]?\b|police (station|thana|chowki|outpost)|\bthana\b(?! (road|chowk))|पुलिस|थाना'),
  ('fuel', r'filling (point|centre|center)|petrol(eum)?|filling station|\bfuel\b|indian ?oil|\bbpcl\b|\bhpcl\b|nayara|\bjio-?bp\b|पेट्रोल|service station'),
  ('bank', r'\bbank\b(?! (road|colony|mor|more))|बैंक'),
  ('medicine shop', r'\bmedicals\b|\bmedplus\b|medi ?shop|pharma\b|pharmacy|chemist|drug|medicos?\b|medical (store|hall|shop|agency)|मेडिकल|jan ?aushadhi|medicine|दवा'),
  ('lab', r'path ?labs?\b|patholog|diagnostic|x-?ray|ultrasound|\bscan\b|जांच|pathkind|redcliffe'),
  ('hospital', r'\bhospitals\b|\buphc\b|aspatre|aspathri|maruthuvamanai|rugnalay|arogya kendra|swasthya kendra|matru ?sadan|matri ?sadan|hospital|nursing home|health cent|\bphc\b|\bchc\b|अस्पताल|हॉस्पिटल|स्वास्थ्य केंद्र|medical college'),
  ('clinic', r'vaidya ?(s|sh)ala|arya ?vaidya|dawakhana|davakhana|दवाखाना|oushadhalay|clinic|\bivf\b|fertility|opticals?\b|\boptics\b|optician|eye ?wear|lens ?kart|dental|dentist|\bdr\.? |physio|homoeo|homeo|क्लिनिक|\beye (care|cent)|ayurved'),
  ('metro station', r'metro station|मेट्रो स्टेशन'),
  ('railway station', r'railway station|junction railway|\bhalt\b|रेलवे स्टेशन'),
  ('bus stop', r'bus (stop|stand)|bus station|बस स्टैंड'),
  ('mosque', r'\bmasid\b|palli ?vasal|juma ?(a|th)? ?masjid|mosjid|masjid|mosque|मस्जिद|dargah|दरगाह|mazar|imambara|eidgah|idgah'),
  ('temple', r'nam ?ghar\b|\bsatra\b|\bg[ou]mpa\b|\bgonpa\b|\bdevta\b|mandira\b|\b(thiru)? ?ko(v|y)?il\b|devas(th|t)ana?m?\b|devalaya?m?\b|kshet?h?ram\b|ambalam\b|derasar|\bamman kovil|\bjinalaya|mondir|\b(kali|durga|shiv) ?bari\b|devasthan\b|buddha ?vihar|\bmandir\b|temple|मंदिर|मन्दिर|devi ?sthan|\bkali ?sthan|shivala|thakur ?bari|ठाकुरबाड़ी|brahm ?(baba )?sthan|\bmath\b|\bstupa\b|monastery|\bbalaji dham\b'),
  ('gurudwara', r'nishan sahib|(darbar|dera) sahib|gurudwara|gurdwara|gurudwar|गुरुद्वारा'),
  ('church', r'\bparish\b|(baptist|presbyterian|catholic) (church|mission|kohhran)|kohhran|biak ?in|cathedral|basilica|prayer (house|hall|tower)|pentecostal|assembly of god|\bcsi\b|gospel|\bchurch\b|chapel|गिरजाघर'),
  ('hall', r'marriage palace|kalyan mandap|kalyana ?(mandap|mantap|mahal)|function hall|auditorium|convention (cent|hall)|party plot|thirumana|samaj ?wadi|mangal ?karyalay|मंगल कार्यालय|\blawns\b|anus?than (bhavan|bhaban|bari)|bibaha|biye ?bari|marriage|banquet|vivah|utsav (hall|bhawan)|community hall|विवाह'),
  ('hotel', r'home ?stay|house ?boat|\bcottages?\b|\bhotel\b|\boyo\b|guest house|\blodge\b|\binn\b|resort|dharam?shala|होटल|\bhostel\b'),
  ('food', r'thukpa|wazwan|\bkulcha|\blassi\b|\bpitha\b|vaishno (dhaba|bhoj)|\btiffins?\b|\bmess\b|udupi|upahar|\bdarshini\b|parotta|biriyani|\bbakes\b|\bbakers\b|cool ?(bar|drinks)|tea ?stall|khaman|farsan|dabeli|kathiyawadi|curry ?point|food ?court|\bamul\b|milk parlou?r|\bidli|sarava?na bhavan|misal|vada ?pav|wada ?pav|khanaval|chat bhandar|mis?h?t+h?ann?a?\b|\bmisti\b|namkeen|tea (stall|house|point)|chinese (corner|center|centre)|upahar ?g(ru|ri)ha?|उपहारगृह|खानावळ|भेळ|restaurant|dhaba|ढाबा|\bcafe\b|café|sweets|mithai|mishthan|biryani|pizza|bakery|\bfast food\b|(?<!modular )\bkitchen\b(?! equip)|रेस्टोरेंट|भोजनालय|bhojnalaya|litti|momo|\bchai\b|burger|\brestro\b|eatery|tandoor|ice ?cream|juice|chaat|\bdosa\b|bikaner'),
  ('travel agency', r'\b(holidays|travels?|tours?|tourism)\b'), ('gym', r'\bgym\b|fitness'), ('salon', r'salon|parlou?r|beauty|\bspa\b|सैलून'),
  ('cinema', r'cinema|talkies|\binox\b|\bpvr\b|multiplex'),
  ('library', r'vachanalay|granthalay|pathagar|granthagar|वाचनालय|ग्रंथालय|library|पुस्तकालय'),
  ('panchayat', r'panchayat(h|hi|i)? (office|bhavan|bhawan)|gram ?panch[ae]?yat (karyalay|office|bhavan|bhawan)|ग्राम ?पंचायत कार्यालय|\bg\.? ?p\.? office|panchayat (bhawan|bhavan|office|sarkar)|पंचायत (भवन|सरकार)|block office|circle office|प्रखंड कार्यालय'),
  ('government office', r'mini secretariat|deputy commissioner|\b(dc|sdm|adc|bdo) office|patwar|block development|taluk? office|village office|sachivalayam|secretariat|municipal|mandal (parishad|office|praja)|sub.?registrar|\brto\b|nagara ?(sabhe|panchayat)|collector ?ate|panchayat samiti|zil+a parishad(?!.*(school|shala))|mahanagar ?palika|\bmunicipality\b|tahasil|तहसील कार्यालय|collectorate|registry office|district administration|zila (prashasan|parishad)|\btehsil\b|\btahsil\b|nagar (nigam|palika|panchayat|parishad)|vikas bhawan|vikas bhavan|\b(sdo|bdo|sdm|dm) office|municipal corporation|तहसील|नगर (निगम|पालिका|पंचायत)'),
  ('finance office', r'gold loan|\bchit ?funds?\b|\bchits\b|\bnidhi (ltd|limited)|\bfinance\b(?!.*(motors|auto))|finserv|financial services|fincorp|\bloans?\b|muthoot|manappuram|microfin'), ('clothes and shoes', r'\bsilks\b|sarees|textiles?\b|ready ?made|jewell?ery|thanga ?maligai|gold covering|[bv]astral[ao]y|[bv]astra\b|swarnalay|swarnakar|कापड|paithani|garment|cloth|saree|\bsari\b|fashion|textile|vastralay|shoes?\b|footwear|boutique|tailor|वस्त्र|\bcollection\b|jewell?er|ज्वेलर्स|abhushan|alankar|swarn|आभूषण'),
  ('mobile and electronics', r'\bmobiles?\b|electronics|computer|telecom|communication|electric|\bcctv\b|laptop|मोबाइल|battery|batteries|इलेक्ट्र'),
  ('vehicles', r'\b(hyundai|kia|maruti|datsun|toyota|volkswagen|skoda|renault|nissan)\b|motors?\b|automobile|\bauto\b|honda|bajaj|\btvs\b|hero\b|suzuki|mahindra|tyres?\b|\bcars?\b|\bbikes?\b|royal enfield|garage|ऑटो|toto|e-?rickshaw|tractor'),
  ('hardware and building', r'hardware|cement|paint|tiles|steel|furniture|sanitary|marble|plywood|फर्नीचर|हार्डवेयर|nuvoco|\biron\b|building material'),
  ('grocery', r'provision|\bmaligai\b|super ?bazaar|margin ?free|\bration shop|fair price|kirana|general stores?|grocery|\bmart\b|super ?market|किराना|जनरल स्टोर|patanjali|dairy|sudha milk|ration|vegetable|bhandar|भंडार'),
  ('shop', r'\btheka\b|wine (shop|store|mart)|liquor|\bahata\b|kr[iu]shi (seva|sewa|kendra)|agro (agenc|service)|fertili[sz]er|pesticide|कृषी|\bseeds\b'), ('studio', r'studio|photo|स्टूडियो'), ('park', r'\bpark\b(?! (road|plaza|inn|hotel))|garden|पार्क|उद्यान'),
  ('computer and online centre', r'xerox|\bakshaya\b|mee ?seva|\be-? ?seva|common service|grama ?one|browsing cent|e-?mitra|maha ?e-? ?seva|setu (kendra|suvidha)|aaple sarkar|tathya ?mitra|sahaj ?(tathya|jan)|sahayata kendra|cyber|\bcsc\b|online|सुविधा|suvidha|vasudha')]]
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
OV.update({'golf_course': 'stadium', 'discount_store': 'shop', 'playground': 'park', 'fire_station': 'fire station', 'nature_reserve': 'sight', 'land_feature': 'sight', 'aquarium': 'sight', 'agricultural_service': 'shop', 'government_department': 'government office', 'farmers_market': 'market', 'theatre_venue': 'hall', 'cultural_center': 'hall', 'sport_field': 'stadium', 'second_hand_store': 'shop', 'swimming_pool': 'gym', 'fort': 'sight', 'castle': 'sight', 'beach': 'sight', 'national_park': 'sight', 'animal_attraction': 'sight', 'zoo': 'sight', 'waterfall': 'sight', 'campground': 'hotel'})
WEAK -= {'community_center'}; WEAK |= {'military_site', 'forest', 'radio_station', 'public_plaza', 'condominium', 'bridge', 'geographic_entities', 'apartment', 'canal', 'mountain', 'lake', 'river', 'place_of_worship', 'family_service', 'sport_or_recreation_club', 'public_utility', 'environmental_or_ecological_service'}
ACADEMY = re.compile(r'\bacademy\b(?!.*(sport|cricket|dance|music|gun|martial))|\binstitute\b(?!.*medical)', re.I)
NEARBY = re.compile(r'(?<=...)[\s,(-]+\b(near|opp|opposite|behind|next to|beside|in between|in ?front of)\b.*', re.I)
def kind(name, given):
    name = NEARBY.sub('', name)   # 'Hotel Grand near Railway Station' is a hotel
    other = '' if name.isascii() else latin(name)
    for k, r in RULES:
        if r.search(name) or other and r.search(other):
            # in most of India a "Hotel" is often only a place to eat
            return 'food' if k == 'hotel' and OV.get(given) == 'food' and not re.search(r'\boyo\b|guest house|\blodge|\binn\b|resort|dharam?shala|hostel|residency|palace', name, re.I) else k
    k = OV.get(given) or ('' if given in WEAK else 'business')
    return 'coaching' if k in ('business', 'shop', 'office', 'grocery') and ACADEMY.search(name) else k
FAR = {'post office': 1300, 'school': 700, 'college': 900, 'hospital': 600, 'railway station': 1300, 'police': 1300, 'temple': 300, 'panchayat': 1300, 'government office': 700, 'cinema': 800, 'bank': 150, 'atm': 60, 'bus stop': 330, 'gas agency': 200, 'insurance': 60, 'metro station': 400}   # metres; 250 for the rest
SHOPS = {'shop', 'business', 'grocery', 'clothes and shoes', 'mobile and electronics', 'hardware and building', 'vehicles', 'studio', 'salon', 'computer and online centre', 'office', 'factory', 'wholesaler', 'home services', 'printing shop', 'travel agency', 'property dealer', 'courier', 'lawyer', 'pet shop', 'laundry'}
GROUPS = [{'school', 'college', 'coaching'}, {'hospital', 'clinic', 'lab', 'medicine shop'}, {'hotel', 'food', 'hall'}, {'temple', 'mosque', 'church', 'gurudwara', 'sight'}, {'panchayat', 'government office', 'police', 'fire station'}, SHOPS, {'park', 'sight'}, {'bank', 'finance office'}, {'fuel', 'gas agency'}]
@functools.lru_cache(None)
def fits(a, b): return a == b or any(a in g and b in g for g in GROUPS) or 'business' in (a, b)
# ---------- names that are no place: pages of students, fans and parties, and a person's name alone
NOT_A_PLACE = re.compile(r'confessions?\b|\bmemes?\b|\bvlogs?\b|\bshayari\b|\balumni\b|\bfan ?(club|page)\b|\bfans$|(?<!food )\blovers?$|\b(students?|batch|friends) (of|group|union)\b|\bex-?students?\b|\bbatch \d|\b(19|20)\d\d batch\b|\bpage\b$|\bwhatsapp\b|\btelegram\b|\bwe (love|support)\b|^i love\b(?!.*(restaurant|cafe|pizza|food))|\bunofficial\b|\byoutuber?\b', re.I)
MILITARY = re.compile(r'\b(military|army|air ?force|naval|cantt|cantonment|garrison|regiment(al)?|battalion|bn|crpf|bsf|cisf|itbp|ssb|assam rifles|ordnance|brigade|drdo)\b.*\b(?<!cantonment )(base|station|camp(us)?|cantt|area|unit|hq|headquarters?|depot|centre|center|lines|office|gate|group|sector|bn|battalion|range|factory)\b|^(army|military) cantt', re.I)   # not on the map, except their schools, hospitals, banks and shops
DUTY = {'business', 'office', 'government office', 'factory', ''}   # the kinds that such a site gets here
SURNAMES = set("""kumar kumari singh sharma verma gupta yadav jha mishra prasad devi khan ansari alam das roy ghosh mondal mandal sarkar biswas dey paul mukherjee banerjee chatterjee dutta bose sen saha haldar halder patil jadhav pawar shinde gaikwad kadam chavan bhosale deshmukh kulkarni joshi
  meena jat choudhary chaudhary chowdhury saini gurjar rathore rajput patel thakur tiwari pandey dubey shukla mahto sahu rahman hussain sheikh shaikh islam ali rao reddy nair soni prajapati kushwaha maurya chauhan solanki rawat bhagat paswan nath mahato sinha srivastava tripathi dwivedi chaturvedi upadhyay naidu gowda shetty hegde bhat pillai menon iyer iyengar shah mehta desai parmar vaghela makwana chaudhari jadeja gohil dave trivedi varghese thomas george joseph sandhu gill sidhu dhillon grewal brar negi rawat bisht dogra bhatt wani behera sahoo mohanty nayak pradhan swain jena gogoi saikia borah baruah barua kalita deka hazarika debbarma""".split())
WITH_A_NAME = {'lawyer', 'clinic', 'insurance', 'property dealer', 'hospital', 'college', 'church', 'mosque', 'sight'}   # there a person's name is the name of the place
def no_place(name, k, given, sure=False):
    """sure: it has a website or a very high score, so a name like K.C. Das is a shop"""
    if NOT_A_PLACE.search(name): return 'page, not a place'
    if k in DUTY and MILITARY.search(name) and not re.search('cantonment board', name, re.I): return 'military'
    w = re.findall(r'[a-z]+', name.lower())
    if sure or k in WITH_A_NAME or not name.isascii() or not 2 <= len(w) <= 3 or re.search(r"[^A-Za-z .]", name): return ''
    if {'st', 'fort', 'and'} & set(w): return ''
    return 'only a person\'s name' if w[-1] in SURNAMES and not any(r.search(name) for _, r in RULES) and not (set(words(name)) & KW) else ''
