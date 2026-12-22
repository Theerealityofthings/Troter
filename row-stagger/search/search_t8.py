#!/usr/bin/env python3
"""Tetra layout search T8: one board (1/2 top, 1/2 bottom, both hands), many versions of the layout.

Stage 1  every version (H on index / on pinky, B in its three places, period and comma on the right pinky, J on the
         right pinky, and free ones started from other layouts) is searched at the same time, one per process: polish,
         a WIDE rule search (Magic, two-key Magic, adaptive swaps, two-key swaps, Magic swaps and every chiral pair),
         then rounds of shaking the letters and the rules, keeping only what scores better.
Stage 2  the best layouts again, each also offered every rule that any other search found.
End      thumb key orders, the Shift symbols, and the check that the rules type the text back (verify.py).
"""
import os, sys, json, time, shutil, random, argparse, multiprocessing as mp
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
CFG = {"A": ["magic", "shift", "x"], "B": ["x", "space", "enter"], "aside": 1, "dup": None, "mode": "opp", "x": None}
HALF = (-2,) * 6
KINDS = ('magic', 'magic2', 'mswap', 'adapt', 'adapt2', 'cswap')
E = {'magic': {}, 'adapt': {}, 'chiral': False, 'thumb': {}, 'mswap': {}, 'magic2': {}, 'adapt2': {}, 'cswap': {}}

# version: (what it is, start rows, letters that stay on their keys)
V = {
 'H index':                     (["< x l d m w f y o u - >", "b n r t s g . h a e i ,", "| q j k c v ' p \" z ? &"], 'h'),
 'H pinky':                     (["< x l d m w , u o y f >", "b n r t s g . i a e h '", "| q j k c v - p \" ? z &"], 'h'),
 'H index, . , on pinky':       (["< x l d m w f y o u , >", "b n r t s g k h a e i .", "| q \" j c v ' p - z ? &"], 'h.,'),
 'H index, . , on pinky, - in': (["< x l d m w p y o u , >", "b n r t s g - h a e i .", "| q j k c v ' f \" z ? &"], 'h.,-'),
 'H index, J on pinky':         (["< x l d m w f y o u j >", "b n r t s g . h a e i ,", "| q z k c v ' p - \" ? &"], 'hj'),
 'H index, B by L':             (["< b l d m w f y o u . >", "x n r t s g k h a e i ,", "| q \" j c v ' p - z ? &"], 'hb'),
 'H index, B by H':             (["< \" l d m w b y o u - >", "p n r t s g . h a e i ,", "| q j k c v ' f x z ? &"], 'hb'),
 'H pinky, B by L':             (["< b l d m w . u o y f >", "x n r t s g , i a e h j", "| q \" k c v - p ' ? z &"], 'hb'),
 'H index, P-X':                (["< x l d m w p y o u - >", "b n r t s g . h a e i ,", "| q j k c v ' f \" z ? &"], 'h'),
 'free 1 (random)':             (None, ''),
 'free 2 (random)':             (None, ''),
 'free 3 (from Gallium)':       ('Gallium', ''),
 'free 4 (from Cure)':          ('Cure', ''),
 'free 5 (from chog-v2)':       ('chog-v2', ''),
}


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
        if on(a) and a not in ru['magic'] and a not in ru['mswap']:
            c += [('magic', a, z) for z in sorted((k for k in KS if k != a), key=lambda k: -BI[a + k])[:8]]
    n = 0
    for bg, _ in BI.most_common(600):
        a, z = bg
        if a == z or not on(a) or not on(z): continue
        ks = sorted((k for k in KS if k not in (a, z) and BI[a + k] / N < 3e-5 and fing(k) != fing(a)), key=lambda k: cost(k, a))[:2]
        c += [('adapt', a, z, k) for k in ks]; n += 1
        if n >= 130: break
    n = m = 0
    for g, _ in T.most_common(2500):
        x, y, z = g
        if z == y or not (on(x) and on(y) and on(z)): continue
        if y in low and m < 160: c.append(('magic2', x, y, z)); m += 1
        if n < 130:
            ks = sorted((k for k in KS if k not in (x, y, z) and T.get(x + y + k, 0) / N < 4e-6 and fing(k) not in (fing(x), fing(y))), key=lambda k: cost(k, y))[:2]
            if T.get(x + y + y, 0) / N < 4e-6 and fing(y) != fing(x) and x != y: ks = [y] + ks
            c += [('adapt2', x, y, z, k) for k in ks]; n += 1
    L = [k for k in KS if fing(k) <= 4]; R = [k for k in KS if fing(k) >= 5]
    c += [('cswap', a, b) for a in L for b in R] + [('cswap', b, a) for a in L for b in R]
    return [k for k in dict.fromkeys(c) if valid(ru, k)]


