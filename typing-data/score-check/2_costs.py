"""Step 2. What the scorer charges for every one of those words, on the layout it was typed on.

    CHECK_OUT=out python3 2_costs.py        (about 15 seconds)

Reads CHECK_OUT/words.json and writes CHECK_OUT/costs.json. Every key is where the typist's data says it is, pressed by the finger the data says."""
import collections, json, multiprocessing as mp, os, sys
OUT = os.environ.get('CHECK_OUT', '.'); HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '..', 'scorer'))
import troter
FINGER = dict(LP=0, LR=1, LM=2, LI=3, LT=4, RT=5, RI=6, RM=7, RR=8, RP=9); HOME = 1

def board(x):
    """the typist's keyboard and layout, the way the scorer reads them"""
    P = {c: (int(v[0][1]), float(v[0][2]), FINGER[v[0][3]]) for c, v in x['keys'].items() if v[0][3] in FINGER and FINGER[v[0][3]] not in (4, 5)}
    share = min(v[0][4] / sum(q[4] for q in v) for v in x['keys'].values())             # how often the letters come from their usual key and finger
    if len({p[0] for p in P.values()}) > 3: P = {c: p for c, p in P.items() if HOME - 1 <= p[0] <= HOME + 1}
    shift = {-1: 0, 0: .25, 1: .75} if x['board'] == 'rowstag' else {-1: 0, 0: 0, 1: 0}      # an ordinary keyboard's stagger, in keys
    cols = sorted({p[1] for p in P.values()}); at = {(p[0], p[1]): (c, p[2]) for c, p in P.items()}; rows, fingers, places = [], [], []
    for r in (HOME - 1, HOME, HOME + 1):
        rows.append(' '.join(at.get((r, c), ('skip', 0))[0] for c in cols)); fingers.append(' '.join(str(at.get((r, c), ('skip', 3))[1]) for c in cols))
        places.append([[round(c + shift[r - HOME], 4), float(r - HOME + 1)] for c in cols])
    thumbs = [['skip', 'space', 'skip'], ['skip'] * 3]
    if x['space'] == 'rt': thumbs.reverse()
    b = dict(fingermap=fingers, altFingermap=[' '.join('-' for _ in cols)] * 3, physical=places, thumbPhysical=[[[3 + i, 4.0] for i in range(3)], [[6 + i, 4.0] for i in range(3)]],
             scissorRowPitch=1.0, fingerDriftMM=[6.56, 3.02, 0.0, -3.70])
    return b, rows, thumbs, P, share

S = None
def costs(x):
    global S
    if S is None: S = troter.Scorer()
    b, rows, thumbs, P, share = board(x); t = S.p.text; kinds = dict(key=0, pair=1, skip=2, triple=3)
    S.add_text('all', x['text'], cleaned=False); full = S.evaluate(b, rows, {}, thumbs, {}, 'all')
    def word(w):
        """points for one word, by part of the score. Hand and finger load are left out: they are about a whole text"""
        S.texts['w'] = troter.codes(w + '0'); S._typed.clear(); S._wd.pop('w', None); S._fold.pop('w', None); e = S.evaluate(b, rows, {}, thumbs, {}, 'w')
        n = len(w); N = (n, n - 1, max(n - 2, 0), max(n - 2, 0)); g = collections.Counter()
        for l in S.p.lines:
            if l['is'] in ('left hand', 'right hand') or l['is'].startswith('finger ') and l['is'][7:].isdigit(): continue
            g[l.get('group', 'other')] += l['points'] * e['measures'][l['id']] * N[kinds[l['of']]] / 100
        f = e['flow']; m = n + 1
        g['Rolls'] += (t['fourth_step_of_a_run'] * f[1] + t['later_steps_of_a_run'] * f[2] + t['roll_after_same_finger'] * f[3]) * m / 100
        g['One key between'] += t['same_finger_two_between'] * f[0] * m / 100; return g
    first = {c: word(c)['Key places'] for c in P}; out = {}
    for w in x['words']:
        if len(w) < 2 or not w.isalpha() or not all(c in P for c in w): continue
        g = word(w); g['Key places'] -= first[w[0]]; out[w] = dict(g)                    # the clock starts at the first letter, so its own key is free
    return dict(score=full['score'] - full['rules_cost'], rows=rows, share=share, cost=out)

if __name__ == '__main__':
    R = json.load(open(OUT + '/words.json'))
    with mp.Pool(4) as p: C = p.map(costs, R, chunksize=1)
    json.dump(C, open(OUT + '/costs.json', 'w')); print(len(C), 'combinations scored')
    print('QWERTY as read from the data:', next(c['rows'] for x, c in zip(R, C) if x['layout'] == 'QWERTY'))
