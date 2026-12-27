"""One way of writing for names, for searching: "Choudhary Vidhyalaya", "Chaudhari Vidyalay" and "चौधरी विद्यालय" come out alike.
The app does the same in js/fold.js: both must stay alike, letter for letter (tests/fixtures/fold.json there is made by `python3 states/fold.py`)."""
import functools, os, re, sys, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rules import HINDI, V, M, C, one_script, plain
INDIAN = re.compile('[\u0900-\u0d7f]')
SOUTH = re.compile('[\u0b00-\u0d7f]')   # from Odia on, a consonant keeps its a: Bengaluru
@functools.lru_cache(200000)
def roman(s):
    """A name in English letters, from any script of India. A short a between two syllables is silent in the north: Kanpur, not Kanapur."""
    if not INDIAN.search(s): return s
    silent = not SOUTH.search(s); s = plain(s)
    for h, e in HINDI.items():
        if h in s: s = s.replace(h, f' {e} ')
    s = one_script(s); out = []
    for i, c in enumerate(s):
        n = s[i + 1] if i + 1 < len(s) else ' '
        if c in C: out.append(C[c] + ('' if n in M or n == '्' or not ('\u0900' <= n <= '\u097f') else 'ə'))
        elif c in V: out.append(V[c])
        elif c in M: out.append(M[c])
        elif c in 'ंँ': out.append('n')
        elif c not in '्ः': out.append(c)
    s = ''.join(out)
    if silent: s = re.sub('ə(?=[^aeiouə\\W]h?[aeiou])', lambda m: '' if re.search('[aeiouə][^aeiouə\\W]h?$', s[:m.start()]) else 'a', s)
    return s.replace('ə', 'a')
RULES = [(re.compile(a), b) for a, b in (('sch', 'sk'), ('chh?', 'C'), ('c(?=[eiy])', 's'), ('ck', 'k'), ('c', 'k'), ('sh', 's'), ('ph', 'f'), ('([bdgjkt])h', r'\1'), ('q', 'k'), ('x', 'ks'), ('w', 'v'), ('z', 'j'), ('ee', 'i'), ('oo', 'u'), ('au|ou', 'o'), ('y', 'i'), ('n(?=[pbm])', 'm'),
  (r'(.)\1+', r'\1'), ('(?<=[aeiou])h$', ''), ('(?<=..)a$', ''), ('C', 'c'))]
ALIAS = {'center': 'centre', 'stet': 'state', 'stor': 'store', 'stors': 'stores', 'galri': 'gallery', 'medikals': 'medicals', 'medikal': 'medical', 'govt': 'government', 'gurdwara': 'gurudwara', 'temple': 'mandir', 'mosque': 'masjid', 'vidyalya': 'vidyalaya', 'vidhalaya': 'vidyalaya', 'bidyalaya': 'vidyalaya', 'and': '', 'the': '', 'of': '', 'ka': '', 'ki': '', 'ke': ''}
@functools.lru_cache(1000000)
def fold(w):
    w = ALIAS.get(w, w)
    for a, b in RULES: w = a.sub(b, w)
    return w
@functools.lru_cache(200000)
def keys(name):
    """The words of a name, each as it is compared"""
    s = ''.join(c for c in unicodedata.normalize('NFKD', roman(name)) if not unicodedata.combining(c)).lower()
    return tuple(k for w in re.split('[^a-z0-9]+', re.sub("[.'’]", '', s)) for k in (fold(w),) if k)
if __name__ == '__main__':   # what the app's own version is tested with
    import csv, glob, gzip, json, random
    random.seed(4); L = []
    for f in sorted(glob.glob(os.path.dirname(os.path.abspath(__file__)) + '/*.csv.gz')):
        if f.count('.') > 2: continue
        R = [x for r in csv.DictReader(gzip.open(f, 'rt')) for x in (r['name'], r['hindi']) if x]; I = [x for x in R if INDIAN.search(x)]
        L += random.sample(R, min(15, len(R))) + random.sample(I, min(35, len(I)))
    json.dump([[n, ' '.join(keys(n))] for n in dict.fromkeys(L)], sys.stdout, ensure_ascii=False, indent=0)