def valid(ru, c):
    if c[0] not in KINDS: return False
    if c[0] == 'magic' and (c[1] in ru['magic'] or c[1] in ru['mswap']): return False
    if c[0] == 'mswap' and (c[1] in ru['magic'] or c[1] in ru['mswap']): return False
    if c[0] == 'magic2' and (c[1], c[2]) in ru['magic2']: return False
    if c[0] == 'adapt' and any((c[1], k) in ru['adapt'] for k in c[2:]): return False
    if c[0] == 'adapt2' and any((c[1], c[2], k) in ru['adapt2'] for k in c[3:]): return False
    if c[0] == 'cswap' and set(c[1:]) & (set(ru['cswap']) | set(ru['cswap'].values())): return False
    return d.within_budget(d.apply(ru, c))


def grow(rows, ru, base, gains, t_end, keep, maxsteps=30, short=48):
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
        if s - base < d.RULE_THR:
            for q in top: gains[q] = 0
            if max((gains[q] for q in cand), default=0) < d.RULE_THR: break
            continue
        ru = d.apply(ru, c); base = s; keep(rows, ru, base)
    return ru, base


def shake(rows, pins, k):
    g = [r.split() for r in rows]
    cells = [(a, b) for a in range(3) for b in range(12) if g[a][b] not in d.DEAD and g[a][b] not in pins]
    for _ in range(k):
        (a, b), (e, f) = random.sample(cells, 2); g[a][b], g[e][f] = g[e][f], g[a][b]
    return [' '.join(r) for r in g]


def refdef(name):
    base = C.REF[name][0]; return geo.apply_dead(base if len(base[0].split()) == 12 else geo.widen(base))


