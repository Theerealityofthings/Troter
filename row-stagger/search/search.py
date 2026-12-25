#!/usr/bin/env python3
"""Tetra layout search T33, with Troter's own scorer: one board (1/2 top, 1/2 bottom, both hands), nothing held in place.
T31 fine-tunes the prices: every round is the same search with one family of prices at another level (variants.py), from the same starts; each level is searched with more than one set of random numbers; ratios.py compares what the rounds found.


Starts   the best different layouts of T26, T27 and of the rounds before by this version's prices, and random ones (T26: half of them, but only two in the last round).
Text     T33: an even mix of four types of typing: web pages, Reddit comments, typing quotes and chat (type_web, type_reddit, type_quotes, type_chat), or the text
         that TETRA_CORPUS names. Of every type a part the search never sees is kept back as a check (check_web and so on; for quotes that is TypeGG).
Stage 1  every start in its own process: polish, a wide rule search, then rounds of shaking letters and rules. A fifth of the time.
Sharing  short rounds (about 7 minutes in an hour's run): the best different layouts go on, each also offered every rule that any search has
         found so far. T20's searches found nearly all they were going to find within 4 minutes of such a round.
         T29: two of them. The first takes every layout of stage 1, however far behind, because that is where random starts gain most.
Finals   the best seven twice more, from there (T29: only in the last round).
Ranking  T29: by the score after the whole-text check (which fingers really are free when all the letters around a pair count).
Trim     the best layouts with 80, 60, 40, 30, 20 and 10 rules, to show what the rest are worth.
"""
import os, re, sys, json, time, shutil, collections, random, argparse, multiprocessing as mp
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
MIRROR = os.environ.get("TETRA_MIRROR", "none")      # T21: none: every letter has one key. last two: mirrored letters by a fixed rule you know before the press, the thumb copy when one of the two keys before was on the letter's finger; last: only the one before; around: the next keys count too (until T20)
CFG = {"look": "around" if MIRROR == "none" else MIRROR, "A": ["magic", "shift", "x"], "B": ["x", "space", "enter"], "aside": 1, "dup": None, "mode": "opp", "x": None}
HALF = (-2,) * 6
KINDS = ('magic', 'magic2', 'mswap', 'adapt', 'adapt2', 'cswap', 'rot', 'wpair')
E = {'magic': {}, 'adapt': {}, 'chiral': False, 'thumb': {}, 'mswap': {}, 'magic2': {}, 'adapt2': {}, 'cswap': {}, 'wpair': {}}

RAND = ["< x l d m w f y o u - >", "b n r t s g . h a e i ,", "| q j k c v ' p \" z ? &"]      # (shuffled for the random starts)
THR = float(os.environ.get('T9_THR', '.05'))      # what a rule must earn to be kept
MTHR = float(os.environ.get('T11_MTHR', '.5'))      # what a mirrored key must earn to be kept
PTHR = float(os.environ.get('T12_PTHR', '.05'))      # what a Magic rule that types several letters must earn: about one press saved in 3,000
FTHR = .03      # what each rule of a swap family must earn (the same swap after 3 or more letters)
TH = lambda x: dict(CFG, **x) if isinstance(x, dict) else dict(CFG, x=x, xa=True, xb=False, xf=False) if x else dict(CFG)      # a letter on the thumb: beside Shift


def versions(n=10):
    """name: (start rows or None, rules, mirrored letters). The best of starts.json and of T29's results in the folder next to this one (T31: and T30's, not this folder's own rounds),
    by this round's prices; two layouts that share most of their keys count as one. T29_BEST: how many of them; random starts fill the other places."""
    n = int(os.environ.get('T29_BEST', n))
    import glob
    import driver as d, geo
    globals().update(d=d, geo=geo, S=d)      # (for fit and no_shift_letter)
    geo.STEP = .25; geo.SHARE_MM = 10.7; geo.KEYS16 = True; got = []
    for r in json.load(open(os.path.join(HERE, 'starts.json'))): got.append((r['name'], r['rows'], r['rules'], r.get('mir')))
    for f in sorted(glob.glob(os.path.join(HERE, '..', 'Tetra_T29', 'results', '*', 'phase2.json')) + glob.glob(os.path.join(HERE, '..', 'Tetra_T30', 'results', '*', 'phase2.json')) + glob.glob(os.path.join(HERE, '..', 'Tetra_T31', 'results', '*', 'phase2.json')) + glob.glob(os.path.join(HERE, '..', 'Tetra_T32', 'results', '*', 'phase2.json')) + glob.glob(os.path.join(HERE, '..', 'Tetra_T32b', 'results', '*', 'phase2.json'))):      # T31: T29's and T30's results, and none of this folder's, so every round has the same starts. T30's rounds had other prices: their best eight each
        try:
            J = json.load(open(f)); J = J[:8] if any(os.sep + t + os.sep in os.path.abspath(f) for t in ('Tetra_T30', 'Tetra_T31', 'Tetra_T32', 'Tetra_T32b')) else J; top = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(f)))); v = os.path.basename(top)[6:] if top != HERE else 'round ' + (re.findall(r'_r(\d+)$', os.path.dirname(f)) or ['?'])[0]; kinds = collections.Counter()
            for q in J:      # the best two of each start
                nm = re.sub(r'( again| \(\d+\)| [ab]$)+', '', q['name']); kinds[f, nm] += 1      # T33: counted for each results file (it was for all files together, which left out the best layouts of later rounds)
                if kinds[f, nm] <= 2: got.append((q['name'] if v[0] != 'T' and q['name'].startswith(('T26', 'T27', 'T28', 'round')) else f'{v} {nm}', q['rows'], q['rules'], q.get('x') if isinstance(q.get('x'), dict) else q.get('mir')))
        except Exception as e: print('  left out:', os.path.basename(f), type(e).__name__)
    import hashlib
    PR = os.environ.get('T30_PRICES') or 'prices.toml'; cf = os.path.join(HERE, 'results', f'starts_scored_{PR[:-5]}.json'); ver = hashlib.md5(b''.join(open(os.path.join(HERE, f), 'rb').read() for f in ('troter.c', 'troter.py', PR, 'driver.py', 'geo.py', 'search.py')) + d.CORPUS.encode()).hexdigest()      # T30: one file for each price list
    try: cache = json.load(open(cf)); cache = cache if cache.get('version') == ver else {'version': ver}
    except Exception: cache = {'version': ver}
    L = []; seen = set()
    for name, rows, rules, mir in got:
        mir = dict(mir or {}, mode='own', **({'m': ['', '']} if MIRROR == 'none' else {}))
        k = json.dumps([rows, rules, mir], sort_keys=True)
        if k in seen: continue
        seen.add(k)
        if k in cache:      # T29: scored in an earlier round
            c = cache[k]
            if c: L.append((c[0], name, c[1], c[2], c[3]))
            continue
        cache[k] = None
        try:
            moved = bool((mir or {}).get('x')); mir = no_shift_letter(mir or {}); d.T3 = dict(json.loads(json.dumps(CFG)), **mir); geo.set_board18('flat', HALF, HALF); ru = d.unclean(rules)
            if moved: rows, ru = fit(rows, ru, d.T3); rows = d.improve(rows, ru)      # T25: what was beside Space gets a finger key; a letter beside Shift gets a finger key for its capital; then the keys settle
            if not d.complete(rows, ru): continue
            L.append((d.eval_rules(rows, 0, ru), name, rows, d.clean(ru), mir)); cache[k] = [L[-1][0], *L[-1][2:]]
        except Exception as e: print('  left out:', name, type(e).__name__)
    try: os.makedirs(os.path.dirname(cf), exist_ok=True); json.dump(cache, open(cf + '.new', 'w')); os.replace(cf + '.new', cf)
    except Exception as e: print('  (the scores of the starts were not saved)', type(e).__name__)
    L.sort(key=lambda t: -t[0]); V = {}; keys = lambda rows: ' '.join(rows).split(); near = lambda a, b: sum(x == y for x, y in zip(keys(a), keys(b)))
    for far in (26, 99):      # first only layouts that differ in 14 keys or more (of 39 places, 6 of them empty; until T25: 20); the rest fill what is left
        for sc, name, rows, rules, mir in L:
            if len(V) >= n: break
            if name in V and V[name][0] == rows or any(near(rows, v[0]) >= far for v in V.values()): continue
            nm = name; i = 2
            while nm in V: nm = f'{name} {i}'; i += 1
            V[nm] = (rows, rules, mir); print(f'  start: {sc:7.2f}  {nm}', flush=True)
    sd = int(os.environ.get('T29_ROUND', 0) or 0)
    if sd >= 2:
        # T33: in T32 the repeats of a round came out the same, because the best starts were the same and the search from a start has no chance in it.
        # From random numbers 2 on, every best start has pairs of keys traded at random (4 pairs with random numbers 2, 6 with 3, 8 with 4: three pairs were not
        # enough, the search undid them), so a repeat has to find its own way back or elsewhere.
        rnd = random.Random(7000 + sd); W_ = {}
        for nm, (rows, rules, mir) in V.items():
            g = [r.split() for r in rows]; cells = [(i, j) for i in range(3) for j in range(len(g[i])) if g[i][j] not in '<>|&']
            for _ in range(2 * sd):
                (i, j), (e, f_) = rnd.sample(cells, 2); g[i][j], g[e][f_] = g[e][f_], g[i][j]
            W_[nm + ' shaken'] = ([' '.join(r) for r in g], rules, mir)
        V = W_; print(f'  (random numbers {sd}: each of these starts has {2 * sd} pairs of keys traded at random)', flush=True)
    d.T3 = None
    for i in range(max(5, 14 - len(V))): V[f'random {i + 1}'] = (None, None, None)
    return V


