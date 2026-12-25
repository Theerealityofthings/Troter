#!/usr/bin/env python3
"""T33: what the rounds found, side by side.

    python3 ratios.py [run]      run = the date-time in the result folders' names (default: the newest). Writes results/T33_ratios.txt and .json.
    python3 ratios.py balance <run>      the text of the balanced round, worked out from the base round and the four type rounds of that run (last line printed)

Every round is the same search with one family of prices at another level. For the best layout of each round this shows
  - "gain": how far it beats the reference layout BY THAT ROUND'S OWN PRICES. The reference is the best layout of the base rounds (T29's best until one is finished).
    Nothing gained = at that level the price does not change which layout wins,
  - "by base": what it scores by the base prices, after the whole-text check, and its statistics in % of key presses on the whole search text.
Then, for each family, the averages at each level; in (brackets) how far the searches of that level lie apart, which is what chance does.
T33: then the same layouts by the TYPE of typing (web pages, Reddit comments, typing quotes, chat), each on text of that type that no search saw, by the base
prices. "loss" = how far a layout lies below the best layout for that type: what that type of typing gives up by using this layout.
"""
import os, sys, json, glob, re, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); os.chdir(HERE)
os.environ.pop('T30_PRICES', None)
import variants
os.environ.update(TETRA_SPLAY='1', TETRA_PINKY_ALT='1', TETRA_CORPUS=variants.MIX)      # everything here is measured on the even mix, whatever a round searched on
import driver as d, geo, compare as C, search as Z
Z.d = d; Z.geo = geo; Z.S = d; Z.C = C; geo.STEP = .25; geo.SHARE_MM = 10.7; geo.KEYS16 = True
d.set_screen(d.RAW_CASE[:1000])
COLS = [('whole', 'same finger'), ('sfany', 'one finger, saved too'), ('skb', 'same key'), ('usfs', 'one between'), ('redirectnothumbs', 'redirects'), ('rollnothumbs', 'rolls'), ('twoways', 'two ways')]
W = lambda t: max(len(t) + 2, 9)


def measure(r, prices=None, keep=False):
    """Score a result by a price list of this folder (None: prices.toml, the base), on the whole search text. keep: the scorer of the call before serves again."""
    if prices: os.environ['T30_PRICES'] = prices
    else: os.environ.pop('T30_PRICES', None)
    if not keep: d._ENG.clear()
    d.T3 = json.loads(r['g'][3]); geo.set_board18('flat', Z.HALF, Z.HALF); ru = d.unclean(r['rules'])
    q = dict(C.stats(r['rows'], ru, '', True)); lay, th = d.on_board(r['rows'], ru, True); q['whole'] = d.engine().whole(lay, r['rows'], ru, th, d.T3)
    q['checked'] = q['score'] + next(l['points'] for l in d.engine().p.lines if l['id'] == 'usfbw') * max(0, q['whole'] - q['usfb']); q['nrules'] = Z.nrules(ru)
    os.environ.pop('T30_PRICES', None); return q


def set_text(spec):
    """Measure on another text of this folder from here on."""
    d.RAW_CASE = re.sub('[\ue000-\ue1ff]', '', d.troter.clean(d.read_corpus(spec))); d.RAW = d.RAW_CASE.lower(); d._ENG.clear()


def by_type(best):
    """{round: {type: the score of its best layout by the base prices, after the whole-text check, on that type's check text}}. Kept in results/bytype_scores.json."""
    cf = os.path.join(HERE, 'results', 'bytype_scores.json'); ver = hashlib.md5(b''.join(open(os.path.join(HERE, f), 'rb').read() for f in ('troter.c', 'troter.py', 'prices.toml', 'driver.py', 'geo.py', 'compare.py'))).hexdigest()
    try: cache = json.load(open(cf)); cache = cache if cache.get('ver') == ver else {'ver': ver}
    except Exception: cache = {'ver': ver}
    key = lambda r, t: hashlib.md5(json.dumps([t, r['rows'], r['rules'], r['g'][3]], sort_keys=True).encode()).hexdigest(); n0 = len(cache)
    try:
        for t, _ in variants.TYPES:
            todo = [n for n, r in best.items() if key(r, t) not in cache]
            if todo: set_text('check_' + t)
            for i, n in enumerate(todo): cache[key(best[n], t)] = measure(best[n], keep=i > 0)['checked']
    finally: set_text(variants.MIX)
    if len(cache) != n0: os.makedirs(os.path.dirname(cf), exist_ok=True); json.dump(cache, open(cf + '.new', 'w')); os.replace(cf + '.new', cf)
    return {n: {t: cache[key(r, t)] for t, _ in variants.TYPES} for n, r in best.items()}