def solve(task):
    name, rows, rules, pins, t_end, extra, stage = task
    t0 = time.time(); d.EXTRA_PINS = pins; tid = ''.join(c if c.isalnum() else '_' for c in name)
    sp = dict(d.DEFAULT_SHIFTP); empty = S.unclean(dict(E, shiftp=sp)); best = [None]
    def keep(r, u, s, note=''):
        if best[0] is None or s > best[0][0]:
            best[0] = (s, r, u)
            json.dump(dict(g=['flat', list(HALF), list(HALF), json.dumps(d.T3)], share=10.7, name=name, stage=f'{stage} {note}', score=s, rows=r,
                           rules=S.clean(u), pins=pins, time=time.strftime('%H:%M:%S')), open(os.path.join(OUT, 'partial', tid + '.json'), 'w'), indent=1)
    if rows is None:      # a free one: random starts, each polished
        c = []
        for _ in range(12):
            x = geo.apply_dead(V['H index'][0]); x = S.improve(shake(x, '', 40), empty, 'rs'); c.append((ev(x, empty), x))
            if time.time() - t0 > .06 * (t_end - t0): break
        rows = max(c)[1]
    elif isinstance(rows, str): rows = refdef(rows)
    rows = geo.apply_dead(rows); ru = S.unclean(rules) if rules else empty
    rows, ru, _ = d.best_shiftp(rows, ru, log=lambda *x: None)
    assert d.complete(rows, ru), rows
    rows = S.improve(rows, ru, 'im'); s = ev(rows, ru); keep(rows, ru, s, 'polished')
    span = t_end - t0; gains = {}; first = True; n = 0
    def rescan(limit):
        c = wide(rows, ru, extra)
        if os.environ.get('T8_MAXC'): c = random.sample(c, min(len(c), int(os.environ['T8_MAXC'])))      # (short tests)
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
            r1 = S.improve(shake(rows, pins + '@#', random.choice(q) + 1), u1, 'sh'); s1 = ev(r1, u1)
            if s1 < s - 1 and n % 2: continue      # letters only: too far behind to be worth new rules
        u1, s1 = grow(r1, u1, s1, gains, t_end - .05 * span, keep if first else (lambda *a: None))
        r2 = S.improve(r1, u1, 'ir'); s2 = ev(r2, u1)
        if s2 > s1: r1, s1 = r2, s2
        u1, s1 = d.prune(r1, 0, u1, log=lambda *x: None)
        if s1 > s + 1e-6 or first:
            rows, ru, s = d.best_shiftp(r1, u1, log=lambda *x: None); keep(rows, ru, s, f'round {n}')
            if time.time() < t_end - .3 * span: rescan(350)
        first = False
    s, rows, ru = best[0]
    # the thumb key orders, both ways round
    import itertools
    orders = [dict(CFG, A=list(a), B=list(b), aside=z) for z in (0, 1) for a in itertools.permutations(['shift', 'magic', 'x']) for b in itertools.permutations(['enter', 'space', 'x'])]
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
    r = dict(g=['flat', list(HALF), list(HALF), json.dumps(d.T3)], share=10.7, name=name, stage=stage, score=st['score'], rows=rows, rules=S.clean(ru), pins=pins,
             stats={k: round(st[k], 3) for k in keys if k in st}, wrong=bad, chars=total, used=used, examples=ex, cover=cover, rounds=n, minutes=round((time.time() - t0) / 60))
    d.T3 = json.loads(json.dumps(CFG)); geo.set_board18('flat', HALF, HALF)
    return r


def draw(rows):
    g = [r.split() for r in rows]; row = lambda t: ' '.join(t)
    return [f"       {row(g[0][1:6])}      {row(g[0][6:11])}", f"     {row(g[1][:6])}      {row(g[1][6:])}", f"       {row(g[2][1:6])}      {row(g[2][6:11])}"]


def rtext(r):
    o = []
    j = lambda x: x if x.strip() else 'space'
    if r['magic']: o.append('Magic after a letter: ' + ', '.join(f'{a}>{b}' for a, b in r['magic'].items()))
    if r['magic2']: o.append('two-key Magic: ' + ', '.join(f'{a}>{b}' for a, b in r['magic2'].items()))
    for k, t in (('adapt', 'adaptive swaps'), ('adapt2', 'two-key swaps')):
        seen = []; done = set()
        for a, b in r[k].items():
            key = (a[:-1], frozenset((a[-1], b)))
            if key not in done: done.add(key); seen.append(f'after {a[:-1]}: {a[-1]}<>{b}')
        if seen: o.append(f'{t}: ' + ', '.join(seen))
    if r['mswap']: o.append('Magic swaps: ' + ', '.join(f'after {a}: Magic={b[0]}, {b[1]}=repeat' for a, b in r['mswap'].items()))
    if r['cswap']: o.append('chiral: ' + ', '.join(f'{a}<>{b}' for a, b in r['cswap'].items()))
    if r.get('shiftp'): o.append('Shift: ' + ', '.join(f'{s} on {b}' for s, b in r['shiftp'].items()))
    return o


