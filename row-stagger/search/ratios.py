#!/usr/bin/env python3
"""T32: what the rounds found, side by side.

    python3 ratios.py [run]      run = the date-time in the result folders' names (default: the newest). Writes results/T32_ratios.txt and .json.

Every round is the same search with one family of prices at another level. For the best layout of each round this shows
  - "gain": how far it beats the reference layout BY THAT ROUND'S OWN PRICES. The reference is the best layout of the base rounds (T29's best until one is finished).
    Nothing gained = at that level the price does not change which layout wins,
  - "by base": what it scores by the base prices, after the whole-text check, and its statistics in % of key presses on the whole search text.
Then, for each family, the averages at each level; in (brackets) how far the searches of that level lie apart, which is what chance does.
"""
import os, sys, json, glob, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); os.chdir(HERE)
os.environ.update(TETRA_SPLAY='1', TETRA_PINKY_ALT='1', TETRA_CORPUS='mix9'); os.environ.pop('T30_PRICES', None)
import variants
import driver as d, geo, compare as C, search as Z
Z.d = d; Z.geo = geo; Z.S = d; Z.C = C; geo.STEP = .25; geo.SHARE_MM = 10.7; geo.KEYS16 = True
d.set_screen(d.RAW_CASE[:1000])
COLS = [('whole', 'same finger'), ('sfany', 'one finger, saved too'), ('skb', 'same key'), ('usfs', 'one between'), ('redirectnothumbs', 'redirects'), ('rollnothumbs', 'rolls'), ('twoways', 'two ways')]
W = lambda t: max(len(t) + 2, 9)


def measure(r, prices=None):
    """Score a result by a price list of this folder (None: prices.toml, the base), on the whole search text."""
    if prices: os.environ['T30_PRICES'] = prices
    else: os.environ.pop('T30_PRICES', None)
    d._ENG.clear(); d.T3 = json.loads(r['g'][3]); geo.set_board18('flat', Z.HALF, Z.HALF); ru = d.unclean(r['rules'])
    q = dict(C.stats(r['rows'], ru, '', True)); lay, th = d.on_board(r['rows'], ru, True); q['whole'] = d.engine().whole(lay, r['rows'], ru, th, d.T3)
    q['checked'] = q['score'] + next(l['points'] for l in d.engine().p.lines if l['id'] == 'usfbw') * max(0, q['whole'] - q['usfb']); q['nrules'] = Z.nrules(ru)
    os.environ.pop('T30_PRICES', None); return q


def main():
    runs = sorted({m.group(1) for p in glob.glob(os.path.join(HERE, 'results', 't32_*_*')) for m in [re.match(r't32_(\d{4}-\d{4})_', os.path.basename(p))] if m})
    if not runs: print('No T32 results yet.'); return
    run = sys.argv[1] if len(sys.argv) > 1 else runs[-1]; variants.write(); best = {}
    for name, fam, m, s in variants.rounds():
        f = os.path.join(HERE, 'results', f't32_{run}_{name}', 'phase2.json')
        try: J = json.load(open(f))
        except Exception: continue
        if J: best[name] = max(J, key=lambda q: q.get('checked', q['score']))
    if not best: print('No finished results in run', run); return
    base = {n: measure(r) for n, r in best.items()}; bases = [n for n, f, m, s in variants.rounds() if f is None and n in best]
    refname = max(bases, key=lambda n: base[n]['checked']) if bases else None; ref = best[refname] if refname else json.load(open(os.path.join(HERE, 't29_best.json')))
    keys = lambda r: ' '.join(r['rows']).split(); R = []
    for name, fam, m, s in variants.rounds():
        if name not in best: continue
        r = best[name]; pf = f'prices_{name}.toml'; own = measure(r, pf); refo = measure(ref, pf); b = base[name]
        R.append(dict(name=name, family=fam, level=m, seed=s, what=variants.what(name), start=r['name'], rows=r['rows'], rules=r['rules'], g=r['g'], own=own['checked'], ref_own=refo['checked'], gain=own['checked'] - refo['checked'],
                      base_score=b['score'], base=b['checked'], n=b['nrules'], same=sum(x == y for x, y in zip(keys(r), keys(ref))), **{k: b.get(k) for k, _ in COLS}))
    L = [f'Tetra T32, run {run}: fine-tuning the prices. {len(R)} of {len(variants.NAMES)} rounds so far.',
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
    L.append('')
    for r in R:
        T3 = json.loads(r['g'][3]); L.append(f"{r['name']}: {r['what']}. Began from: {r['start']}")
        L += ['    ' + x for x in r['rows']] + [f"    thumbs {T3.get('A')} | {T3.get('B')}, thumb letter {T3.get('x')}", '    rules ' + json.dumps(r['rules'], ensure_ascii=False), '']
    os.makedirs(os.path.join(HERE, 'results'), exist_ok=True); t = '\n'.join(L)
    open(os.path.join(HERE, 'results', 'T32_ratios.txt'), 'w', encoding='utf8').write(t + '\n'); json.dump(dict(run=run, reference=refname or 'T29 best', rounds=R), open(os.path.join(HERE, 'results', 'T32_ratios.json'), 'w'), ensure_ascii=False, default=str)
    print(t)


if __name__ == '__main__':
    main()