def load_best(run):
    best = {}
    for name, fam, m, s in variants.rounds():
        try: J = json.load(open(os.path.join(HERE, 'results', f't33_{run}_{name}', 'phase2.json')))
        except Exception: continue
        if J: best[name] = max(J, key=lambda q: q.get('checked', q['score']))
    return best


def losses(bt, names=None):
    """for each type: the best score among these rounds, and how far each round lies below it"""
    names = [n for n in (names or bt) if n in bt]; top = {t: max(bt[n][t] for n in names) for t, _ in variants.TYPES}
    return top, {n: {t: top[t] - bt[n][t] for t, _ in variants.TYPES} for n in bt}


def balance(run):
    """The text of the balanced round: more of the types that lose most when the layout is searched on the even mix. Worked out once for a run, from its base
    round and its four type rounds, and kept in results/t33_<run>_balance.json. A type's loss = how far the base round's layout lies below the best of those five
    layouts on that type's check text. A type that loses twice the average gets one and a half times the text (never more than twice, never less than half).
    Equal parts again if a round is missing or if no type loses half a point."""
    f = os.path.join(HERE, 'results', f't33_{run}_balance.json')
    try: return json.load(open(f))
    except Exception: pass
    need = ['base_s1'] + [f'only{t}_s1' for t, _ in variants.TYPES]; best = load_best(run); one = {t: 1.0 for t, _ in variants.TYPES}
    if not all(n in best for n in need): B = dict(times=one, why='equal parts: the base round or a type round of this run is missing', loss=None)
    else:
        _, L = losses(by_type({n: best[n] for n in need})); L = L['base_s1']; m = sum(L.values()) / len(L)
        if max(L.values()) < 0.5: B = dict(times=one, why='equal parts: no type of typing loses half a point on the even mix', loss=L)
        else: B = dict(times={t: min(2.0, max(0.5, 1 + 0.5 * (L[t] - m) / m)) for t in L}, why='more text for the types that lose more than the average', loss=L)
    top = max(B['times'].values()); B['share'] = {t: v / sum(B['times'].values()) for t, v in B['times'].items()}
    B['corpus'] = '+'.join(f'type_{t}:{int(variants.PART * B["times"][t] / top)}' for t, _ in variants.TYPES)
    os.makedirs(os.path.dirname(f), exist_ok=True); json.dump(B, open(f + '.new', 'w')); os.replace(f + '.new', f); return B


