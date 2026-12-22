#!/usr/bin/env python3
"""Tetra layout search T11: one board (1/2 top, 1/2 bottom, both hands), nothing held in place.

Starts   the best layouts of the T8 run, new random ones, and three with a letter on the Magic + Shift thumb.
Text     an even mix of web pages, Reddit comments and typing quotes (mix9). Discord and TypeGG are kept out as a test.
Stage 1  every start in its own process: polish, a wide rule search, then rounds of shaking letters and rules.
Stage 2  all of them again, each also offered every rule that any other search found.
Stage 3  the best seven twice more, from there.
Trim     the best layouts with 30, 20 and 10 rules, to show what the rest are worth.
"""
import os, sys, json, time, shutil, collections, random, argparse, multiprocessing as mp
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
CFG = {"A": ["magic", "shift", "x"], "B": ["x", "space", "enter"], "aside": 1, "dup": None, "mode": "opp", "x": None}
HALF = (-2,) * 6
KINDS = ('magic', 'magic2', 'mswap', 'adapt', 'adapt2', 'cswap')
E = {'magic': {}, 'adapt': {}, 'chiral': False, 'thumb': {}, 'mswap': {}, 'magic2': {}, 'adapt2': {}, 'cswap': {}}

RAND = ["< x l d m w f y o u - >", "b n r t s g . h a e i ,", "| q j k c v ' p \" z ? &"]      # (shuffled for the random starts)
THR = float(os.environ.get('T9_THR', '.08'))      # what a rule must earn to be kept
MTHR = float(os.environ.get('T11_MTHR', '.25'))      # what a mirrored key must earn to be kept
FTHR = .03      # what each rule of a swap family must earn (the same swap after 3 or more letters)
TH = lambda x: dict(CFG, **x) if isinstance(x, dict) else dict(CFG, x=x, xa=True, xb=False, xf=False) if x else dict(CFG)      # a letter on the thumb: beside Magic and Shift


def versions():
    """name: (start rows or None, rules, thumb letter)"""
    import glob
    got = []
    for f in sorted(glob.glob(os.path.join(HERE, '..', 'Tetra_T8', 'results', 't8_*', 'phase2.json')), key=os.path.getmtime)[-1:]:
        got = json.load(open(f))
    if len({r['name'] for r in got}) < 8: got += json.load(open(os.path.join(HERE, 'starts.json')))
    now = []      # T9c as far as it got (the same costs as here)
    for f in sorted(glob.glob(os.path.join(HERE, '..', 'Tetra_T9c', 'results', 't9c_*')), key=os.path.getmtime)[-1:] + sorted(glob.glob(os.path.join(HERE, '..', 'Tetra_T10', 'results', 't10_*')), key=os.path.getmtime)[-1:]:
        for q in glob.glob(os.path.join(f, 'partial', '*.json')) + glob.glob(os.path.join(f, 'phase2.json')):
            try: r = json.load(open(q))
            except Exception: continue
            now += r if isinstance(r, list) else [r]
    now = sorted((r for r in now if not r.get('x')), key=lambda r: -r['score'])[:5]
    lead = json.load(open(os.path.join(HERE, 'starts.json')))[0]
    same = [r for r in now if r['rows'] == lead['rows']]
    if same:      # T9c kept improving the leader's rules: take those, plus the Space rules
        ru = json.loads(json.dumps(same[0]['rules'])); L = lead['rules']
        for q in ('magic', 'adapt'): ru.setdefault(q, {}).update({k: v for k, v in L[q].items() if k[0] == ' '})
        lead = dict(lead, rules=ru)
    extra = [r for r in json.load(open(os.path.join(HERE, 'starts.json'))) if r['name'].startswith('found ')]   # letters and rules found with skips and rolls counted double and triple; better on the normal costs too
    got = [lead] + extra + now + sorted(got, key=lambda r: -r['score']); V = {}; seen = set()
    for r in got:
        k = ' '.join(r['rows']) + json.dumps(r['rules'], sort_keys=True)
        if k in seen or len(V) >= 10: continue
        seen.add(k); V[f"start {len(V) + 1} ({r['name']})" if V else 'leader with Space rules'] = (r['rows'], r['rules'], r.get('mir'))
    for i in range(3): V[f'random {i + 1}'] = (None, None, None)
    b = got[1]['rows']
    V['R on the thumb (from T8)'] = (b, None, 'r')
    return V


