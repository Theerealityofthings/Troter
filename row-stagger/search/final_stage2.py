#!/usr/bin/env python3
"""Pick the boards for the deep search, after step 1 of tetra15.sh.

    python3 final_stage2.py <run start time> [boards to keep, default 3]

Step 1 searched the mirrored boards (both hands share one stagger). This step also tries
the two halves with their OWN stagger: the best layouts from step 1 are scored on all 81
left/right combinations (top and bottom row of each hand: straight, 1/4 or 1/2 key toward
the pinky, or the levels in T4_LEVELS), the most promising combinations get a short polish, and the best boards, mirrored
or not, go to the deep search. The best step-1 layouts are also added to the starting layouts
(seeds.json) of the deep search. If anything here fails, it falls back to the mirrored ranking.
"""
import json, glob, os, sys, time, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
since = float(sys.argv[1]); topn = int(sys.argv[2]) if len(sys.argv) > 2 else 3
N_LAYOUTS = 4      # best step-1 layouts tried on every left/right combination
N_POLISH = 8       # combinations that get a short polish before the final pick
# Tetra 3-key thumbs: the thumb setup (JSON in g[3]) travels with the layout. For the boards
# that go on, every key order on the two thumbs (3! x 3!) and both sides (which thumb holds
# Shift and Magic) is scored, and the best order goes to the deep search.

rows_all = []
newest = None
for f in sorted(glob.glob(os.path.join(HERE, 'results', '*', 'phase2.json'))):
    if os.path.getmtime(f) < since:
        continue
    newest = os.path.dirname(f)
    for r in json.load(open(f)):
        rows_all.append(r)
best = {}
for r in rows_all:
    k = (json.dumps(r['g']), r.get('share', 10.7))
    if k not in best or r['score'] > best[k]['score']:
        best[k] = r
ranked = sorted(best.values(), key=lambda r: -r['score'])


def name(v):
    return {0: 'straight', -1: '1/4 pinky', -2: '1/2 pinky', 1: '1/4 index', 2: '1/2 index'}.get(v, str(v))


def write_patterns(items):
    by_share = {}
    for score, share, g, note in items:
        by_share.setdefault(share, []).append(g)
        print(f"  {score:.2f}  share {share}  {note}")
    for share, pats in by_share.items():
        fn = os.path.join(HERE, f'deep_patterns_{share}.json')
        json.dump(pats, open(fn, 'w'))
        print(fn)


def fallback(reason):
    print(f'  per-hand step skipped ({reason}); using the mirrored ranking')
    write_patterns([(r['score'], r.get('share', 10.7), r['g'],
                     f"top {name(r['g'][1][0])}  bottom {name(r['g'][2][0])}" + (f" | thumbs {r['g'][3]}" if cfg_of(r) else '')) for r in ranked[:topn]])


def cfg_of(r):
    g = r['g']
    return g[3] if len(g) > 3 and g[3] else None


def set_cfg(d, cfg):
    d.T3 = json.loads(cfg) if cfg else None


def thumb_orders(cfg):
    """Every key order on the two thumbs and both sides, as setup JSON texts."""
    import itertools
    c = json.loads(cfg)
    out = []
    for aside in (0, 1):
        for A in itertools.permutations(['shift', 'magic', 'x']):
            for B in itertools.permutations(['enter', 'space', 'x']):
                out.append(json.dumps(dict(c, A=list(A), B=list(B), aside=aside), sort_keys=True))
    return out