def main():
    runs = sorted({m.group(1) for p in glob.glob(os.path.join(HERE, 'results', 't33_*_*')) for m in [re.match(r't33_(\d{4}-\d{4})_', os.path.basename(p))] if m})
    if not runs: print('No T33 results yet.'); return
    run = sys.argv[1] if len(sys.argv) > 1 else runs[-1]; variants.write(); best = load_best(run)
    if not best: print('No finished results in run', run); return
    base = {n: measure(r) for n, r in best.items()}; bases = [n for n, f, m, s in variants.rounds() if f is None and n in best]
    refname = max(bases, key=lambda n: base[n]['checked']) if bases else None; ref = best[refname] if refname else json.load(open(os.path.join(HERE, 't29_best.json')))
    keys = lambda r: ' '.join(r['rows']).split(); R = []
    for name, fam, m, s in variants.rounds():
        if name not in best: continue
        r = best[name]; pf = f'prices_{name}.toml'; own = measure(r, pf); refo = measure(ref, pf); b = base[name]
        R.append(dict(name=name, family=fam, level=m, seed=s, what=variants.what(name), start=r['name'], rows=r['rows'], rules=r['rules'], g=r['g'], own=own['checked'], ref_own=refo['checked'], gain=own['checked'] - refo['checked'],
                      base_score=b['score'], base=b['checked'], n=b['nrules'], same=sum(x == y for x, y in zip(keys(r), keys(ref))), **{k: b.get(k) for k, _ in COLS}))
    L = [f'Tetra T33, run {run}: what each change does. {len(R)} of {len(variants.NAMES)} rounds so far.',
         f'Reference layout: {"the best of the base rounds, " + refname if refname else "T29 best (no base round is finished yet)"}. "gain" = how far a round\'s best layout beats it by the round\'s own prices.',
         '"by base" = its score by the base prices after the whole-text check. The other numbers are % of key presses on the whole search text; "keys" = keys in the same place as the reference (of 36).', '']
    L.append(f"{'round':26s}{'gain':>7s}{'by base':>9s}{'rules':>6s}{'keys':>5s}" + ''.join(f'{t:>{W(t)}s}' for _, t in COLS))
    for r in R: L.append(f"{r['name']:26s}{r['gain']:+7.2f}{r['base']:9.2f}{r['n']:6d}{r['same']:5d}" + ''.join(f'{r.get(k) or 0:{W(t)}.3f}' for k, t in COLS))
    mean = lambda v: sum(v) / len(v); spread = lambda v: max(v) - min(v)
    for fam in variants.USE:
        L += ['', f'{variants.FAMILIES[fam][0]}: the average of each level\'s searches; in (brackets) how far they lie apart',
              f"{'level':>7s}{'n':>3s}{'gain':>14s}{'by base':>14s}{'rules':>12s}" + ''.join(f'{t:>{W(t) + 8}s}' for _, t in COLS)]
        for m in sorted(set(variants.LEVELS[fam]) | {1.0}):
            G = [r for r in R if (r['family'] == fam and r['level'] == m) or (m == 1.0 and r['family'] is None)]
            if not G: continue
            cell = lambda k, w, p: f"{mean([g[k] or 0 for g in G]):{w}.{p}f} ({spread([g[k] or 0 for g in G]):.{p}f})"
            L.append(f"{m:7g}{len(G):3d}{cell('gain', 7, 2):>14s}{cell('base', 7, 2):>14s}{cell('n', 5, 1):>12s}" + ''.join(f'{cell(k, W(t), 3):>{W(t) + 8}s}' for k, t in COLS))
    # T33: by the type of typing
    bt = by_type(best); top, ls = losses(bt); TY = variants.TYPES; short = {'web': 'web', 'reddit': 'Reddit', 'quotes': 'quotes', 'chat': 'chat'}
    L += ['', 'By the type of typing: the same layouts on text of each type that no search saw (base prices, after the whole-text check).',
          '"loss" = how far below the best layout for that type; "worst" = the largest of the four losses. A layout that suits every type has small losses everywhere.',
          f"{'round':26s}" + ''.join(f'{short[t]:>9s}' for t, _ in TY) + '   |' + ''.join(f'{"loss " + short[t]:>13s}' for t, _ in TY) + f"{'worst':>8s}{'average':>9s}"]
    for r in R:
        n = r['name']; r['by_type'] = bt[n]; r['loss'] = ls[n]
        L.append(f'{n:26s}' + ''.join(f'{bt[n][t]:9.2f}' for t, _ in TY) + '   |' + ''.join(f'{ls[n][t]:13.2f}' for t, _ in TY) + f'{max(ls[n].values()):8.2f}{sum(ls[n].values()) / 4:9.2f}')
    L.append(f"{'best for the type':26s}" + ''.join(f'{top[t]:9.2f}' for t, _ in TY))
    bf = os.path.join(HERE, 'results', f't33_{run}_balance.json')
    if os.path.exists(bf):
        B = json.load(open(bf)); L.append('The balanced round searched on: ' + ', '.join(f'{w} {100 * B["share"][t]:.0f}%' for t, w in TY) + f' ({B["why"]}).')
    L.append('')
    for r in R:
        T3 = json.loads(r['g'][3]); L.append(f"{r['name']}: {r['what']}. Began from: {r['start']}")
        L += ['    ' + x for x in r['rows']] + [f"    thumbs {T3.get('A')} | {T3.get('B')}, thumb letter {T3.get('x')}", '    rules ' + json.dumps(r['rules'], ensure_ascii=False), '']
    os.makedirs(os.path.join(HERE, 'results'), exist_ok=True); t = '\n'.join(L)
    open(os.path.join(HERE, 'results', 'T33_ratios.txt'), 'w', encoding='utf8').write(t + '\n'); json.dump(dict(run=run, reference=refname or 'T29 best', rounds=R), open(os.path.join(HERE, 'results', 'T33_ratios.json'), 'w'), ensure_ascii=False, default=str)
    print(t)


if __name__ == '__main__':
    if sys.argv[1:2] == ['balance']: print(balance(sys.argv[2])['corpus'])
    else: main()