def summary(out, res, status):
    live = []
    if status != 'finished':
        for f in os.listdir(os.path.join(out, 'partial')):
            try: live.append(json.load(open(os.path.join(out, 'partial', f))))
            except Exception: pass
    with open(os.path.join(out, 'summary.txt'), 'w') as f:
        f.write(f'Tetra T8, 1/2 top and 1/2 bottom on both hands. STATUS: {status}\nHigher (closer to 0) is better.\n')
        if live:
            f.write('\nRUNNING NOW\n')
            for r in sorted(live, key=lambda r: -r['score']): f.write(f"  {r['score']:8.2f}  {r['name']:30s} {r['stage']} at {r['time']}\n")
        b = {}
        for r in res:
            if r['name'] not in b or r['score'] > b[r['name']]['score']: b[r['name']] = r
        if b: f.write('\nBEST OF EACH VERSION\n')
        for r in sorted(b.values(), key=lambda r: -r['score']):
            T = json.loads(r['g'][3]); nm = {'shift': 'Shift', 'magic': 'Magic', 'enter': 'Enter', 'space': 'Space', 'x': '-'}
            A, B = [' '.join(nm[k] for k in T[s]) for s in 'AB']; L, R = (A, B) if T['aside'] == 0 else (B, A)
            f.write(f"\n{r['score']:8.2f}  {r['name']}  (stage {r['stage']})\n" + '\n'.join(draw(r['rows'])) + f"\n     thumbs: left (outer to inner) {L} | right (inner to outer) {R}\n")
            f.write(''.join(f'     {t}\n' for t in rtext(r['rules'])))
            f.write(f"     cheaper covers {r['cover']['0.5']}, dearer covers {r['cover']['1.5']} | typing check: {r['wrong']} wrong of {r['chars']}\n     {r['stats']}\n")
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
    start = time.time(); end = start + 60 * a.minutes; t1 = start + .62 * 60 * a.minutes; res = []
    names = list(V)[:a.only] if a.only else list(V)
    print(f"{len(names)} versions, {a.workers} at a time; ends about {time.strftime('%H:%M', time.localtime(end))}", flush=True)
    try:
        # as many batches as the workers need (14 workers: one)
        with mp.Pool(a.workers, initializer=winit, initargs=(q, out), maxtasksperchild=None) as pool:
            nb = -(-len(names) // a.workers)
            for b in range(nb):
                te = start + (b + 1) * (t1 - start) / nb - 60 * min(5, a.minutes / 12)
                stage(pool, [(n, V[n][0], None, V[n][1], te, (), '1') for n in names[b * a.workers:(b + 1) * a.workers]], out, res, f'stage 1 ({b + 1}/{nb})', te)
            found = set()
            for r in res:
                u = r['rules']
                found |= {('magic', k, v) for k, v in u['magic'].items()} | {('magic2', k[0], k[1], v) for k, v in u['magic2'].items()} | {('adapt', k[0], k[1], v) for k, v in u['adapt'].items()}
                found |= {('adapt2', k[0], k[1], k[2], v) for k, v in u['adapt2'].items()} | {('mswap', k, *v) for k, v in u['mswap'].items()} | {('cswap', k, v) for k, v in u['cswap'].items()}
            for f in os.listdir(os.path.join(out, 'partial')): os.remove(os.path.join(out, 'partial', f))
            res.sort(key=lambda r: -r['score']); te = end - 60 * min(5, a.minutes / 12)
            top = [(r['name'], r['rows'], r['rules'], r['pins'], te, tuple(sorted(found)), '2') for r in res][:a.workers]
            if top and te - time.time() > 60: print(f'Stage 2: {len(top)} layouts, {len(found)} rules shared between them', flush=True); stage(pool, top, out, res, 'stage 2', te)
        summary(out, res, 'finished'); print(open(os.path.join(out, 'summary.txt')).read()[:6000])
    finally:
        shutil.rmtree(os.path.join(out, 'workers'), ignore_errors=True)


if __name__ == '__main__':
    main()