def per_hand():
    os.environ.setdefault('TETRA_CORPUS', 'iweb10m')
    sys.path.insert(0, HERE)
    import geo, driver as d, search_all as S
    S.d = d; S.geo = geo
    share = ranked[0].get('share', 10.7)
    geo.STEP = 0.25; geo.SHARE_MM = share; geo.KEYS16 = True
    S.GEOPARAMS.update({'step': 0.25, 'share': share, 'keys18': True, 'keys16': True})
    # the best layout of each of the best step-1 boards
    cands = []
    for r in ranked:
        if len(cands) >= N_LAYOUTS:
            break
        if all(r['rows'] != c['rows'] for c in cands):
            cands.append(r)
    # row-stagger levels tried per hand (0 straight, -1 1/4, -2 1/2 key toward the pinky); a run
    # can narrow them, e.g. T4_LEVELS="-1,-2"
    lv = tuple(int(x) for x in os.environ.get('T4_LEVELS', '0,-1,-2').split(','))
    combos = [(tl, bl, tr, br) for tl in lv for bl in lv for tr in lv for br in lv]
    # T5: or each hand one of a list of top,bottom pairs, every left/right mix of them
    # (e.g. T5_HAND_PAIRS="-2,-2 -2,-1 -1,-2 -2,0 0,-2 -1,0 0,-1")
    if os.environ.get('T5_HAND_PAIRS'):
        hp = [tuple(int(v) for v in p.split(',')) for p in os.environ['T5_HAND_PAIRS'].split()]
        combos = [(tl, bl, tr, br) for (tl, bl) in hp for (tr, br) in hp]
    t0 = time.time()
    scores = {}   # combo -> (score, layout index)
    for li, c in enumerate(cands):
        rules = S.unclean(c['rules'])
        set_cfg(d, cfg_of(c))
        d._corpus_cleanup()   # (a doubled letter makes a text per board; old ones go before new ones are written)
        parts, keys, adjs = [], [], []
        for ci, (tl, bl, tr, br) in enumerate(combos):
            if geo.set_board18('flat', (tl,) * 6 + (tr,) * 6, (bl,) * 6 + (br,) * 6) is None:
                continue
            rows = geo.apply_dead(c['rows'])
            if not d.complete(rows, rules):
                continue
            tag = f'lr{ci}'
            d.write_layout(tag, rows, 0, rules)
            I_ = d.keyinfo(rows)
            parts.append(f'(corpus {d.write_corpus(rules, I_, 0)}) (score {tag})')
            adjs.append(d.shift_hold_adj(rules, I_))   # T5: new Shift presses for Shift symbols
            keys.append((tl, bl, tr, br))
        vals = []
        for k in range(0, len(parts), 40):
            o = d.run(' '.join(parts[k:k + 40]))
            got = []
            for line in o.split('\n'):
                try:
                    got.append(float(line.strip()))
                except ValueError:
                    pass
            if len(got) != len(parts[k:k + 40]):
                raise RuntimeError('score parse failed: ' + o[-300:])
            vals += got
        vals = [v + a for v, a in zip(vals, adjs)]
        for key, v in zip(keys, vals):
            if key not in scores or v > scores[key][0]:
                scores[key] = (v, li)
    print(f'  per-hand: {len(cands)} layouts x {len(combos)} left/right boards scored in {time.time() - t0:.0f} s')
    # short polish of the most promising combinations (letters may move to fit the board)
    order = sorted(scores, key=lambda k: -scores[k][0])
    polished = []
    for key in order[:N_POLISH]:
        tl, bl, tr, br = key
        c = cands[scores[key][1]]; rules = S.unclean(c['rules'])
        cfg = cfg_of(c); set_cfg(d, cfg)
        geo.set_board18('flat', (tl,) * 6 + (tr,) * 6, (bl,) * 6 + (br,) * 6)
        rows = S.improve(geo.apply_dead(c['rows']), rules, 'lrp')
        sc = d.eval_rules(rows, 0, rules, tag='lrq')
        if cfg:
            # thumb key order: score all 72 orders, keep the best, then polish the fingers for it
            # (only orders that keep a letter's two keys on different hands: chiral)
            orders = [o for o in thumb_orders(cfg) if d.chiral_ok(rows, json.loads(o))]
            vals = d.eval_many([(rows, 0, rules)] * len(orders), tag='to', t3s=[json.loads(o) for o in orders])
            best_o = max(zip(vals, orders))
            if best_o[0] > sc + 1e-9:
                set_cfg(d, best_o[1])
                geo.set_board18('flat', (tl,) * 6 + (tr,) * 6, (bl,) * 6 + (br,) * 6)
                rows2 = S.improve(rows, rules, 'lrp')
                sc2 = d.eval_rules(rows2, 0, rules, tag='lrq')
                if sc2 >= best_o[0]:
                    rows, sc = rows2, sc2
                else:
                    sc = best_o[0]
                cfg = best_o[1]
            ranked_o = sorted(zip(vals, orders), reverse=True)
            print(f'  thumb orders for {key}: best {ranked_o[0][0]:.2f}, default {vals[orders.index(cfg_of(c))] if cfg_of(c) in orders else float("nan"):.2f}, worst {ranked_o[-1][0]:.2f}  ->  {S.t3_label(cfg).split(" | ", 1)[1]}')
        polished.append((sc, key, rows, c, cfg))
    polished.sort(key=lambda t: -t[0])
    print(f'  per-hand: polished {len(polished)} boards, {time.time() - t0:.0f} s in total')
    out = []
    for sc, (tl, bl, tr, br), rows, c, cfg in polished[:topn]:
        if (tl, bl) == (tr, br):
            g = ['flat', [tl] * 6, [bl] * 6]
            note = f'top {name(tl)}  bottom {name(bl)} (both hands)'
        else:
            g = ['flat', [tl] * 6 + [tr] * 6, [bl] * 6 + [br] * 6]
            note = f'LEFT top {name(tl)} bottom {name(bl)} | RIGHT top {name(tr)} bottom {name(br)}'
        if cfg:
            g = g + [cfg]
            note += ' | ' + S.t3_label(cfg)
        out.append((sc, share, g, note))
    # record the full per-hand ranking next to the step-1 results
    if newest:
        json.dump({'raw': [{'board': list(k), 'score': scores[k][0], 'layout': cands[scores[k][1]]['rows'], 'thumbs': cfg_of(cands[scores[k][1]])} for k in order],
                   'polished': [{'board': list(k), 'score': s, 'rows': rw, 'thumbs': cf} for s, k, rw, _, cf in polished]},
                  open(os.path.join(newest, 'per_hand.json'), 'w'), indent=1)
    # the deep search starts from the best step-1 layouts too
    try:
        sf = os.path.join(HERE, 'seeds.json'); sd = json.load(open(sf))
        new = []
        for s_, k, rw, _, _cf in polished[:4]:
            ten = list(rw)   # T7: all 12 keys. Cutting the outer pinky keys lost whatever sat there (a symbol for good)
            if ten not in new and ten not in sd['seeds']:
                new.append(ten)
        sd['seeds'] = new + sd['seeds']
        json.dump(sd, open(sf, 'w'), indent=1)
        print(f'  added {len(new)} step-1 layouts to the starting layouts')
    except Exception as e:
        print('  (could not add starting layouts:', e, ')')
    return out


if not ranked:
    print('  no step-1 results found')
    sys.exit(0)
try:
    picked = per_hand()
    if not picked:
        raise RuntimeError('no per-hand result')
    write_patterns(picked)
except Exception as e:
    traceback.print_exc()
    fallback(f'{type(e).__name__}: {e}')