def winit(q, out):
    wid = q.get()
    global d, geo, S, C, OUT
    OUT = out
    import driver as d, geo, compare as C
    S = d
    geo.STEP = .25; geo.SHARE_MM = 10.7; geo.KEYS16 = True
    d.T3 = json.loads(json.dumps(CFG)); geo.set_board18('flat', HALF, HALF)
    # quick scores use 1 million characters taken evenly from the whole text
    n = len(d.RAW_CASE); k = 40; L = 25000
    d.set_screen(' '.join(d.RAW_CASE[i * n // k:i * n // k + L] for i in range(k)))
    random.seed(1000 + wid + 100 * int(os.environ.get('T29_ROUND', 0)))      # (every round has its own random starts)


def ev(rows, ru, tag='ev'): return d.eval_rules(rows, 0, ru, tag)


QTOL = .02
def screen(rows, sets, t_end=None):
    """quick scores; screen.q: the same without the points for saved presses"""
    out = []; screen.q = []
    for i in range(0, len(sets), 24):
        if t_end and time.time() > t_end: break
        out += d.eval_many([(rows, 0, r) for r in sets[i:i + 24]], tag='sq', screen=True); screen.q += d.LASTQ
    return out


def wide(rows, ru, extra=()):
    """Rule candidates of every kind, by how often the letters occur: not only for same-finger pairs, as before T8."""
    I = d.keyinfo(rows); N = d.N; BI = d.BI; T = d.tri_all(); on = lambda k: k in I and k in d.RULECH
    KS = [k for k in I if k in d.RULECH]; fing = lambda k: I[k]['f']; low = set(d.LOWDBL); c = []
    cost = lambda k, a: abs(I[k]['r'] - 1) + (1 if fing(k) in (0, 9) else 0) + (0 if (fing(k) <= 4) != (fing(a) <= 4) else .5)
    mags, ads = d.candidates(rows, 0, ru); c += list(extra) + mags + ads
    for a in low:
        if on(a):
            c += [('magic', a, z) for z in sorted((k for k in KS if k != a), key=lambda k: -BI[a + k])[:8]]
    n = 0
    for bg, _ in BI.most_common(600):
        a, z = bg
        if a == z or not on(a) or not on(z): continue
        ks = sorted((k for k in KS if k not in (a, z) and BI[a + k] / N < 3e-5 and fing(k) != fing(a)), key=lambda k: cost(k, a))[:2]
        c += [('adapt', a, z, k) for k in ks]; n += 1
        if n >= 130: break
    n = m = 0
    for g, _ in T.most_common(4500):
        x, y, z = g
        if z == y or not (on(x) and on(y) and on(z)): continue
        if y in low and m < 160: c.append(('magic2', x, y, z)); m += 1
        if n < 130:
            ks = sorted((k for k in KS if k not in (x, y, z) and T.get(x + y + k, 0) / N < 4e-6 and fing(k) not in (fing(x), fing(y))), key=lambda k: cost(k, y))[:2]
            if T.get(x + y + y, 0) / N < 4e-6 and fing(y) != fing(x) and x != y: ks = [y] + ks
            c += [('adapt2', x, y, z, k) for k in ks]; n += 1
    c += both(I, KS) + spaced(I, KS) + rots(I, KS, ru)
    L = [k for k in KS if fing(k) <= 4]; R = [k for k in KS if fing(k) >= 5]
    c += [('cswap', a, b) for a in L for b in R] + [('cswap', b, a) for a in L for b in R]
    return [k for k in dict.fromkeys(c) if valid(ru, k)]


def both(I, KS, n1=240, n2=170):
    """T9: swaps where BOTH letters are common after the trigger (T8 only offered a key that hardly ever follows it).
    With F = how often a letter follows and C = how awkward its key is there, trading i and j gains (Fi-Fj)(Ci-Cj)."""
    BI = d.BI; T = d.tri_all(); N = d.N; o1 = []; o2 = []; x0 = (d.T3 or {}).get('x')
    def cost(a, k):
        A, K = I.get(a), I[k]; c = .8 * abs(K['r'] - 1) + (.5 if K['f'] in (0, 9) else 0)
        if not A or a == k or (A['f'] <= 4) != (K['f'] <= 4): return c
        if A['f'] == K['f']: return c + d.wsfb(a, k, I)[0] * (2.2 if A['alt'] or K['alt'] else 6)
        dr = abs(A['r'] - K['r']); st = max((max(abs(A['x'] - K['x']) - .25, 0) / abs(A['f'] - K['f'])) ** 2 - 1, 0)
        return c + (2.2 if dr == 2 else .5 if dr == 1 else 0) + 1.5 * min(st, 2)
    trig = [a for a in list(KS) + ([x0] if x0 else [])]
    C = {a: {k: cost(a, k) for k in KS} for a in trig}
    for a in trig:
        for i, p in enumerate(KS):
            for q in KS[i + 1:]:
                if a in (p, q): continue
                g = (BI[a + p] - BI[a + q]) * (C[a][p] - C[a][q])
                if g > 0: o1.append((g, ('adapt', a, p, q)))
    ctx = {}
    for g, n in T.most_common(6000): ctx.setdefault(g[:2], {})[g[2]] = n
    for (x, y), F in ctx.items():
        if y not in C: continue
        X = I.get(x); e = {k: C[y][k] + (3.5 if X and k != x and X['f'] == I[k]['f'] and not (X['alt'] or I[k]['alt']) else 0) for k in KS}
        for p in F:
            if p not in e: continue
            for q in KS:
                if q == p or y in (p, q): continue
                g = (F[p] - F.get(q, 0)) * (e[p] - e[q])
                if g > 0: o2.append((g, ('adapt2', x, y, p, q)))
    o1.sort(key=lambda t: -t[0]); o2.sort(key=lambda t: -t[0])
    return [c for _, c in o1[:n1]] + [c for _, c in o2[:n2]]


def long_(ru, k):
    """does this rule (as d._removals names it, or a candidate) type several letters?"""
    return k[0] == 'wpair' or (k[0] == 'magic' and len(k[2] if len(k) > 2 else ru['magic'].get(k[1], '')) > 1) or (k[0] == 'magic2' and len(k[3] if len(k) > 3 else ru['magic2'].get(tuple(k[1:3]), '')) > 1)


PHR = None
def phrase_list():
    """T12: what Magic could type whole: after one or two characters (Space too), 2 to 5 letters, with or without the Space after
    the word. In the order of the presses saved, at most four endings for each start."""
    global PHR
    if PHR is None:
        T = d.SCREEN_RAW_CASE; n = len(T); ok = set('abcdefghijklmnopqrstuvwxyz'); got = []
        for a in (1, 2):
            for b in (2, 3, 4, 5):
                c = collections.Counter(T[i:i + a + b] for i in range(n - a - b))
                for g, v in c.most_common(6000):
                    x, o = g[:a], g[a:]
                    if (b - 1) * v / n < 2e-4: break
                    if set(x) <= ok | {' ', "'", ','} and x != '  ' and set(o[:-1]) <= ok | {"'"} and o[0] in ok and o[-1] in ok | {' '}: got.append(((b - 1) * v / n, ('magic', x, o) if a == 1 else ('magic2', x[0], x[1], o)))
        got.sort(key=lambda t: -t[0]); m = collections.Counter(); PHR = []
        for v, c in got:
            m[c[:-1]] += 1
            if m[c[:-1]] <= 4: PHR.append(c)
    return PHR


WORDS = None
def word_pairs(rows, ru, n=130):
    """T15: words worth a pair of their own (3 letters or more, the most presses saved first), each with a few second keys that are
    easy to hold together with the first letter's key: the easiest, and the easiest that is a letter of the word."""
    global WORDS
    if WORDS is None:
        c = collections.Counter(__import__('re').findall(r"(?<=[ \n])[a-z][a-z']{2,13}(?= )", d.RAW)); WORDS = [w for w, _ in sorted(c.items(), key=lambda t: -t[1] * (len(t[0]) - 1))[:n]]
    I = d.keyinfo(rows); o = []
    def hard(a, b):
        A, B = I[a], I[b]
        if A['f'] == B['f']: return 99
        s = (A['f'] <= 4) == (B['f'] <= 4); r = abs(A['r'] - B['r']); m = lambda f: min(f, 9 - f)
        if s and (r == 2 or (m(A['f']) < 2 and m(B['f']) < 2)): return 50
        return (0 if s else 1.2) + (.8 * r if s else 0) + .6 * abs(B['r'] - 1) + .4 * (m(B['f']) == 0)
    for w in WORDS:
        a = w[0]
        if a not in I: continue
        ks = sorted((b for b in I if b in d.LETTERS and b != a and not d.wpair_drop(dict(ru, wpair={w: b}))), key=lambda b: hard(a, b)); inw = [b for b in ks if b in w and hard(a, b) < 9]
        o += [('wpair', w, b) for b in dict.fromkeys(inw[:2] + [b for b in ks if hard(a, b) < 9][:3])]
    return o


def phrases(rows, ru, base, t_end, keep=lambda *a: None, limit=230):
    """T12: adds Magic rules that type several letters, a few at a time (each start only once per round). Each must earn PTHR."""
    C_ = [c for c in phrase_list()]; first = True; seen = {}; nw = 0
    while time.time() < t_end:
        busy = {(w[0], b) for w, b in ru['wpair'].items()}
        c = [x for x in word_pairs(rows, ru) if x[1] not in ru['wpair'] and (x[1][0], x[2]) not in busy and valid(ru, x) and seen.get(x, 1) > PTHR * .5][:110]
        c += [x for x in C_ if valid(ru, x) and seen.get(x, 1) > PTHR * .5][:limit - len(c)]
        if not c: break
        sc = screen(rows, [ru] + [d.apply(ru, x) for x in c], t_end)
        if len(sc) < 2: break
        Q = screen.q; g = {x: (v - sc[0] if q >= Q[0] - QTOL else -1) for x, v, q in zip(c, sc[1:], Q[1:])}      # T13: a phrase may not make the typing itself worse: it must fix something, not take over a good roll
        seen.update(g); pick = []; used = set()
        for x in sorted(g, key=lambda x: -g[x]):
            if g[x] < PTHR or len(pick) == 8: break
            u_ = {x[1], x[1][0] + x[2]} if x[0] == 'wpair' else {x[-2]}
            if u_ & used: continue      # one start with this last letter (or word, or pair) at a time: they change each other's worth
            used |= u_; pick.append(x)
        if not pick: break
        u = ru; opt = []
        for i, x in enumerate(pick):
            u = d.apply(u, x)
            if i + 1 in (1, 2, 4, 8) or i + 1 == len(pick): opt.append((i + 1, u))
        full = d.eval_many([(rows, 0, u) for _, u in opt], tag='ph'); q0 = d.LASTQ; b0 = d.eval_many([(rows, 0, ru)], tag='pi') and d.LASTQ[0]; full = [f if q >= b0 - QTOL * o[0] else -1e9 for f, q, o in zip(full, q0, opt)]; s, (k, u) = max(zip(full, opt), key=lambda t: t[0])
        if s - base < PTHR * .5:
            for x in pick[:1]: seen[x] = 0
            if len(pick) == 1: break
            continue
        ru = u; base = s; keep(rows, ru, base)
    return ru, base


def rots(I, KS, ru, n1=170):
    """T12: three keys changing places after one letter (letters only). Offered where that should beat what is there now."""
    BI = d.BI; L = [k for k in KS if k in d.LETTERS]; o = []; now = {}
    for (a,), c in d.cycles(ru['adapt'], 1): now.setdefault(a, []).append(c)
    for a in L + [' ']:
        F = {k: BI[a + k] for k in L}; A = I.get(a)
        def cost(k):
            K = I[k]; c = .8 * abs(K['r'] - 1) * (1.4 if K['r'] == 2 and K['f'] not in (0, 9) else 1) + (.5 if K['f'] in (0, 9) else 0)
            if not A or (A['f'] <= 4) != (K['f'] <= 4): return c
            if A['f'] == K['f']: return c + d.wsfb(a, k, I)[0] * (2.2 if A['alt'] or K['alt'] else 6)
            st = max((max(abs(A['x'] - K['x']) - .25, 0) / abs(A['f'] - K['f'])) ** 2 - 1, 0); return c + (2.2 if abs(A['r'] - K['r']) == 2 else .5 if A['r'] != K['r'] else 0) + 1.5 * min(st, 2)
        Q = {k: cost(k) for k in L if k != a}; g = lambda c: sum(F.get(t, 0) * (Q[t] - Q[c[(i + 1) % len(c)]]) for i, t in enumerate(c)) if all(t in Q for t in c) else 0
        top = sorted(Q, key=lambda k: -F[k] * (Q[k] + .1))[:9]; low = sorted(Q, key=lambda k: Q[k] * 1e4 + F[k])[:14]; U = list(dict.fromkeys(top + low))
        for i, p in enumerate(U):
            for q in U:
                for r in U[i + 1:]:
                    if len({p, q, r}) < 3 or q in U[:i]: continue
                    c = (p, q, r); w = g(c) - sum(max(g(x), 0) for x in now.get(a, ()) if set(x) & set(c))
                    if w > 0: o.append((w, ('rot', a, *c)))
    o.sort(key=lambda t: -t[0]); m = collections.Counter(); R = []
    for _, c in o:
        m[c[1]] += 1
        if m[c[1]] <= 14: R.append(c)
    return R[:n1]


def spaced(I, KS, n1=130, n2=60):
    """T10: rules at the start of a word. After Space, Magic types a letter, or two keys trade letters; and two-key Magic
    rules with a Space in them (Space + first letter, or last letter + Space)."""
    BI = d.BI; T = d.tri_all(); F = {q: BI[' ' + q] for q in KS}; low = set(d.LOWDBL)
    cost = lambda q: abs(I[q]['r'] - 1) * (1.4 if I[q]['r'] == 2 and I[q]['f'] not in (0, 9) else 1) + (.5 if I[q]['f'] in (0, 9) else 0) + (.4 if I[q]['r'] == 1 and abs(I[q]['x']) < 1 else 0)
    c = [('magic', ' ', q) for q in sorted(KS, key=lambda q: -F[q])[:24]]
    p = sorted(((abs((F[a] - F[b]) * (cost(a) - cost(b))), ('adapt', ' ', a, b)) for i, a in enumerate(KS) for b in KS[i + 1:] if (F[a] - F[b]) * (cost(a) - cost(b)) > 0), reverse=True)
    c += [x for _, x in p[:n1]]
    m = sorted(((n * (cost(g[2]) + .3), ('magic2', *g)) for g, n in T.items() if g[2] in I and g[1] != g[2] and ((g[0] == ' ' and g[1] in low and g[1] in I) or (g[1] == ' ' and g[0] in I))), reverse=True)
    return c + [x for _, x in m[:n2]]


def has(ru, c):
    k = c[0]
    return (k in ('magic', 'cswap', 'wpair') and ru[k].get(c[1]) == c[2]) or (k == 'mswap' and list(ru[k].get(c[1], ())) == list(c[2:])) or (k == 'magic2' and ru[k].get(c[1:3]) == c[3]) or \
        (k == 'rot' and all(ru['adapt'].get((c[1], t)) == c[2 + (i + 1) % 3] for i, t in enumerate(c[2:]))) or (k == 'adapt' and ru[k].get(c[1:3]) == c[3] and ru[k].get((c[1], c[3])) == c[2]) or (k == 'adapt2' and ru[k].get(c[1:4]) == c[4])


def valid(ru, c):
    if c[0] not in KINDS or has(ru, c): return False
    if c[0] == 'cswap' and set(c[1:]) & (set(ru['cswap']) | set(ru['cswap'].values())): return False
    u = d.apply(ru, c)
    return d.within_budget(u) and (c[0] != 'wpair' or u['wpair'].get(c[1]) == c[2])


def grow(rows, ru, base, gains, t_end, keep, maxsteps=90, short=56):
    """Add the best rule while it earns its keep. gains: what each candidate gained when last tried; only the most
    promising are tried again at every step (a rule rarely becomes better because another was added)."""
    for _ in range(maxsteps):
        if time.time() > t_end: break
        cand = [c for c in sorted(gains, key=lambda c: -gains[c]) if gains[c] > .02 and valid(ru, c)][:short]
        if not cand: break
        sc = screen(rows, [ru] + [d.apply(ru, c) for c in cand])
        if len(sc) < len(cand) + 1: break
        for c, s, q in zip(cand, sc[1:], screen.q[1:]): gains[c] = s - sc[0] if q >= screen.q[0] - QTOL or not long_(ru, c) else -1
        top = sorted(cand, key=lambda c: -gains[c])[:5]
        full = d.eval_many([(rows, 0, d.apply(ru, c)) for c in top], tag='gf')
        s, c = max(zip(full, top), key=lambda t: t[0])
        if s - base < (PTHR if long_(ru, c) else THR):
            for q in top: gains[q] = 0
            if max((gains[q] for q in cand), default=0) < THR: break
            continue
        ru = d.apply(ru, c); base = s; keep(rows, ru, base)
    return ru, base


def gate(rows, ru, base):
    """T13: takes out the phrases that take over typing that was fine without them (the typing itself, saved presses not
    counted, is better without the phrase), the worst first."""
    changed = False
    while True:
        R = [(k, q) for k, q in d._removals(ru) if long_(ru, k)]
        if not R: break
        screen(rows, [ru] + [q for _, q in R]); Q = screen.q
        worse = sorted((k for k in range(len(R)) if Q[k + 1] > Q[0] + 2 * QTOL), key=lambda k: -Q[k + 1])[:3]
        if not worse: break
        changed = True
        for k in worse:
            q = [x for n_, x in d._removals(ru) if n_ == R[k][0]]
            if q: ru = q[0]
    return ru, (ev(rows, ru) if changed else base)


def prune(rows, ru, base, t_end):
    """Drop the rules that no longer earn THR, the least useful first."""
    while time.time() < t_end:
        R = d._removals(ru)
        if not R: break
        fam = collections.Counter(frozenset((k[1], v)) for k, v in ru['adapt'].items())      # (each swap is stored both ways)
        thr = [PTHR if long_(ru, q) else FTHR if q[0] == 'adapt' and fam[frozenset(q[2:4])] >= 6 else THR for q, _ in R]      # T11: a swap used after 3 or more letters is one thing to learn
        sc = screen(rows, [ru] + [q for _, q in R]); Q = screen.q
        if any(long_(ru, R[k][0]) and Q[k + 1] > Q[0] + 2 * QTOL for k in range(len(R))): ru, base = gate(rows, ru, base); continue
        i = sorted(range(len(R)), key=lambda k: -sc[k + 1] - thr[k])[:4]
        if sc[0] - sc[i[0] + 1] > 2 * thr[i[0]] + .1: break
        bad = [k for k in sorted(range(len(R)), key=lambda k: -sc[k + 1] - thr[k]) if sc[0] - sc[k + 1] < .4 * thr[k]][:12]
        if len(bad) > 2:      # T12: with many rules, the clearly useless ones go together
            u = ru
            for k in bad:
                q = [x for n_, x in d._removals(u) if n_ == R[k][0]]
                if q: u = q[0]
            f = d.eval_many([(rows, 0, u)], tag='pg')[0]
            if base - f < sum(thr[k] for k in bad) * .7: ru = u; base = f; continue
        full = d.eval_many([(rows, 0, R[k][1]) for k in i], tag='pf'); _, s, k = max((f + thr[k], f, k) for f, k in zip(full, i))
        if base - s >= thr[k]: break
        ru = R[k][1]; base = s
    return ru, base


def families(rows, ru, base, t_end):
    """T11: the same swap after several letters, added in one go (O and A after S, G, C and J). Tried one by one, such rules
    each gain too little to be kept. The letters it hurts after are left out; the rest must earn FTHR each, .1 together."""
    I = d.keyinfo(rows); BI = d.BI; N = d.N; KS = [q for q in I if q in d.RULECH and q != ' ']; inner = (rows[1].split()[5], rows[1].split()[6])
    cost = lambda q: .9 * abs(I[q]['r'] - 1) * (1.4 if I[q]['r'] == 2 and I[q]['f'] not in (0, 9) else 1) + (.5 if I[q]['f'] in (0, 9) else 0) + (.6 if q in inner else 0)
    low = [a for a in KS + [' '] if a == ' ' or a in d.LETTERS]; F = []; Q = {q: cost(q) for q in KS}
    used = {(k[0], q) for k, v in ru['adapt'].items() for q in (k[1], v)} | set(ru['magic'].items())
    for i, p in enumerate(KS):
        for q in KS[i + 1:]:
            tr = []
            for a in low:
                if a in (p, q) or (a, p) in used or (a, q) in used or (a in I and I[a]['f'] in (I[p]['f'], I[q]['f'])): continue
                g = (BI[a + p] - BI[a + q]) * (Q[p] - Q[q]) / N * 100
                if g > .004: tr.append((g, a))
            if len(tr) > 1: F.append((sum(g for g, _ in tr), p, q, [a for _, a in sorted(tr, reverse=True)]))
    F = sorted(F, reverse=True)[:110]
    def add(p, q, tr):
        u = ru
        for a in tr: u = d.apply(u, ('adapt', a, p, q))
        return u
    while F and time.time() < t_end:
        us = [add(*f[1:]) for f in F]; ok = [i for i, x in enumerate(us) if d.within_budget(x)]
        sc = screen(rows, [ru] + [us[i] for i in ok], t_end)
        if len(sc) < 2: break
        g = {i: v - sc[0] for i, v in zip(ok, sc[1:])}; o = sorted(g, key=lambda i: -g[i]); _, p, q, tr = F[o[0]]
        s2 = screen(rows, [add(p, q, x) for x in [tr] + [[a for a in tr if a != b] for b in tr]]); good = [a for a, v in zip(tr, s2[1:]) if s2[0] - v > .01] or tr
        s, tr = max(zip(d.eval_many([(rows, 0, add(p, q, x)) for x in (tr, good)], tag='ff'), (tr, good)))
        if s - base < max(.1, FTHR * len(tr)): break
        ru = add(p, q, tr); base = s; F = [F[j] for j in o[1:45] if g[j] > .03]
    return ru, base


def mirrors(rows, ru, base):
    """T11: a letter may also sit on a thumb's spare key, on the other hand from its finger key. Tries every letter on each
    thumb, none, and both habits (own: the thumb copy only when it saves a same-finger pair or skip; opp: the hand that did
    not press last). Each copy must earn MTHR. Sets d.T3; returns the score."""
    if d.T3.get('x') or MIRROR == 'none': return base
    on = [t for r in rows for t in r.split() if len(t) == 1 and t in d.LETTERS]; worth = lambda s, t: s - MTHR * sum(map(bool, d.mirrored(t)))
    for _ in range(4):
        cur = d.T3; m = d.mirrored(cur); opts = []
        for side in (0, 1):
            for a in [''] + on + (['@'] if side else []):      # T15: or a second Magic key on the Space thumb
                for mode in (('own', 'opp') if MIRROR == 'around' else ('own',)):
                    q = list(m); q[side] = a; t = dict(cur, m=q, mode=mode if any(q) else 'opp')
                    if t != cur and t not in opts and d.chiral_ok(rows, t): opts.append(t)
        sc = []; T = [cur] + opts
        for i in range(0, len(T), 24): sc += d.eval_many([(rows, 0, ru)] * len(T[i:i + 24]), tag='mq', screen=True, t3s=T[i:i + 24])
        top = sorted(range(1, len(T)), key=lambda k: -worth(sc[k], T[k]))[:4]
        full = d.eval_many([(rows, 0, ru)] * len(top), tag='mf', t3s=[T[k] for k in top]); v, s, k = max((worth(f, T[k]), f, k) for f, k in zip(full, top))
        if v <= worth(base, cur) + 1e-6: break
        d.T3 = T[k]; geo.set_board18('flat', HALF, HALF); base = s
    return base


def complete_with(rows, ru, t3):
    old = d.T3; d.T3 = t3
    try: return d.complete(rows, ru)
    finally: d.T3 = old


def fit(rows, ru, t3):
    """T24: the rows and Shift symbols that go with a thumb setup: what the thumb has leaves the fingers, and the key it frees takes the most common symbol that had none."""
    old = d.T3; d.T3 = t3
    try: r = geo.apply_dead(rows); return r, dict(ru, shiftp=d.stack_for(r, ru.get('shiftp') or {}))
    finally: d.T3 = old


def no_shift_letter(mir):
    """T25: a thumb setup from an earlier version, without what sat beside Space (every word starts and ends there)."""
    return dict(mir, x=None, xa=True, xb=False, xf=False) if mir.get('x') and not mir.get('xa', True) else mir


def thumb_letter(rows, ru, base):
    """The spare key beside Shift may hold something that then leaves the finger keys: a symbol, or a letter whose capital is on Shift + a symbol's finger key (T25), so that
    the thumb never has to do both. Tries each, and none; the best few are judged after the other keys settle. Sets d.T3; returns (rows, rules, score)."""
    if MIRROR != 'none': return rows, ru, base
    for _ in range(3):
        cur = d.T3; x = cur.get('x'); O = [(rows, ru, cur)]; put = lambda a, b: [' '.join(b if u == a else u for u in q.split()) for q in rows]
        T = [(rows, dict(cur, x=None, xa=True, xb=False, xf=False))] if x else []
        for t in [t for q in rows for t in q.split() if t in d.LETTERS or t in ".,'-?:!" or t == '"']: T.append((put(t, x or '~'), dict(cur, x=t, xa=True, xb=False, xf=False)))
        for r, t in T:
            r2, u2 = fit(r, ru, t)
            if complete_with(r2, u2, t): O.append((r2, u2, t))
        sc = []
        for i in range(0, len(O), 24): sc += d.eval_many([(q, 0, u) for q, u, _ in O[i:i + 24]], tag='tq', screen=True, t3s=[t for *_, t in O[i:i + 24]])
        top = sorted(range(1, len(O)), key=lambda k: -sc[k])[:5]; best = None
        for k in top:
            r, u, t = O[k]; d.T3 = json.loads(json.dumps(t)); geo.set_board18('flat', HALF, HALF); r = S.improve(r, u, 'ts'); r, u, v = d.best_shiftp(r, u, log=lambda *x: None)
            if d.complete(r, u) and (best is None or v > best[0]): best = (v, r, u, t)
        d.T3 = cur; geo.set_board18('flat', HALF, HALF)
        if not best or best[0] <= base + .05: break
        base, rows, ru, t = best; d.T3 = json.loads(json.dumps(t)); geo.set_board18('flat', HALF, HALF)
    return rows, ru, base


def shake(rows, pins, k):
    g = [r.split() for r in rows]
    cells = [(a, b) for a in range(3) for b in range(12) if g[a][b] not in d.DEAD and g[a][b] not in pins]
    for _ in range(k):
        (a, b), (e, f) = random.sample(cells, 2); g[a][b], g[e][f] = g[e][f], g[a][b]
    return [' '.join(r) for r in g]


def refdef(name):
    base = C.REF[name][0]; return geo.apply_dead(base if len(base[0].split()) == 12 else geo.widen(base))


def tidy(rules, empty):
    """Rules from an earlier run, without any that claim the same key press as another."""
    r = S.unclean(rules); ru = d._copy(empty); ru['shiftp'] = dict(r.get('shiftp') or ru['shiftp']); L = []
    L += [('magic', k, v) for k, v in r['magic'].items()] + [('adapt' if len(c) == 2 else 'rot', *k, *c) for k, c in d.cycles(r['adapt'], 1)] + [('mswap', k, *v) for k, v in r['mswap'].items()]
    L += [('magic2', *k, v) for k, v in r['magic2'].items()] + [('adapt2', *k, v) for k, v in r['adapt2'].items()] + [('cswap', k, v) for k, v in r['cswap'].items()] + [('wpair', k, v) for k, v in r['wpair'].items()]
    for c in L:
        if has(ru, c): continue
        n = nrules(ru); q = d.apply(ru, c)
        if d.within_budget(q) and nrules(q) > n: ru = q
    return ru


def solve(task):
    name, rows, rules, x, t_end, extra, stage = task; pins = ''; cfg = no_shift_letter(TH(x))
    if isinstance(x, dict): x = None
    cp = lambda: json.loads(json.dumps(d.T3))
    d.T3 = json.loads(json.dumps(cfg)); geo.set_board18('flat', HALF, HALF)
    def side(z): d.T3 = dict(d.T3, aside=z); geo.set_board18('flat', HALF, HALF)
    t0 = time.time(); d.EXTRA_PINS = pins; tid = ''.join(c if c.isalnum() else '_' for c in name)
    sp = dict(d.DEFAULT_SHIFTP); empty = S.unclean(dict(E, shiftp=sp)); best = [None]
    def keep(r, u, s, note=''):
        if best[0] is None or s > best[0][0]:
            best[0] = (s, r, u, cp())
            json.dump(dict(g=['flat', list(HALF), list(HALF), json.dumps(d.T3)], share=10.7, name=name, stage=f'{stage} {note}', score=s, rows=r,
                           rules=S.clean(u), pins=pins, x=x, mir={k: d.T3.get(k) for k in ('m', 'mode', 'aside', 'x', 'xa', 'xb', 'xf')}, time=time.strftime('%H:%M:%S')), open(os.path.join(OUT, 'partial', tid + '.json'), 'w'), indent=1)
    if rows is None:      # a free one: random starts, each polished
        c = []
        for _ in range(12):
            y = geo.apply_dead(RAND); y = S.improve(shake(y, '', 40), empty, 'rs'); c.append((ev(y, empty), y))
            if time.time() - t0 > .06 * (t_end - t0): break
        rows = max(c)[1]
    rows = geo.apply_dead(rows); ru = tidy(rules, empty) if rules else empty
    if x: ru = dict(ru, shiftp=d.stack_for(rows, sp))
    rows, ru, _ = d.best_shiftp(rows, ru, log=lambda *x: None)
    assert d.complete(rows, ru), rows
    two = []
    for z in (cfg.get('aside', 0), 1 - cfg.get('aside', 0)):      # T22: the thumbs' hands matter, so both ways round
        side(z); q = S.improve(rows, ru, 'im'); two.append((ev(q, ru), q, z))
    s, rows, z = max(two, key=lambda t: t[0]); side(z); ru, s = gate(rows, ru, s); ru, s = prune(rows, ru, s, t0 + .2 * (t_end - t0)); keep(rows, ru, s, 'polished')
    span = t_end - t0; gains = {}; first = True; n = 0
    ru, s = phrases(rows, ru, s, t0 + .3 * span, keep)
    def rescan(limit):
        c = wide(rows, ru, extra)
        if os.environ.get('T9_MAXC'): c = random.sample(c, min(len(c), int(os.environ['T9_MAXC'])))      # (short tests)
        if gains: c = sorted(c, key=lambda k: -gains.get(k, .05))[:limit]
        sc = screen(rows, [ru] + [d.apply(ru, k) for k in c], t_end - .1 * span)
        for k, v in zip(c, sc[1:]): gains[k] = v - sc[0]
    rescan(9999); print(f'  {time.strftime("%H:%M")}  {name}: {len(gains)} rules tried, start {s:.2f}', flush=True)
    while time.time() < t_end - .06 * span:
        n += 1; r1, u1, s1 = rows, ru, s; z0 = d.T3.get('aside', 0)
        if not first and n % 5 == 3 and d.T3.get('aside') is not None and d.chiral_ok(rows, dict(d.T3, aside=1 - z0)): side(1 - z0)      # T22: Space and Magic trade hands
        if not first:     # shake: a few keys trade places, and every other time some rules go too
            q = [k for k in range(3)]
            if n % 2 == 0:
                rem = d._removals(u1)
                for _ in range(min(3, len(rem))):
                    rem = d._removals(u1)
                    if rem: u1 = random.choice(rem)[1]
            r1 = S.improve(shake(rows, pins + '@#', (random.choice(q) + 1) if n % 5 else random.randint(4, 7)), u1, 'sh'); s1 = ev(r1, u1)
            if not d.complete(r1, u1):
                if d.T3.get('aside') != z0: side(z0)
                continue      # a mirrored letter came to its copy's hand
            if s1 < s - 1 and n % 2:
                if d.T3.get('aside') != z0: side(z0)
                continue      # letters only: too far behind to be worth new rules
        u1, s1 = grow(r1, u1, s1, gains, t_end - .05 * span, keep if first else (lambda *a: None))
        r2 = S.improve(r1, u1, 'ir'); s2 = ev(r2, u1)
        if s2 > s1: r1, s1 = r2, s2
        u1, s1 = prune(r1, u1, ev(r1, u1), t_end - .02 * span)
        if s1 > s + 1e-6 or first:
            rows, ru, s = d.best_shiftp(r1, u1, log=lambda *x: None); keep(rows, ru, s, f'round {n}')
            s = mirrors(rows, ru, s); rows, ru, s = thumb_letter(rows, ru, s); keep(rows, ru, s, f'round {n}')
            if first or n % 3 == 0: ru, s = families(rows, ru, s, t_end - .04 * span); keep(rows, ru, s, f'round {n}')
            if n % 2 == 0: ru, s = phrases(rows, ru, s, t_end - .04 * span); keep(rows, ru, s, f'round {n}')
            if time.time() < t_end - .25 * span: rescan(420)
        elif d.T3.get('aside') != z0: side(z0)
        first = False
    s, rows, ru, t3 = best[0]; d.T3 = t3; cfg = cp(); geo.set_board18('flat', HALF, HALF); ru, s = gate(rows, ru, s)
    # the thumb key orders, both ways round
    import itertools
    orders = [dict(cfg, A=list(a), B=list(b), aside=z) for z in (0, 1) for a in itertools.permutations(['shift', 'magic', 'x']) for b in itertools.permutations(['enter', 'space', 'x'])]
    orders = [o for o in orders if d.chiral_ok(rows, o)]
    if x: orders = [o for o in orders if o['B'][2] == 'x' or o['B'][0] == 'x']
    sc = d.eval_many([(rows, 0, ru)] * len(orders), tag='to', t3s=orders); i = max(range(len(orders)), key=lambda k: sc[k])
    if sc[i] > s + 1e-6: d.T3 = orders[i]; geo.set_board18('flat', HALF, HALF); s = sc[i]
    import verify
    bad, total, used, ex = verify.check(rows, ru)
    st = C.stats(rows, ru, 'fs'); keys = ('whole', 'checked', 'twoways', 'rawsfb', 'skb', 'usfb', 'asfb', 'ksfb', 'usfs', 'asfs', 'ksfs', 'sks', 'tsfb', 'lsb', 'vsb', 'fullscissor', 'reach', 'offpinky', 'redirectnothumbs', 'rollnothumbs', 'lefthand', 'righthand', 'afu-LP', 'afu-RP', 'perpress', 'saved', 'thumbA', 'thumbB', 'far2', 'run4', 'run5', 'rollsf', 'shpair', 'skb', 'redirectweak', 'ruleprice')
    # is it still good if covering a key costs less or more than assumed?
    cover = {}
    for b in ('0.5', '1.5'):
        d.COVER = float(b); cover[b] = round(ev(rows, ru, 'cv'), 2)
    d.COVER = 1.0
    lay, th = d.on_board(rows, ru); wh = d.engine().whole(lay, rows, ru, th, d.T3); st['whole'] = wh; st['checked'] = st['score'] + next(l['points'] for l in d.engine().p.lines if l['id'] == 'usfbw') * max(0, wh - st['usfb'])      # T29
    r = dict(checked=st['checked'], g=['flat', list(HALF), list(HALF), json.dumps(d.T3)], share=10.7, name=name, stage=stage, score=st['score'], rows=rows, rules=S.clean(ru), pins=pins, x=x, mir={k: d.T3.get(k) for k in ('m', 'mode', 'aside', 'x', 'xa', 'xb', 'xf')}, n=nrules(ru),
             stats={k: round(st[k], 3) for k in keys if k in st}, wrong=bad, chars=total, used=used, examples=ex, cover=cover, rounds=n, minutes=round((time.time() - t0) / 60))
    d.T3 = json.loads(json.dumps(CFG)); geo.set_board18('flat', HALF, HALF)
    return r


def cyc(m):
    import driver
    return driver.cycles(m, 1)


def nrules(r):
    return len(r['magic']) + len(r['magic2']) + len(r['mswap']) + len(r['cswap']) + sum(k.isupper() for k in r.get('shiftp') or {}) + d.adapt_rule_count(r['adapt']) + d.adapt2_rule_count(r['adapt2']) + len(r.get('wpair') or {})


def trim(task):
    """The layout with fewer and fewer rules: the least useful one goes each time."""
    r, t_end = task; d.T3 = json.loads(r['g'][3]); geo.set_board18('flat', HALF, HALF); rows = r['rows']; ru = S.unclean(r['rules']); out = []; rem = None
    while True:
        n = nrules(ru)
        if n in (80, 60, 40, 30, 20, 10) or not out: out.append(dict(n=n, score=round(ev(rows, ru, 'tr'), 3), rules=S.clean(ru)))
        if n <= 10 or time.time() > t_end: break
        R = d._removals(ru); sc = screen(rows, [q for _, q in R]); o = sorted(range(len(R)), key=lambda k: -sc[k])
        stop = max(q for q in (80, 60, 40, 30, 20, 10, 0) if q < n); m = min(n - stop, 5 if n > 65 else 2 if n > 42 else 1)
        for i in o[:m]:
            q = [x for n_, x in d._removals(ru) if n_ == R[i][0]]
            if q: ru = q[0]
    # what each rule is worth on its own, in the full set
    ru = S.unclean(r['rules']); R = d._removals(ru); sc = screen(rows, [ru] + [q for _, q in R])
    return dict(name=r['name'], trims=out, worth=sorted([(round(sc[0] - s, 3), ' '.join('Space' if q == ' ' else str(q).replace(' ', 'Space+') for q in k)) for (k, _), s in zip(R, sc[1:])], reverse=True))


def draw(rows):
    g = [r.split() for r in rows]; row = lambda t: ' '.join('·' if u == '~' else u for u in t)
    return [f"       {row(g[0][1:6])}      {row(g[0][6:11])}", f"     {row(g[1][:6])}      {row(g[1][6:])}", f"       {row(g[2][1:6])}      {row(g[2][6:11])}"]


def rtext(r):
    o = []
    j = lambda x: x.replace(' ', 'Space ').strip() if ' ' in x else x
    L = [(a, b) for k in ('magic', 'magic2') for a, b in r[k].items() if len(b) > 1]
    if L: o.append(f'Magic types several letters ({len(L)}; _ is Space): ' + ', '.join(f"{a}+{b}".replace(' ', '_') for a, b in L))
    m1 = {a: b for a, b in r['magic'].items() if len(b) == 1}; m2 = {a: b for a, b in r['magic2'].items() if len(b) == 1}
    if m1: o.append('Magic after a letter: ' + ', '.join(f'{j(a)}>{b}' for a, b in m1.items()))
    if m2: o.append('two-key Magic: ' + ', '.join(f'{j(a)}>{b}' for a, b in m2.items()))
    for k, t in (('adapt', 'adaptive swaps'), ('adapt2', 'two-key swaps')):
        seen = []; done = set()
        for cx, c in cyc({(a[:-1], a[-1]): b for a, b in r[k].items()}): seen.append(f'after {j(cx[0])}: ' + ('<>'.join(c) if len(c) == 2 else ' on '.join(c + c[:1])))
        if seen: o.append(f'{t}: ' + ', '.join(seen))
    if r['mswap']: o.append('Magic swaps: ' + ', '.join(f'after {a}: Magic={b[0]}, {b[1]}=repeat' for a, b in r['mswap'].items()))
    if r.get('wpair'): o.append(f"word pairs ({len(r['wpair'])}; held together at the start of a word, they type it and its Space): " + ', '.join(f'{w[0]}+{b}={w}' for w, b in r['wpair'].items()))
    if r['cswap']: o.append('chiral: ' + ', '.join(f'{a}<>{b}' for a, b in r['cswap'].items()))
    if r.get('shiftp'): o.append('Shift: ' + ', '.join(f'{s} on {b}' for s, b in r['shiftp'].items()))
    return o


TRIMS = []


def summary(out, res, status):
    live = []
    if status != 'finished':
        for f in os.listdir(os.path.join(out, 'partial')):
            try: live.append(json.load(open(os.path.join(out, 'partial', f))))
            except Exception: pass
    with open(os.path.join(out, 'summary.txt'), 'w') as f:
        f.write(f'Tetra T33 (rules priced by how hard they are), price list {os.environ.get("T30_PRICES") or "prices.toml"}: {os.environ.get("T30_WHAT") or "as T29"}. A letter beside Shift only with its capital on a finger key, nothing beside Space, thumbs priced with the fingers, mirrored letters: {MIRROR}, 1/2 top and 1/2 bottom on both hands, nothing held in place. STATUS: {status}\nHigher is better (above 0 is fine: saved key presses count). Every rule costs 1.2 points, the same swap after another letter 0.45; 1% of words typed in two ways costs 1. In brackets: checked on whole text.\n')
        if live:
            f.write('\nRUNNING NOW\n')
            for r in sorted(live, key=lambda r: -r['score']): f.write(f"  {r['score']:8.2f}  {r['name']:30s} {r['stage']} at {r['time']}\n")
        b = {}
        for r in res:
            if r['name'] not in b or r.get('checked', r['score']) > b[r['name']].get('checked', b[r['name']]['score']): b[r['name']] = r
        if b: f.write('\nBEST OF EACH VERSION\n')
        for r in sorted(b.values(), key=lambda r: -r.get('checked', r['score'])):
            T = json.loads(r['g'][3]); nm = {'shift': 'Shift', 'magic': 'Magic', 'enter': 'Enter', 'space': 'Space', 'x': '-'}; mA, mB = [{'@': 'Magic2'}.get(q, (q or '-').upper()) for q in (T.get('m') or ('', ''))]; nA = dict(nm, x=T['x'].upper() if T.get('x') and T.get('xa') else mA); nB = dict(nm, x=T['x'].upper() if T.get('x') and T.get('xb') else mB)
            if nB['x'] == '-': nB['x'] = 'Backspace'      # T29: the free key beside Space; not in the score
            A = ' '.join(nA[k] for k in T['A']); B = ' '.join(nB[k] for k in T['B']); L, R = (A, B) if T['aside'] == 0 else (B, A)
            f.write(f"\n{r['score']:8.2f}  [{r.get('checked', r['score']):.2f}]  {r['name']}  (stage {r['stage']}, {r['n']} rules)\n" + '\n'.join(draw(r['rows'])) + f"\n     thumbs: left (outer to inner) {L} | right (inner to outer) {R}\n")
            if (mA, mB) != ('-', '-'): f.write('     mirrored: ' + ', '.join(q for q in (mA, mB) if q != '-') + ({'last': ' (thumb copy when the key just before was on that finger)', 'last two': ' (thumb copy when one of the two keys before was on that finger)'}.get(T.get('look'), ' (thumb copy only when it saves a same-finger pair or skip)') if T.get('mode') == 'own' else ' (whichever hand did not press last)') + '\n')
            q = r['stats']; f.write(f"     presses saved {q.get('saved', 0):.1f}% | score per key press, as in T11: {q.get('perpress', 0):.2f} | presses per 100 characters: Magic thumb {q.get('thumbA', 0):.1f}, Space thumb {q.get('thumbB', 0):.1f}\n")
            f.write(''.join(f'     {t}\n' for t in rtext(r['rules'])))
            f.write(f"     cheaper covers {r['cover']['0.5']}, dearer covers {r['cover']['1.5']} | typing check: {r['wrong']} wrong of {r['chars']}\n     {r['stats']}\n")
        for t in TRIMS:
            f.write(f"\nFEWER RULES: {t['name']}\n" + ''.join(f"     {q['n']:3d} rules  {q['score']:.2f}\n" for q in t['trims']))
            f.write('     what each rule is worth: ' + ', '.join(f'{k} {v:.2f}' for v, k in t['worth']) + '\n')
    json.dump(sorted(res, key=lambda r: -r.get('checked', r['score'])), open(os.path.join(out, 'phase2.json'), 'w'), indent=1)


def stage(pool, tasks, out, res, label, t_end):
    it = pool.imap_unordered(solve, tasks); done = 0; t0 = time.time(); last = 0
    while done < len(tasks):
        try: r = it.next(timeout=5)
        except mp.TimeoutError:
            if time.time() - last > 30:
                last = time.time(); summary(out, res, f'{label}, {done}/{len(tasks)} finished')
                p = min(1, (time.time() - t0) / (t_end - t0)); k = int(30 * p)
                b = [json.load(open(os.path.join(out, 'partial', f)))['score'] for f in os.listdir(os.path.join(out, 'partial')) if f.endswith('.json')] if os.listdir(os.path.join(out, 'partial')) else []
                print(f"  {time.strftime('%H:%M')} {label} [{'#' * k}{'-' * (30 - k)}] {100 * p:3.0f}%  best so far {max(b) if b else float('nan'):.2f}", flush=True)
            continue
        except json.JSONDecodeError: continue
        except Exception as e:
            done += 1; print('  a search failed:', type(e).__name__, e, flush=True); continue
        done += 1; res.append(r); print(f"  done  {r['score']:.2f}  {r['name']}  (typing check {r['wrong']} wrong, {r['rounds']} rounds)", flush=True); summary(out, res, f'{label}, {done}/{len(tasks)} finished')


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--minutes', type=float, default=60); ap.add_argument('--workers', type=int, default=14)
    ap.add_argument('--out', required=True); ap.add_argument('--only', type=int, default=0)
    a = ap.parse_args(); out = os.path.join(HERE, 'results', a.out); os.makedirs(os.path.join(out, 'partial'), exist_ok=True)
    q = mp.Queue()
    for i in range(a.workers): q.put(i)
    start = time.time(); end = start + 60 * a.minutes; tot = end - start; res = []; V = versions()
    names = list(V)[:a.only] if a.only else list(V); W = a.workers
    if os.environ.get('T9_PICK'): names = [n for n in V if any(p in n for p in os.environ['T9_PICK'].split(','))]
    print(f"{len(names)} starts, {W} at a time; ends about {time.strftime('%H:%M', time.localtime(end))}", flush=True)
    def shared():
        found = set()
        for r in res:
            u = r['rules']
            found |= {('magic', k, v) for k, v in u['magic'].items()} | {('magic2', k[0], k[1], v) for k, v in u['magic2'].items()} | {('adapt' if len(c) == 2 else 'rot', k[0], *c) for k, c in cyc({(k[0], k[1]): v for k, v in u['adapt'].items()})}
            found |= {('adapt2', k[0], k[1], k[2], v) for k, v in u['adapt2'].items()} | {('mswap', k, *v) for k, v in u['mswap'].items()} | {('cswap', k, v) for k, v in u['cswap'].items()} | {('wpair', k, v) for k, v in (u.get('wpair') or {}).items()}
        return tuple(sorted(found))
    def bests():
        b = {}
        for r in sorted(res, key=lambda r: -r.get('checked', r['score'])): b.setdefault(' '.join(r['rows']), r)
        return list(b.values())
    def different(far):
        """The best layouts, no more than two of a kind (24 or more keys in the same place), none more than `far` points behind."""
        L = []; B = bests(); keys = lambda r: ' '.join(r['rows']).split(); n = collections.Counter()
        for r in B:
            if len(L) >= W or r.get('checked', r['score']) < B[0].get('checked', B[0]['score']) - far: break
            if sum(sum(x == y for x, y in zip(keys(r), keys(q))) >= 24 for _, q in L) < 2: nm = r['name'].replace(' again', ''); n[nm] += 1; L.append((nm if n[nm] == 1 else f'{nm} ({n[nm]})', r))
        return L
    def clear():
        for f in os.listdir(os.path.join(out, 'partial')): os.remove(os.path.join(out, 'partial', f))
    # T29: in T26 to T28, 9 rounds of an hour: the first sharing round helped 38 of 88 families, the second 10 of 79, the third 2, the fourth 1, the later ones and the finals none.
    # The best layouts of T26 and T27 both began from a random start. So a round is short (stage 1, two sharing rounds) and most of its places are new random starts; only the last round has finals and the rules' worth.
    LAST = bool(os.environ.get('T29_LAST')); S1 = .4 if LAST else .55
    try:
        with mp.Pool(W, initializer=winit, initargs=(q, out), maxtasksperchild=None) as pool:
            stage(pool, [(n, V[n][0], V[n][1], V[n][2], start + S1 * tot, (), '1') for n in names[:W]], out, res, 'stage 1', start + S1 * tot)
            K = 2
            for i in range(K):
                clear(); fd = shared(); now = time.time(); te = now + (start + (.82 if LAST else .98) * tot - now) / (K - i); top = different(6 if LAST or i else 999)
                print(f'Sharing round {i + 1} of {K}: {len(top)} layouts, {len(fd)} rules shared between them', flush=True); top += [(f'{n} again', q) for n, q in top][:max(0, W - len(top))]
                stage(pool, [(n, q['rows'], q['rules'], q['x'] or q['mir'], te, fd, f'share {i + 1}') for n, q in top], out, res, f'sharing {i + 1} of {K}', te)
            if LAST:
                clear(); fd = shared(); te = start + .95 * tot; b = [q for _, q in different(6)][:max(1, W // 2)]
                print(f'Finals: the best {len(b)} again, {len(fd)} rules shared', flush=True)
                stage(pool, [(f"{r['name']} {'ab'[i]}", r['rows'], r['rules'], r['x'] or r['mir'], te, fd, 'final') for i in range(2) for r in b][:W], out, res, 'finals', te)
                clear(); summary(out, res, 'trimming the rules'); print('Trimming the rules of the best layouts', flush=True)
                for t in pool.imap_unordered(trim, [(r, end) for r in bests()[:6]]): TRIMS.append(t); summary(out, res, 'trimming the rules')
        summary(out, res, 'finished'); print(open(os.path.join(out, 'summary.txt')).read()[:6000])
    finally:
        pass


if __name__ == '__main__':
    main()
