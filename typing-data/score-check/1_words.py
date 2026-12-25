"""Step 1. For every TypeGG typist and layout: which keys they really pressed, and how long each word took.

    TYPEGG_CLEAN=path/to/clean CHECK_OUT=out python3 1_words.py        (about 90 seconds)

TYPEGG_CLEAN is the folder "clean" of TypeGG's public donations (https://tgg.akl.gg, CC0). Writes CHECK_OUT/words.json.
A word counts only if it was typed without a mistake and without a pause. Its time runs from its first letter's press to its last one's."""
import collections, gzip, json, multiprocessing as mp, os, statistics as st
DATA = os.environ['TYPEGG_CLEAN']; OUT = os.environ.get('CHECK_OUT', '.')
RACES = 9000                 # races read per person, spread evenly over all of theirs
PAUSE = 600                  # ms: a word with a gap this long is left out
LETTERS = set('abcdefghijklmnopqrstuvwxyz')

def add_word(d, run, text):
    """run: the presses of letters typed right, one after another"""
    if len(run) < 2: return
    a, b = run[0]['i'], run[-1]['i']
    starts = a == 0 or text[a - 1] == ' '
    ends = b + 1 == len(text) or not (text[b + 1].isalpha() or text[b + 1] in "'-")
    if not (starts and ends and all(q['i'] == a + j for j, q in enumerate(run))): return
    gaps = [q['dt'] for q in run[1:]]
    if max(gaps) < PAUSE: d['words'].setdefault(text[a:b + 1], []).append(sum(gaps)); d['letters'] += len(gaps); d['ms'] += sum(gaps)

def person(f):
    found = {}
    try:
        n = sum(1 for _ in gzip.open(f'{DATA}/{f}', 'rb')); every = max(1, n // RACES)
        with gzip.open(f'{DATA}/{f}', 'rt') as g:
            for i, line in enumerate(g):
                if i % every: continue
                r = json.loads(line); y = r['layout']
                if not r.get('decoded') or y.get('unreliable'): continue
                k = (y['name'], y['board'], y['altsMode'], bool(y.get('magic')), y.get('space') or 'none')
                d = found.setdefault(k, dict(keys={}, words={}, races=0, wpm=[], letters=0, ms=0, text=[]))
                d['races'] += 1; d['wpm'].append(r['race'].get('wpm') or 0); d['text'].append(r['text']); run = []
                for q in r['keystrokes']:
                    c, z = q.get('ch'), q.get('key')
                    if z and c in LETTERS and q.get('kept'): d['keys'].setdefault(c, collections.Counter())[(z['k'], z['row'], z['col'], z['finger'])] += 1
                    if q['op'] == 'type' and q.get('kept') and q.get('ok') and c in LETTERS and z: run.append(q)
                    else: add_word(d, run, r['text']); run = []
                add_word(d, run, r['text'])
    except Exception as e: return repr(e), []
    out = []
    for i, (k, d) in enumerate(found.items()):
        if d['letters'] < 20000: continue
        out.append(dict(who=f.split('-')[0], layout=k[0], board=k[1], alts=k[2], magic=k[3], space=k[4], races=d['races'], wpm=st.median(d['wpm']), mean=d['ms'] / d['letters'],
                        keys={c: [list(a) + [n] for a, n in s.most_common(4)] for c, s in d['keys'].items()},
                        words={w: [len(v), sum(v) / len(v), st.median(v)] for w, v in d['words'].items() if len(v) >= 5}, text=' '.join(d['text'][:1500]).lower()))
    return None, out

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); files = sorted((f for f in os.listdir(DATA) if os.path.getsize(f'{DATA}/{f}') > 1.5e5), key=lambda f: (-os.path.getsize(f'{DATA}/{f}'), f)); R = []
    with mp.Pool(4) as p:
        for error, o in p.imap(person, files):
            if error: print('left out one file:', error)
            R += o
    json.dump(R, open(OUT + '/words.json', 'w')); print(len(R), 'combinations of a typist and a layout')