def winit(q, out):
    wid = q.get(); w = os.path.join(out, 'workers', f'w{wid}')
    os.environ['TETRA_MANA_DIR'] = w
    global d, geo, S, C, OUT
    OUT = out
    import driver as d, geo, search_all as S, compare as C
    S.d = d; S.geo = geo; d.M = w
    geo.STEP = .25; geo.SHARE_MM = 10.7; geo.KEYS16 = True
    d.T3 = json.loads(json.dumps(CFG)); geo.set_board18('flat', HALF, HALF)
    # quick scores use 1 million characters taken evenly from the whole text
    n = len(d.RAW_CASE); k = 40; L = 25000
    d.SCREEN_RAW_CASE = ' '.join(d.RAW_CASE[i * n // k:i * n // k + L] for i in range(k)); d.SCREEN_RAW = d.SCREEN_RAW_CASE.lower()
    random.seed(1000 + wid)


def ev(rows, ru, tag='ev'): return d.eval_rules(rows, 0, ru, tag)


def screen(rows, sets, t_end=None):
    out = []
    for i in range(0, len(sets), 24):
        if t_end and time.time() > t_end: break
        out += d.eval_many([(rows, 0, r) for r in sets[i:i + 24]], tag='sq', screen=True)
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
    c += both(I, KS) + spaced(I, KS)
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
    return (k in ('magic', 'cswap') and ru[k].get(c[1]) == c[2]) or (k == 'mswap' and list(ru[k].get(c[1], ())) == list(c[2:])) or (k == 'magic2' and ru[k].get(c[1:3]) == c[3]) or \
        (k == 'adapt' and ru[k].get(c[1:3]) == c[3]) or (k == 'adapt2' and ru[k].get(c[1:4]) == c[4])


def valid(ru, c):
    if c[0] not in KINDS or has(ru, c): return False
    if c[0] == 'cswap' and set(c[1:]) & (set(ru['cswap']) | set(ru['cswap'].values())): return False
    return d.within_budget(d.apply(ru, c))


def grow(rows, ru, base, gains, t_end, keep, maxsteps=90, short=56):
    """Add the best rule while it earns its keep. gains: what each candidate gained when last tried; only the most
    promising are tried again at every step (a rule rarely becomes better because another was added)."""
    for _ in range(maxsteps):
        if time.time() > t_end: break
        cand = [c for c in sorted(gains, key=lambda c: -gains[c]) if gains[c] > .02 and valid(ru, c)][:short]
        if not cand: break
        sc = screen(rows, [ru] + [d.apply(ru, c) for c in cand])
        if len(sc) < len(cand) + 1: break
        for c, s in zip(cand, sc[1:]): gains[c] = s - sc[0]
        top = sorted(cand, key=lambda c: -gains[c])[:5]
        full = d.eval_many([(rows, 0, d.apply(ru, c)) for c in top], tag='gf')
        s, c = max(zip(full, top), key=lambda t: t[0])
        if s - base < THR:
            for q in top: gains[q] = 0
            if max((gains[q] for q in cand), default=0) < THR: break
            continue
        ru = d.apply(ru, c); base = s; keep(rows, ru, base)
    return ru, base


def prune(rows, ru, base, t_end):
    """Drop the rules that no longer earn THR, the least useful first."""
    while time.time() < t_end:
        R = d._removals(ru)
        if not R: break
        fam = collections.Counter(frozenset((k[1], v)) for k, v in ru['adapt'].items())      # (each swap is stored both ways)
        thr = [FTHR if q[0] == 'adapt' and fam[frozenset(q[2:4])] >= 6 else THR for q, _ in R]      # T11: a swap used after 3 or more letters is one thing to learn
        sc = screen(rows, [ru] + [q for _, q in R]); i = sorted(range(len(R)), key=lambda k: -sc[k + 1] - thr[k])[:4]
        if sc[0] - sc[i[0] + 1] > 2 * thr[i[0]] + .1: break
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
    if d.T3.get('x'): return base
    on = [t for r in rows for t in r.split() if len(t) == 1 and t in d.LETTERS]; worth = lambda s, t: s - MTHR * sum(map(bool, d.mirrored(t)))
    for _ in range(4):
        cur = d.T3; m = d.mirrored(cur); opts = []
        for side in (0, 1):
            for a in [''] + on:
                for mode in ('own', 'opp'):
                    q = list(m); q[side] = a; t = dict(cur, m=q, mode=mode if any(q) else 'opp')
                    if t != cur and t not in opts and d.chiral_ok(rows, t): opts.append(t)
        sc = []; T = [cur] + opts
        for i in range(0, len(T), 24): sc += d.eval_many([(rows, 0, ru)] * len(T[i:i + 24]), tag='mq', screen=True, t3s=T[i:i + 24])
        top = sorted(range(1, len(T)), key=lambda k: -worth(sc[k], T[k]))[:4]
        full = d.eval_many([(rows, 0, ru)] * len(top), tag='mf', t3s=[T[k] for k in top]); v, s, k = max((worth(f, T[k]), f, k) for f, k in zip(full, top))
        if v <= worth(base, cur) + 1e-6: break
        d.T3 = T[k]; geo.set_board18('flat', HALF, HALF); base = s
    return base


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
    L += [('magic', k, v) for k, v in r['magic'].items()] + [('adapt', *k, v) for k, v in r['adapt'].items()] + [('mswap', k, *v) for k, v in r['mswap'].items()]
    L += [('magic2', *k, v) for k, v in r['magic2'].items()] + [('adapt2', *k, v) for k, v in r['adapt2'].items()] + [('cswap', k, v) for k, v in r['cswap'].items()]
    for c in L:
        if has(ru, c): continue
        n = nrules(ru); q = d.apply(ru, c)
        if d.within_budget(q) and nrules(q) > n: ru = q
    return ru


def solve(task):
    name, rows, rules, x, t_end, extra, stage = task; pins = ''; cfg = TH(x)
    if isinstance(x, dict): x = None
    cp = lambda: json.loads(json.dumps(d.T3))
    d.T3 = json.loads(json.dumps(cfg)); geo.set_board18('flat', HALF, HALF)
    t0 = time.time(); d.EXTRA_PINS = pins; tid = ''.join(c if c.isalnum() else '_' for c in name)
    sp = dict(d.DEFAULT_SHIFTP); empty = S.unclean(dict(E, shiftp=sp)); best = [None]
    def keep(r, u, s, note=''):
        if best[0] is None or s > best[0][0]:
            best[0] = (s, r, u, cp())
            json.dump(dict(g=['flat', list(HALF), list(HALF), json.dumps(d.T3)], share=10.7, name=name, stage=f'{stage} {note}', score=s, rows=r,
                           rules=S.clean(u), pins=pins, x=x, mir={k: d.T3.get(k) for k in ('m', 'mode', 'aside')}, time=time.strftime('%H:%M:%S')), open(os.path.join(OUT, 'partial', tid + '.json'), 'w'), indent=1)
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
    rows = S.improve(rows, ru, 'im'); s = ev(rows, ru); keep(rows, ru, s, 'polished')
    span = t_end - t0; gains = {}; first = True; n = 0
    def rescan(limit):
        c = wide(rows, ru, extra)
        if os.environ.get('T9_MAXC'): c = random.sample(c, min(len(c), int(os.environ['T9_MAXC'])))      # (short tests)
        if gains: c = sorted(c, key=lambda k: -gains.get(k, .05))[:limit]
        sc = screen(rows, [ru] + [d.apply(ru, k) for k in c], t_end - .1 * span)
        for k, v in zip(c, sc[1:]): gains[k] = v - sc[0]
    rescan(9999); print(f'  {time.strftime("%H:%M")}  {name}: {len(gains)} rules tried, start {s:.2f}', flush=True)
    while time.time() < t_end - .06 * span:
        n += 1; r1, u1, s1 = rows, ru, s
        if not first:     # shake: a few keys trade places, and every other time some rules go too
            q = [k for k in range(3)]
            if n % 2 == 0:
                rem = d._removals(u1)
                for _ in range(min(3, len(rem))):
                    rem = d._removals(u1)
                    if rem: u1 = random.choice(rem)[1]
            r1 = S.improve(shake(rows, pins + '@#', (random.choice(q) + 1) if n % 5 else random.randint(4, 7)), u1, 'sh'); s1 = ev(r1, u1)
            if not d.complete(r1, u1): continue      # a mirrored letter came to its copy's hand
            if s1 < s - 1 and n % 2: continue      # letters only: too far behind to be worth new rules
        u1, s1 = grow(r1, u1, s1, gains, t_end - .05 * span, keep if first else (lambda *a: None))
        r2 = S.improve(r1, u1, 'ir'); s2 = ev(r2, u1)
        if s2 > s1: r1, s1 = r2, s2
        u1, s1 = prune(r1, u1, ev(r1, u1), t_end - .02 * span)
        if s1 > s + 1e-6 or first:
            rows, ru, s = d.best_shiftp(r1, u1, log=lambda *x: None); keep(rows, ru, s, f'round {n}')
            s = mirrors(rows, ru, s); keep(rows, ru, s, f'round {n}')
            if first or n % 3 == 0: ru, s = families(rows, ru, s, t_end - .04 * span); keep(rows, ru, s, f'round {n}')
            if time.time() < t_end - .25 * span: rescan(420)
        first = False
    s, rows, ru, t3 = best[0]; d.T3 = t3; cfg = cp(); geo.set_board18('flat', HALF, HALF)
    # the thumb key orders, both ways round
    import itertools
    orders = [dict(cfg, A=list(a), B=list(b), aside=z) for z in (0, 1) for a in itertools.permutations(['shift', 'magic', 'x']) for b in itertools.permutations(['enter', 'space', 'x'])]
    orders = [o for o in orders if d.chiral_ok(rows, o)]
    if x: orders = [o for o in orders if o['B'][2] == 'x' or o['B'][0] == 'x']
    sc = d.eval_many([(rows, 0, ru)] * len(orders), tag='to', t3s=orders); i = max(range(len(orders)), key=lambda k: sc[k])
    if sc[i] > s + 1e-6: d.T3 = orders[i]; geo.set_board18('flat', HALF, HALF); s = sc[i]
    import verify
    bad, total, used, ex = verify.check(rows, ru)
    st = C.stats(rows, ru, 'fs'); keys = ('usfb', 'asfb', 'ksfb', 'usfs', 'asfs', 'ksfs', 'sks', 'tsfb', 'lsb', 'vsb', 'fullscissor', 'reach', 'offpinky', 'redirectnothumbs', 'rollnothumbs', 'lefthand', 'righthand', 'afu-LP', 'afu-RP')
    # is it still good if covering a key costs less or more than assumed?
    cover = {}
    for b in ('0.5', '1.5'):
        os.environ['TETRA_COVER_FLOOR'] = b; cover[b] = round(ev(rows, ru, 'cv'), 2)
    os.environ.pop('TETRA_COVER_FLOOR')
    r = dict(g=['flat', list(HALF), list(HALF), json.dumps(d.T3)], share=10.7, name=name, stage=stage, score=st['score'], rows=rows, rules=S.clean(ru), pins=pins, x=x, mir={k: d.T3.get(k) for k in ('m', 'mode', 'aside')}, n=nrules(ru),
             stats={k: round(st[k], 3) for k in keys if k in st}, wrong=bad, chars=total, used=used, examples=ex, cover=cover, rounds=n, minutes=round((time.time() - t0) / 60))
    d.T3 = json.loads(json.dumps(CFG)); geo.set_board18('flat', HALF, HALF)
    return r


def nrules(r):
    return len(r['magic']) + len(r['magic2']) + len(r['mswap']) + len(r['cswap']) + d.adapt_rule_count(r['adapt']) + d.adapt2_rule_count(r['adapt2'])


def trim(task):
    """The layout with fewer and fewer rules: the least useful one goes each time."""
    r, t_end = task; d.T3 = json.loads(r['g'][3]); geo.set_board18('flat', HALF, HALF); rows = r['rows']; ru = S.unclean(r['rules']); out = []; rem = None
    while True:
        n = nrules(ru)
        if n in (40, 30, 20, 10) or not out: out.append(dict(n=n, score=round(ev(rows, ru, 'tr'), 3), rules=S.clean(ru)))
        if n <= 10 or time.time() > t_end: break
        R = d._removals(ru); sc = screen(rows, [q for _, q in R]); i = max(range(len(R)), key=lambda k: sc[k]); ru = R[i][1]
    # what each rule is worth on its own, in the full set
    ru = S.unclean(r['rules']); R = d._removals(ru); sc = screen(rows, [ru] + [q for _, q in R])
    return dict(name=r['name'], trims=out, worth=sorted([(round(sc[0] - s, 3), ' '.join('Space' if q == ' ' else str(q).replace(' ', 'Space+') for q in k)) for (k, _), s in zip(R, sc[1:])], reverse=True))


def draw(rows):
    g = [r.split() for r in rows]; row = lambda t: ' '.join(t)
    return [f"       {row(g[0][1:6])}      {row(g[0][6:11])}", f"     {row(g[1][:6])}      {row(g[1][6:])}", f"       {row(g[2][1:6])}      {row(g[2][6:11])}"]


def rtext(r):
    o = []
    j = lambda x: x.replace(' ', 'Space ').strip() if ' ' in x else x
    if r['magic']: o.append('Magic after a letter: ' + ', '.join(f'{j(a)}>{b}' for a, b in r['magic'].items()))
    if r['magic2']: o.append('two-key Magic: ' + ', '.join(f'{j(a)}>{b}' for a, b in r['magic2'].items()))
    for k, t in (('adapt', 'adaptive swaps'), ('adapt2', 'two-key swaps')):
        seen = []; done = set()
        for a, b in r[k].items():
            key = (a[:-1], frozenset((a[-1], b)))
            if key not in done: done.add(key); seen.append(f'after {j(a[:-1])}: {a[-1]}<>{b}')
        if seen: o.append(f'{t}: ' + ', '.join(seen))
    if r['mswap']: o.append('Magic swaps: ' + ', '.join(f'after {a}: Magic={b[0]}, {b[1]}=repeat' for a, b in r['mswap'].items()))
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
        f.write(f'Tetra T11, 1/2 top and 1/2 bottom on both hands, nothing held in place. STATUS: {status}\nHigher (closer to 0) is better.\n')
        if live:
            f.write('\nRUNNING NOW\n')
            for r in sorted(live, key=lambda r: -r['score']): f.write(f"  {r['score']:8.2f}  {r['name']:30s} {r['stage']} at {r['time']}\n")
        b = {}
        for r in res:
            if r['name'] not in b or r['score'] > b[r['name']]['score']: b[r['name']] = r
        if b: f.write('\nBEST OF EACH VERSION\n')
        for r in sorted(b.values(), key=lambda r: -r['score']):
            T = json.loads(r['g'][3]); nm = {'shift': 'Shift', 'magic': 'Magic', 'enter': 'Enter', 'space': 'Space', 'x': '-'}; mA, mB = [(q or '-').upper() for q in (T.get('m') or ('', ''))]; nA = dict(nm, x=T['x'].upper() if T.get('x') else mA); nB = dict(nm, x=mB)
            A = ' '.join(nA[k] for k in T['A']); B = ' '.join(nB[k] for k in T['B']); L, R = (A, B) if T['aside'] == 0 else (B, A)
            f.write(f"\n{r['score']:8.2f}  {r['name']}  (stage {r['stage']}, {r['n']} rules)\n" + '\n'.join(draw(r['rows'])) + f"\n     thumbs: left (outer to inner) {L} | right (inner to outer) {R}\n")
            if (mA, mB) != ('-', '-'): f.write('     mirrored: ' + ', '.join(q for q in (mA, mB) if q != '-') + (' (thumb copy only when it saves a same-finger pair or skip)' if T.get('mode') == 'own' else ' (whichever hand did not press last)') + '\n')
            f.write(''.join(f'     {t}\n' for t in rtext(r['rules'])))
            f.write(f"     cheaper covers {r['cover']['0.5']}, dearer covers {r['cover']['1.5']} | typing check: {r['wrong']} wrong of {r['chars']}\n     {r['stats']}\n")
        for t in TRIMS:
            f.write(f"\nFEWER RULES: {t['name']}\n" + ''.join(f"     {q['n']:3d} rules  {q['score']:.2f}\n" for q in t['trims']))
            f.write('     what each rule is worth: ' + ', '.join(f'{k} {v:.2f}' for v, k in t['worth']) + '\n')
    json.dump(sorted(res, key=lambda r: -r['score']), open(os.path.join(out, 'phase2.json'), 'w'), indent=1)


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
    ap = argparse.ArgumentParser(); ap.add_argument('--minutes', type=float, default=180); ap.add_argument('--workers', type=int, default=14)
    ap.add_argument('--out', required=True); ap.add_argument('--only', type=int, default=0)
    a = ap.parse_args(); out = os.path.join(HERE, 'results', a.out); os.makedirs(os.path.join(out, 'partial'), exist_ok=True)
    B = os.path.join(HERE, 'build'); q = mp.Queue()
    for i in range(a.workers):
        w = os.path.join(out, 'workers', f'w{i}'); os.makedirs(os.path.join(w, 'data', 'layouts')); os.makedirs(os.path.join(w, 'data', 'corpus_raw'))
        for f in ('tetra_mana', 'config.jsonc', 'weights.toml'): shutil.copy(os.path.join(B, f), w)
        shutil.copy(os.path.join(B, 'data', 'corpus_raw', os.environ['TETRA_CORPUS']), os.path.join(w, 'data', 'corpus_raw')); q.put(i)
    start = time.time(); end = start + 60 * a.minutes; tot = end - start; res = []; V = versions()
    names = list(V)[:a.only] if a.only else list(V); W = a.workers; gap = 60 * min(6, a.minutes / 12)
    if os.environ.get('T9_PICK'): names = [n for n in V if any(p in n for p in os.environ['T9_PICK'].split(','))]
    print(f"{len(names)} starts, {W} at a time; ends about {time.strftime('%H:%M', time.localtime(end))}", flush=True)
    def shared():
        found = set()
        for r in res:
            u = r['rules']
            found |= {('magic', k, v) for k, v in u['magic'].items()} | {('magic2', k[0], k[1], v) for k, v in u['magic2'].items()} | {('adapt', k[0], k[1], v) for k, v in u['adapt'].items()}
            found |= {('adapt2', k[0], k[1], k[2], v) for k, v in u['adapt2'].items()} | {('mswap', k, *v) for k, v in u['mswap'].items()} | {('cswap', k, v) for k, v in u['cswap'].items()}
        return tuple(sorted(found))
    def bests():
        b = {}
        for r in sorted(res, key=lambda r: -r['score']): b.setdefault(' '.join(r['rows']), r)
        return list(b.values())
    def clear():
        for f in os.listdir(os.path.join(out, 'partial')): os.remove(os.path.join(out, 'partial', f))
    try:
        with mp.Pool(W, initializer=winit, initargs=(q, out), maxtasksperchild=None) as pool:
            te = start + .42 * tot - gap; stage(pool, [(n, V[n][0], V[n][1], V[n][2], te, (), '1') for n in names[:W]], out, res, 'stage 1', te)
            clear(); fd = shared(); te = start + .70 * tot - gap; b = bests(); top = [r for r in b if r['score'] > b[0]['score'] - 4][:W]; top = [(r['name'], r) for r in top] + [(r['name'] + ' again', r) for r in top][:W - len(top)]
            print(f'Stage 2: {len(top)} layouts, {len(fd)} rules shared between them', flush=True); stage(pool, [(n, r['rows'], r['rules'], r['x'] or r['mir'], te, fd, '2') for n, r in top], out, res, 'stage 2', te)
            clear(); fd = shared(); te = start + .93 * tot - gap; b = bests(); k = max(1, W // 2)
            print(f'Stage 3: the best {min(k, len(b))} again, {len(fd)} rules shared', flush=True)
            stage(pool, [(f"{r['name']} {'ab'[i]}", r['rows'], r['rules'], r['x'] or r['mir'], te, fd, '3') for i in range(2) for r in b[:k]][:W], out, res, 'stage 3', te)
            clear(); summary(out, res, 'trimming the rules'); print('Trimming the rules of the best layouts', flush=True)
            for t in pool.imap_unordered(trim, [(r, end) for r in bests()[:6]]): TRIMS.append(t); summary(out, res, 'trimming the rules')
        summary(out, res, 'finished'); print(open(os.path.join(out, 'summary.txt')).read()[:6000])
    finally:
        shutil.rmtree(os.path.join(out, 'workers'), ignore_errors=True)


if __name__ == '__main__':
    main()
