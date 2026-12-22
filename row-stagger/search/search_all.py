#!/usr/bin/env python3
"""Tetra stagger search.

Phase 1: every physically possible half-key stagger pattern (each column's top
and bottom key may sit straight, half a key toward the pinky, or half a key
toward the index; neighbours can't overlap), top and bottom rows independent.
Each pattern is scored by hill-climbing from strong seed layouts.

Phase 2: the best patterns (plus the golden column stagger for reference) get
the full treatment: generate, rescore, improve, magic / adaptive / thumb rules.

Results go to results/ next to this script.
"""
import os, sys, json, time, shutil, argparse, itertools, multiprocessing as mp

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, 'build')
RUN_ID = time.strftime('%Y%m%d-%H%M%S')
RES = os.path.join(HERE, 'results', RUN_ID)


PROG = None


def worker_init(q, prog=None):
    global PROG
    PROG = prog
    wid, run = q.get()
    wdir = os.path.join(HERE, 'workers', run, f'w{wid}')
    os.environ['TETRA_MANA_DIR'] = wdir
    sys.path.insert(0, HERE)
    global d, geo
    import driver as d
    import geo
    d.M = wdir


def tick(x):
    """Report a fraction x of one task as finished (for the progress bar)."""
    if PROG is not None:
        with PROG.get_lock():
            PROG.value += x


def unclean(r):
    r = dict(r)
    r['adapt'] = {(k[0], k[1]): v for k, v in r.get('adapt', {}).items()}
    r['magic2'] = {(k[0], k[1]): v for k, v in r.get('magic2', {}).items()}
    r['adapt2'] = {(k[0], k[1], k[2]): v for k, v in r.get('adapt2', {}).items()}
    r.setdefault('thumb', {})
    r.setdefault('chiral', False)
    r.setdefault('magic', {})
    r.setdefault('mswap', {})
    r.setdefault('cswap', {})
    if 'shiftp' not in r:   # T5: Shift-stacked symbols start from the default pairing
        import driver as _d
        r['shiftp'] = dict(_d.DEFAULT_SHIFTP)
    return r


def clean(r):
    return {k: (v if k not in ('adapt', 'magic2', 'adapt2') else {''.join(key): b for key, b in v.items()}) for k, v in r.items()}


def esc(s):
    return ''.join('\\' + c if c in ' ()\\' else c for c in s)


def _improve_once(rows, rules, tag):
    d.write_layout(tag, rows, 0, rules)
    d.set_corpus(d.write_corpus(rules, d.keyinfo(rows), 0))
    o = d.run(f'improve {tag} 2000 {esc(d.pins_for(rules))}')
    lines = o.split('\n')
    try:
        k = max(i for i, l in enumerate(lines) if l.startswith('thumbs:'))
        out = [' '.join(l.split()) for l in lines[k - 3:k]]
    except ValueError:
        return rows
    return out if d.complete(out, rules) else rows


def improve(rows, rules, tag):
    """mana2 hill-climb. With a doubled letter (Tetra thumb letter / second finger key) the text
    mana2 scores depends on the layout (which copy the typist presses depends on the keys around
    it), so mana2 climbs with the text of the starting layout: the result is checked with its own
    text and kept only if it really is better, and the climb is repeated from there (up to 3x)."""
    if not (d.T3 and (d.T3.get('x') or any(d.mirrored(d.T3)) or d.T3.get('dup') or rules.get('cswap'))):   # T7: chiral swaps too
        return _improve_once(rows, rules, tag)
    cur = rows
    cur_sc = d.eval_many([(cur, 0, rules)], tag=tag + 'c')[0]
    for _ in range(3):
        new = _improve_once(cur, rules, tag)
        if new == cur:
            break
        sc = d.eval_many([(new, 0, rules)], tag=tag + 'c')[0]
        if sc <= cur_sc + 1e-9:
            break
        cur, cur_sc = new, sc
    return cur


def stats(tag):
    o = d.run(f'load {tag}')
    out = {}
    for l in o.split('\n'):
        for key, name in (('Same Finger', 'sfb'), ('Unaltable SF', 'usfb'), ('Altable SF', 'asfb'),
                          ('Alt reach SF', 'altreach'), ('Scissor', 'scissor'), ('Stretch', 'stretch'), ('Roll Total', 'roll'),
                          ('Redirect Total', 'redirect'), ('Alternation', 'alt')):
            if l.strip().startswith(key):
                out[name] = l.split()[len(key.split()):][:2]
    return out


GEOPARAMS = {'step': 0.5, 'share': 10.7, 'keys18': True}
CUR_BOARD = None

def setgeom(g):
    geo.STEP = GEOPARAMS['step']; geo.SHARE_MM = GEOPARAMS['share']
    geo.KEYS16 = bool(GEOPARAMS.get('keys16'))
    # Tetra 3-key thumbs: the thumb setup (thumb letter, chiral finger letter, key order) is part
    # of the pattern, as JSON text in g[3]; it must be set before the board (symbols, dead keys)
    d.T3 = json.loads(g[3]) if len(g) > 3 and g[3] else None
    global CUR_BOARD
    CUR_BOARD = (g[0], tuple(g[1]), tuple(g[2]))
    if GEOPARAMS.get('keys18'):
        geo.set_board18(g[0], tuple(g[1]), tuple(g[2]))
    else:
        geo.set_board(g[0], tuple(g[1]), tuple(g[2]))


def row_alt(rows, rules):
    """Share of all letter pairs that are same-finger pairs, split by how they are
    typed: rescued by sharing a TOP-row key, a BOTTOM-row key, or not rescuable."""
    I = d.keyinfo(rows)
    txt = d.transform(rules, I, 0)
    from collections import Counter
    bg = Counter(txt[i:i+2] for i in range(len(txt)-1))
    tot = sum(bg.values()); top = bot = una = rch = 0
    for p, n in bg.items():
        a, b = I.get(p[0]), I.get(p[1])
        if not a or not b or p[0] == p[1] or a['f'] != b['f']:
            continue
        if a['alt'] or b['alt']:
            rowk = [k['r'] for k in (a, b) if k['alt']]
            if 0 in rowk: top += n
            else: bot += n
        elif a.get('reach') or b.get('reach'):
            rch += n
        else:
            una += n
    pct = lambda v: round(100*v/tot, 3)
    return dict(alt_top=pct(top), alt_bottom=pct(bot), reach_over=pct(rch), unaltable=pct(una))


def phase1(task):
    g, seeds, rules, ngen, gp = task
    GEOPARAMS.update(gp)
    os.environ['GOMAXPROCS'] = str(gp.get('gomax', 1))
    rules = unclean(rules)
    setgeom(g)
    seeds = [geo.apply_dead(s) for s in seeds] if GEOPARAMS.get('keys18') else seeds
    seeds = [s for s in seeds if d.complete(s, rules)]   # T7: a layout missing a letter or symbol scores too well (it never types it)
    if not seeds: raise RuntimeError('no complete starting layout for this board')
    best = None
    starts = list(seeds)
    if ngen:
        d.write_layout('p1base', seeds[0], 0, rules)
        d.set_pins(d.pins_for(rules))
        d.set_corpus(d.write_corpus(rules, d.keyinfo(seeds[0]), 0))
        starts += [rw for _, _, rw in d.gen('p1base', ngen) if d.complete(rw, rules)][:3]
    tick(0.3)
    imp = []
    for s in starts:
        imp.append(improve(s, rules, 'p1'))
        tick(0.6 / len(starts))
    scs = d.eval_many([(rw, 0, rules) for rw in imp], tag='p1s')
    best = max((sc_, rw) for sc_, rw in zip(scs, imp) if d.complete(rw, rules))
    out = dict(g=list(g), score=best[0], rows=best[1], rowalt=row_alt(best[1], rules))
    tick(0.1)
    return out


BENCH = {
    'graphite': ["b l d w z ' f o u j", 'n r t s g y h a e i', 'q x m c v k p . - ,'],
    'gallium':  ['b l d c v j f o u ,', 'n r t s g y h a e i', "x q m w z k p ' ; ."],
    'sturdy':   ['v m l c p x f o u j', 's t r d y . n a e i', "k q g w z b h ' ; ,"],
    'canary':   ['w l y p k z x o u ;', 'c r s t b f n e i a', "j v d g q m h ' , ."],
    'trot':     ['q l d w k j f o u .', 'n r t s g y h a e i', "b x m c v z p ' ; ,"],
}


def bench(rules, keys18):
    """Scores of well-known layouts on the current board: plain (Magic only repeats)
    and with this run's magic/adaptive rules."""
    plain = {'magic': {}, 'adapt': {}, 'chiral': False, 'thumb': {}, 'mswap': {}, 'shiftp': dict(d.DEFAULT_SHIFTP)}
    withr = dict(rules, thumb={})
    items = []; names = []
    saved = d.T3
    if saved and (saved.get('x') or saved.get('dup')):
        # rivals keep the same thumb keys (Shift, Magic, Enter, Space) but have no thumb letter
        # or duplicated letter
        d.T3 = dict(saved, x=None, dup=None)
        geo.set_board18(*CUR_BOARD)
    for n, rows in BENCH.items():
        rw = geo.widen(rows) if keys18 else rows
        if n == 'graphite':
            rw = [r.replace('-', '~', 1) if i == 2 else r for i, r in enumerate(rw)]
        if not keys18:
            rw = [' '.join(t if t in ".,';" or t.isalpha() else '~' for t in r.split()) for r in rw]
        if keys18:
            rw = geo.apply_dead(rw)
        items += [(rw, 0, plain), (rw, 0, withr)]; names.append(n)
    try:
        sc = d.eval_many(items, tag='bn')
    finally:
        if d.T3 is not saved:
            d.T3 = saved
            geo.set_board18(*CUR_BOARD)
    return {n: [round(sc[2*i], 2), round(sc[2*i+1], 2)] for i, n in enumerate(names)}


def checkpoint(tid, g, stage, rows, rules, score):
    """Save a running full search's current best, so nothing is lost if stopped."""
    try:
        os.makedirs(os.path.join(RES, 'partial'), exist_ok=True)
        json.dump(dict(g=list(g), share=GEOPARAMS['share'], stage=stage, score=score, rows=rows,
                       rules=clean(rules), time=time.strftime('%H:%M:%S')),
                  open(os.path.join(RES, 'partial', f'{tid}.json'), 'w'), indent=1)
    except Exception:
        pass


RESERVE = float(os.environ.get("TETRA_RESERVE", 35 * 60))   # seconds kept back for polishing and the rule search in a time-boxed search


JOINT_MIN = float(os.environ.get('TETRA_JOINT_MIN', 3 * 3600))   # generation time (s) from which a search also generates WITH rules


def top_distinct(pool, k, have=()):
    """the k best distinct layouts of a generated pool [(score, count, rows)], skipping those in have"""
    seen = set(tuple(r) for r in have); out = []
    for _, _, rw in sorted(pool, key=lambda t: -t[0]):
        if tuple(rw) not in seen and len(out) < k:
            seen.add(tuple(rw)); out.append(rw)
    return out


def rule_search(rows, rules, tid, g, name, rounds, stop_at):
    """polish + Magic / adaptive rule search + pruning, `rounds` times; stops adding rules at stop_at"""
    sc_ = None
    for rnd in range(rounds):
        if stop_at and rnd > 0 and time.time() > stop_at - 60:
            break   # time-boxed: no time left for another round
        rows = improve(rows, rules, 'p2')
        rules, sc_ = d.greedy(rows, 0, rules, d.RULE_THR, maxsteps=12, log=lambda *x: None,
                              progress=lambda rr, ss, rw=rows, rn=rnd: checkpoint(tid, g, f'{name} round {rn + 1}', rw, rr, ss),
                              stop_at=stop_at)
        rules, sc_ = d.prune(rows, 0, rules, log=lambda *x: None)   # drop rules that no longer earn their keep
        rows, rules, sc_ = d.best_shiftp(rows, rules, log=lambda *x: None)   # T5: the best keys for the Shift symbols
        checkpoint(tid, g, f'{name} round {rnd + 1} done', rows, rules, sc_)
    if sc_ is None:
        sc_ = d.eval_rules(rows, 0, rules, tag='p2c')
    return rows, rules, sc_


def phase2(task):
    g, seeds, rules, ngen, gp, tid = task
    GEOPARAMS.update(gp)
    os.environ['GOMAXPROCS'] = str(gp.get('gomax', 1))
    rules = unclean(rules)
    setgeom(g)
    seeds = [geo.apply_dead(s) for s in seeds] if GEOPARAMS.get('keys18') else seeds
    seeds = [s for s in seeds if d.complete(s, rules)]   # T7: a layout missing a letter or symbol scores too well (it never types it)
    if not seeds: raise RuntimeError('no complete starting layout for this board')
    t = time.time()
    cands = []
    for s in seeds[:4]:
        cands.append(improve(s, rules, 'p2'))
        tick(0.05 / 4)
    d.write_layout('p2base', seeds[0], 0, rules)
    d.set_pins(d.pins_for(rules))
    d.set_corpus(d.write_corpus(rules, d.keyinfo(seeds[0]), 0))
    pool_rows = []
    poolJ, rulesJ, rowsJ0 = [], None, None
    deadline = gp.get('deadline')
    reserve = RESERVE
    if deadline:
        # Time-boxed: keep generating 200-layout chunks until only the time for the rest of the
        # search (polish + rule search, RESERVE seconds) is left before the deadline. Every
        # search of a step stops at about the same time, so no worker sits idle at the end.
        # A long search (the deep search) treats the rules as part of the layout: halfway it finds
        # rules for its best layout so far, then generates the rest WITH those rules typed, so
        # letters can be placed around Magic and the swaps. At the end both the plain and the
        # rule-aware best layout get the full rule search; the better one is kept.
        per, made, t0 = 200, 0, time.time()
        joint = deadline - RESERVE - t0 > JOINT_MIN
        if joint:
            reserve = RESERVE * 1.6
        budget = max(60.0, deadline - reserve - t0)
        half = t0 + 0.5 * budget
        while True:
            c0 = time.time()
            got = [t for t in d.gen('p2base', per) if d.complete(t[2], rules)]
            (poolJ if rulesJ is not None else pool_rows).extend(got)
            made += per
            dt = time.time() - c0
            tick(0.55 * dt / budget)
            if joint and rulesJ is None and time.time() > half:
                c1 = cands + top_distinct(pool_rows, 15, cands)
                s1 = d.eval_many([(rw, 0, rules) for rw in c1], tag='p2e')
                best0 = max(zip(s1, c1))[1]
                rowsJ0, rulesJ, _ = rule_search(best0, rules, tid, g, 'halfway rules', 1, deadline - reserve)
                d.write_layout('p2base', rowsJ0, 0, rulesJ)
                d.set_pins(d.pins_for(rulesJ))
                d.set_corpus(d.write_corpus(rulesJ, d.keyinfo(rowsJ0), 0))
            if time.time() + dt + reserve > deadline or made >= ngen:
                break
    else:
        chunks = max(5, ngen // 200) if ngen >= 50 else 1   # about 200 layouts per chunk, so the progress bar moves every few minutes
        for k in range(chunks):
            pool_rows += [t for t in d.gen('p2base', max(1, ngen // chunks)) if d.complete(t[2], rules)]
            tick(0.55 / chunks)
    cands += top_distinct(pool_rows, 15, cands)
    scs = d.eval_many([(rw, 0, rules) for rw in cands], tag='p2e')
    tick(0.1)
    scored = sorted(zip(scs, cands), reverse=True)
    rows = scored[0][1]
    checkpoint(tid, g, 'generated', rows, rules, scored[0][0])
    stop = deadline - 300 if deadline else None   # rule search stops adding rules 5 min early, for pruning and the wrap-up
    path = None
    if rulesJ is not None:
        cj = [rowsJ0] + top_distinct(poolJ, 15, [rowsJ0])
        sj = d.eval_many([(rw, 0, rulesJ) for rw in cj], tag='p2j')
        rowsJ = max(zip(sj, cj))[1]
        mid = time.time() + (stop - time.time()) / 2
        rowsP, rulesP, scP = rule_search(rows, rules, tid, g, 'rules', 2, mid)
        rowsJ2, rulesJ2, scJ2 = rule_search(rowsJ, rulesJ, tid, g, 'rule-aware layout, rules', 1, stop)
        path = dict(plain=round(scP, 3), rule_aware=round(scJ2, 3), layouts_with_rules=len(poolJ), layouts_plain=len(pool_rows))
        rows, rules = (rowsJ2, rulesJ2) if scJ2 > scP else (rowsP, rulesP)
        tick(0.28)
    else:
        rows, rules, _ = rule_search(rows, rules, tid, g, 'rules', 2, stop)
        tick(0.28)
    if os.environ.get('T5_FLIPS') == '1':
        # T5, deep search only: a punctuation key may trade its base and Shift symbols if that pays
        rows, rules, _ = d.best_shiftp(rows, rules, flips=True, tag='p2s', log=lambda *x: None)
    if not d.complete(rows, rules):   # T7: never report a layout with a missing key
        raise RuntimeError(f'incomplete layout: {rows}')
    sc = d.eval_rules(rows, 0, rules, tag='p2f')
    plain_self = d.eval_rules(rows, 0, dict(rules, magic={}, adapt={}, mswap={}, magic2={}, adapt2={}, cswap={}), tag='p2p')
    bn = bench(rules, gp.get('keys18')) if gp.get('bench') else None
    tick(0.02)
    return dict(g=list(g), share=GEOPARAMS['share'], score=sc, rows=rows, rules=clean(rules), stats=stats('p2f'), rowalt=row_alt(rows, rules), plain=plain_self, bench=bn, joint=path, seconds=round(time.time() - t))



def progress_iter(it, total, label, prog=None, every=None):
    """Yield pool results while drawing a progress bar every 5 seconds."""
    import multiprocessing as _mp
    t0 = time.time(); done = 0; base = prog.value if prog is not None else 0.0
    last = [time.time()]
    def bar():
        frac = ((prog.value - base) / total) if prog is not None else done / total
        frac = max(frac, done / total); frac = min(frac, 1.0)
        el = time.time() - t0
        left = f'~{el * (1 - frac) / frac / 60:.0f} min left' if frac > 0.02 else 'estimating time left...'
        n = int(frac * 30)
        sys.stdout.write(f'\r  {label} [{"#" * n}{"-" * (30 - n)}] {100 * frac:3.0f}%  {done}/{total} done  {el / 60:.0f} min elapsed  {left}   ')
        sys.stdout.flush()
    while done < total:
        try:
            r = it.next(timeout=5)
        except _mp.TimeoutError:
            bar()
            if every and time.time() - last[0] > 60:
                last[0] = time.time(); every()
            continue
        done += 1; bar(); sys.stdout.write('\n')
        yield r


def t3_label(cfg):
    """Readable thumb setup, e.g. 'thumb letter e (other hand) | L thumb: enter space e | R thumb: e magic shift'."""
    c = json.loads(cfg) if isinstance(cfg, str) else cfg
    x, dup, mode = c.get('x'), c.get('dup'), c.get('mode', 'opp')
    how = 'copy on the other hand' if mode == 'opp' else 'copy on the same hand'
    xa, xb, xf = (c.get('xa', True), c.get('xb', True), c.get('xf', False)) if x else (False, False, False)
    parts = []
    if not x:
        parts.append('no thumb letter')
    elif xf:
        parts.append(f"{x} keeps its finger key, plus an {x} on the {'Shift' if xa else 'Space'} thumb")
    elif xa and xb:
        parts.append(f'thumb letter {x} on both thumbs')
    else:
        parts.append(f"thumb letter {x} on the {'Shift' if xa else 'Space'} thumb only")
    if dup:
        parts.append(f'second {dup} key on the other hand')
    txt = ', '.join(parts) + (f' ({how} when free)' if ((x and xa + xb + xf >= 2) or dup) else '')
    nm = {'shift': 'Shift', 'magic': 'Magic', 'enter': 'Enter', 'space': 'Space', 'x': x or '-'}
    a = c.get('aside', 1)
    A = [(nm[k] if k != 'x' or xa else '-') for k in c.get('A', [])]   # a thumb without the letter shows '-'
    B = [(nm[k] if k != 'x' or xb else '-') for k in c.get('B', [])]
    L, R = (A, B) if a == 0 else (B, A)
    # left thumb keys run outer -> inner, right thumb keys inner -> outer; middle = resting key
    return txt + f' | L thumb (outer-mid-inner): {" ".join(L)} | R thumb (inner-mid-outer): {" ".join(R)}'


def label(g):
    """Readable board name, e.g. 'top 1/2 key toward pinky | bottom 1/4 key toward index'."""
    names = ['Ph','P','R','M','I','A'] if len(g[1]) == 6 else 'PRMIA'
    step = GEOPARAMS['step']
    frac = {0.25: '1/4', 0.5: '1/2', 0.75: '3/4', 1.0: '1'}
    def row(o):
        if len(set(o)) == 1:
            v = o[0] * step
            if v == 0:
                return 'straight'
            return f"{frac.get(abs(v), f'{abs(v):g}')} key toward {'pinky' if v < 0 else 'index'}"
        return 'per key [' + ' '.join(f"{n}{17*step*v:+.1f}mm" for n, v in zip(names, o)) + ']'
    cs = 'golden column stagger' if g[0] == 'golden' else 'flat home row'
    shared = 'alt cost scales with reach distance'
    keys = '5 keys per row, 1 thumb key' if GEOPARAMS.get('keys16') else ('18 keys' if len(g[1]) == 6 else '15 keys')
    if len(g) > 3 and g[3]:
        import geo as _g
        keys = ('5 keys per row + pinky alt key' if _g.PINKY_ALT else '5 keys per row') + ', 3 thumb keys: ' + t3_label(g[3])
    if len(g[1]) == 12:
        L, R = (g[1][:6], g[2][:6]), (g[1][6:], g[2][6:])
        if L == R:
            return f'TOP {row(L[0])} | BOTTOM {row(L[1])} | {cs}, {keys}, {shared}'
        return (f'LEFT HAND top {row(L[0])}, bottom {row(L[1])} | RIGHT HAND top {row(R[0])}, '
                f'bottom {row(R[1])} | {cs}, {keys}, {shared}')
    return f'TOP {row(g[1])} | BOTTOM {row(g[2])} | {cs}, {keys}, {shared}'



ARRANGEMENTS = {   # where the copies of a thumb letter are: (thumb A = Shift/Magic, thumb B = Enter/Space, its finger key)
    'both': (True, True, False), 'A': (True, False, False), 'B': (False, True, False),
    'fA': (True, False, True), 'fB': (False, True, True)}


def t3_default(x, dup, mode, arr='both'):
    """A thumb setup with the starting key order: the busiest key of each thumb on its middle
    (resting) key: the thumb letter (or Magic) and Space. The order is searched later."""
    xa, xb, xf = ARRANGEMENTS[arr] if x else (False, False, False)
    two = (x and (xa + xb + xf) >= 2) or dup     # the copy rule only matters with two copies
    A = ['shift', 'x', 'magic'] if (x and xa) else ['shift', 'magic', 'x']
    c = dict(x=x, dup=dup, mode=mode if two else 'opp', A=A, B=['enter', 'space', 'x'], aside=1)
    if x and arr != 'both':
        c.update(xa=xa, xb=xb, xf=xf)
    return json.dumps(c, sort_keys=True)


def t3_configs(a):
    """The thumb setups to try: --configs, or every thumb letter x duplicated letter x copy rule."""
    if a.configs:
        src = open(a.configs).read() if os.path.exists(a.configs) else a.configs
        return [json.dumps(json.loads(c) if isinstance(c, str) else c, sort_keys=True) for c in json.loads(src)]
    L = lambda v: [None if t.strip() in ('', 'none') else t.strip() for t in v.split(',')]
    out = []
    for x in L(a.thumb_letters):
        for dup in L(a.dup_letters):
            if x and dup == x:
                continue
            for mode in (a.modes.split(',') if (x or dup) else ['opp']):
                c = t3_default(x, dup, mode.strip())
                if c not in out:
                    out.append(c)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--workers', type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument('--seeds', type=int, default=8)
    ap.add_argument('--top', type=int, default=None, help='patterns that get the full phase 2 search (default 6; all with --patterns; 0 = quick screen only)')
    ap.add_argument('--gen', type=int, default=500)
    ap.add_argument('--deadline', type=float, default=0, help='time-box: generate until this Unix time minus the time the rest of the search needs (--gen becomes a cap)')
    ap.add_argument('--p1gen', type=int, default=40, help='random-start layouts per pattern in phase 1')
    ap.add_argument('--repeats', type=int, default=2, help='independent phase 2 runs per pattern (noise check)')
    ap.add_argument('--step', type=float, default=0.5, help='row-stagger step as a fraction of a key (0.5 = half key, 0.25 = quarter key)')
    ap.add_argument('--share-mm', type=float, default=10.7, help='a top/bottom key is shared with a neighbouring finger when it sits this close (mm) to that finger column')
    ap.add_argument('--corpus', default='monkeyracer', help='text file name in ~/Downloads/mana2/data/corpus_raw')
    ap.add_argument('--weights', default='', help='weights file to use instead of the default (path)')
    ap.add_argument('--uniform', action='store_true', help='whole-row shifts only: top and bottom each 0, 1/4 or 1/2 key toward pinky or index (25 pairs, flat board); every pair gets the full search')
    ap.add_argument('--keys16', action='store_true', help='Tetra board: 5 keys per row (outer pinky column removed, except its home key, the pinky alt key, unless TETRA_PINKY_ALT=0); base symbols . , \' - and, with the pinky alt key, " ?')
    ap.add_argument('--keys15', action='store_true', help='old 15-key board (no extra pinky / alt-column keys)')
    ap.add_argument('--patterns', default='', help='JSON list of [colstag, top, bottom] boards to search (skips the pattern grid)')
    ap.add_argument('--bench', action='store_true', help='also score Graphite, Sturdy, Gallium, Canary and Trot on each finished board')
    ap.add_argument('--pinky-only', action='store_true', help='with --uniform: only straight, 1/4, 1/2, 3/4 key toward the pinky (16 pairs)')
    ap.add_argument('--inherit-rules', action='store_true', help='start from the old Magic/adaptive rules in seeds.json (default: start with none)')
    ap.add_argument('--symmetric', action='store_true', help='only patterns where top == bottom (21)')
    ap.add_argument('--limit', type=int, default=0, help='testing: only the first N patterns')
    ap.add_argument('--t3', action='store_true', help='Tetra 3-key thumbs: Shift + Magic (+ an optional thumb letter) on one thumb, Enter + Space (+ the same letter) on the other; capitals (Shift) and line breaks (Enter) are typed and scored')
    ap.add_argument('--configs', default='', help='with --t3: JSON list (or file) of thumb setups, each tried on every board')
    ap.add_argument('--thumb-letters', default='none', help='with --t3: comma list of thumb letters to try, none = no thumb letter')
    ap.add_argument('--dup-letters', default='none', help='with --t3: comma list of letters to try with a second key on the other hand, none = no second key')
    ap.add_argument('--modes', default='opp', help='with --t3: which copy a typist takes when nothing else decides: opp (the hand not used last), same, or both: opp,same')
    ap.add_argument('--out', default='', help='name of the results folder (default: the start date-time)')
    a = ap.parse_args()
    global RES
    if a.out:
        RES = os.path.join(HERE, 'results', a.out)
    top_given = a.top is not None
    if not top_given:
        a.top = 6

    os.makedirs(RES, exist_ok=True)
    seedsfile = json.load(open(os.path.join(HERE, 'seeds.json')))
    rules = seedsfile['rules']
    seeds = seedsfile['seeds'][:a.seeds]

    # worker dirs: a copy of the built mana2 each (own config, corpora, layouts)
    wroot = os.path.join(HERE, 'workers', RUN_ID)
    for i in range(a.workers):
        w = os.path.join(wroot, f'w{i}')
        os.makedirs(os.path.join(w, 'data', 'layouts'))
        os.makedirs(os.path.join(w, 'data', 'corpus_raw'))
        for f in ('tetra_mana', 'config.jsonc', 'weights.toml'):
            shutil.copy(os.path.join(BUILD, f), w)
        if a.weights:
            shutil.copy(os.path.expanduser(a.weights), os.path.join(w, 'weights.toml'))
        shutil.copy(os.path.join(BUILD, 'data', 'corpus_raw', a.corpus), os.path.join(w, 'data', 'corpus_raw'))
    os.environ['TETRA_CORPUS'] = a.corpus

    sys.path.insert(0, HERE)
    import geo as g0
    ncpu = os.cpu_count() or 2
    gp = {'step': a.step, 'share': a.share_mm, 'gomax': max(1, ncpu // a.workers), 'keys18': not a.keys15, 'keys16': a.keys16, 'bench': a.bench, 'deadline': a.deadline}
    import driver as d0
    # magic outputs only on letters that almost never double in THIS text
    rules['magic'] = {k: v for k, v in rules.get('magic', {}).items() if k in d0.LOWDBL}
    rules['thumb'] = {}
    if not a.inherit_rules:
        # Magic and adaptive rules only make sense for the layout they were built for:
        # every search starts with none (Magic = repeat) and earns its own, up to the caps
        rules['magic'] = {}; rules['adapt'] = {}; rules['mswap'] = {}
    if not a.t3:
        seeds = [s for s in seeds if d0.complete(s, {'thumb': {}})]
    else:
        # a seed made for another thumb setup may lack a letter or have an extra one: the board
        # set-up for each task fills / clears it (geo.apply_dead)
        seeds = [s for s in seeds if len(s) == 3 and all(len(r.split()) in (10, 12) for r in s)]   # T7: 12 = with the pinky alt keys
    # well-known layouts as extra starting points
    for name in ('graphite', 'gallium', 'sturdy', 'canary'):
        rw = [' '.join(t if (t.isalpha() or t in ".,';") else '~' for t in r.split()) for r in BENCH[name]]
        have = set(' '.join(rw).split())
        missing = [c for c in ".,';" if c not in have]
        rw = [' '.join((missing.pop(0) if (t == '~' and missing) else t) for t in r.split()) for r in rw]
        if d0.complete(rw, {'thumb': {}}):
            seeds.append(rw)
    if gp['keys18']:
        seeds = [s if len(s[0].split()) == 12 else g0.widen(s) for s in seeds]
    print(f'{len(seeds)} valid seed layouts; magic rules kept: {rules["magic"]}', flush=True)
    GEOPARAMS.update(gp)
    g0.STEP = a.step; g0.SHARE_MM = a.share_mm
    n = 6 if gp['keys18'] else 5
    fits = (lambda cs, t, b: g0.board18(cs, t, b)) if gp['keys18'] else (lambda cs, t, b: g0.board(cs, t, b))
    if a.patterns:
        src = open(a.patterns).read() if os.path.exists(a.patterns) else a.patterns
        pats = [(p[0], tuple(p[1]), tuple(p[2])) + ((p[3],) if len(p) > 3 and p[3] else ()) for p in json.loads(src)]
    elif a.uniform:
        g0.STEP = 0.25
        a.step = 0.25; gp['step'] = 0.25; GEOPARAMS['step'] = 0.25
        lv = (-2, -1, 0) if a.pinky_only else (-2, -1, 0, 1, 2)   # a 3/4 shift equals a 1/4 shift the other way (the pushed-out key moves to the other end), so it is left out
        pats = [('flat', (t,)*n, (b,)*n) for t in lv for b in lv if fits('flat', (t,)*n, (b,)*n) is not None]
    else:
        pats = g0.all_boards18() if gp['keys18'] else g0.all_boards()
    if a.t3:
        cfgs = t3_configs(a)
        if any(len(p) < 4 for p in pats):
            print(f'{len(cfgs)} thumb setups: ' + '; '.join(t3_label(c).split(' | ')[0] for c in cfgs), flush=True)
        pats = [p if len(p) > 3 else tuple(p) + (c,) for p in pats for c in ([None] if len(p) > 3 else cfgs)]
        pats = [p for p in pats if p[-1] is not None]
    if a.symmetric:
        pats = [p for p in pats if p[1] == p[2]]
    if a.limit:
        pats = pats[:a.limit]
    if a.patterns and not top_given:
        a.top = len(pats)   # every given pattern gets the full search

    def write_summary(p1, p2, status):
        p2 = sorted(p2, key=lambda x: -x['score'])
        with open(os.path.join(RES, 'summary.txt'), 'w') as f:
            f.write('Key: P R M I A = pinky ring middle index alt-index columns; numbers = sideways offset in mm\n')
            f.write(f'(- toward the pinky, + toward the index). Step {a.step} key, shared when within {a.share_mm} mm of a neighbouring finger.\n')
            f.write('rowalt = % of all letter pairs that are same-finger pairs rescued by an alt finger within 10.7 mm on a TOP key or a BOTTOM key, by a longer reach (up to one key width), or not rescuable. The score charges alt presses by how far the alt finger reaches.\n')
            f.write(f'STATUS: {status}\n')
            pdir = os.path.join(RES, 'partial')
            if os.path.isdir(pdir) and status != 'finished':
                parts = []
                for fn in os.listdir(pdir):
                    try:
                        parts.append(json.load(open(os.path.join(pdir, fn))))
                    except Exception:
                        pass
                done_ids = {json.dumps(r['g']) for r in p2}
                if parts:
                    f.write('\nIN PROGRESS (current best inside each running full search):\n')
                    for q in sorted(parts, key=lambda q: -(q['score'] if q['score'] is not None else -1e9)):
                        sc_txt = f"{q['score']:8.2f}" if q['score'] is not None else '     ...'
                        f.write(f"  {sc_txt}  [{q['stage']} @ {q['time']}]  {label(q['g'])}\n            {q['rows']}\n")
            f.write('Higher score is better.\n\nPHASE 2 (full search; each pattern run more than once, spread = noise)\n')
            groups = {}
            for r in p2:
                groups.setdefault(json.dumps(r['g']), []).append(r['score'])
            for k, v in sorted(groups.items(), key=lambda kv: -max(kv[1])):
                f.write(f'  best {max(v):8.2f}  spread {max(v) - min(v):5.2f}  {label(json.loads(k))}\n')
            if a.uniform:
                names = {-3: '3/4 pinky', -2: '1/2 pinky', -1: '1/4 pinky', 0: 'straight', 1: '1/4 index', 2: '1/2 index', 3: '3/4 index'}
                best = {}
                for r in p2:
                    k = (r['g'][1][0], r['g'][2][0])
                    best[k] = max(best.get(k, -1e9), r['score'])
                f.write('\nTOP row (down) x BOTTOM row (across), best score of each pair:\n')
                LV = (0, -1, -2) if a.pinky_only else (-2, -1, 0, 1, 2)
                f.write(' ' * 12 + ''.join(f'{names[b]:>11s}' for b in LV) + '\n')
                for t in LV:
                    f.write(f'{names[t]:>11s} ' + ''.join(f'{best[(t, b)]:11.2f}' if (t, b) in best else f'{"-":>11s}' for b in LV) + '\n')
            if a.t3:
                f.write('\nTHUMB SETUPS, best quick score on any board (phase 1), then best full score (phase 2):\n')
                b1, b2 = {}, {}
                for r in p1:
                    k = r['g'][3] if len(r['g']) > 3 else ''
                    b1[k] = max(b1.get(k, -1e9), r['score'])
                for r in p2:
                    k = r['g'][3] if len(r['g']) > 3 else ''
                    b2[k] = max(b2.get(k, -1e9), r['score'])
                for k, v in sorted(b1.items(), key=lambda kv: -kv[1]):
                    f.write(f'  {v:8.2f}  {b2[k]:8.2f}  ' if k in b2 else f'  {v:8.2f}         -  ')
                    f.write((t3_label(k) if k else '-') + '\n')
            f.write('\nPHASE 2 details\n')
            for r in p2:
                f.write(f'{r["score"]:8.2f}  {label(r["g"])}\n          without magic/adaptive: {r.get("plain")}   benchmarks [plain, with our rules]: {r.get("bench")}\n          {r["rowalt"]}\n          {r["rows"]}\n          {r["stats"]}\n          {r["rules"]}\n')
                if r.get('joint'):
                    f.write(f'          layout + rules together: {r["joint"]}\n')
            f.write('\nTOP ROW vs BOTTOM ROW (phase 1): best score for each top-row pattern over all bottoms, and vice versa\n')
            for part, idx in (('TOP', 1), ('BOTTOM', 2)):
                best = {}
                for r in p1:
                    k = json.dumps(r['g'][0:1] + [r['g'][idx]])
                    if k not in best or r['score'] > best[k]['score']:
                        best[k] = r
                f.write(f'  {part} row patterns, best first:\n')
                for k, r in sorted(best.items(), key=lambda kv: -kv[1]['score'])[:15]:
                    cs, o = json.loads(k)
                    f.write(f'    {r["score"]:8.2f}  {cs:7s} {" ".join(f"{17*a.step*v:+5.1f}" for v in o)}   rescued top/bottom {r["rowalt"]["alt_top"]}%/{r["rowalt"]["alt_bottom"]}%\n')
            f.write('\nPHASE 1 (all patterns, quick score)\n')
            for r in p1:
                f.write(f'{r["score"]:8.2f}  {label(r["g"])}   {r["rowalt"]}\n')

    q = mp.Queue()
    for i in range(a.workers):
        q.put((i, RUN_ID))
    prog = mp.Value('d', 0.0)
    pool = mp.Pool(a.workers, initializer=worker_init, initargs=(q, prog))

    t0 = time.time()
    print(f'Phase 1: {len(pats)} stagger patterns x {len(seeds)} seeds on {a.workers} workers', flush=True)
    p1 = []
    for i, r in enumerate(progress_iter(pool.imap_unordered(phase1, [(p, seeds, rules, a.p1gen, gp) for p in pats]), len(pats), 'phase 1', prog)):
        p1.append(r)
        print(f'  {r["score"]:.2f}  {label(r["g"])}   (quick score)', flush=True)
        if (i + 1) % 5 == 0 or i + 1 == len(pats):
            json.dump(sorted(p1, key=lambda x: -x['score']), open(os.path.join(RES, 'phase1.json'), 'w'), indent=1)
            write_summary(sorted(p1, key=lambda x: -x['score']), [], f'phase 1 running, {i + 1}/{len(pats)} boards done')
    p1.sort(key=lambda x: -x['score'])
    if a.top <= 0:
        write_summary(p1, [], 'finished (quick screen only)')
        shutil.rmtree(wroot, ignore_errors=True)
        print(f'Done in {(time.time() - t0) / 60:.0f} min. Results in {RES}', flush=True)
        return

    print(f'Phase 2: full search on the best {a.top} boards, {a.repeats}x each', flush=True)
    chosen = p1[:a.top]
    if a.t3 and a.top > 1:
        # keep the best board without a thumb letter or second key in the full search, as the
        # reference the thumb options are measured against (it takes the last place if needed)
        plain_cfg = lambda r: len(r['g']) > 3 and r['g'][3] and not json.loads(r['g'][3]).get('x') and not json.loads(r['g'][3]).get('dup')
        if not any(plain_cfg(r) for r in chosen):
            ref = [r for r in p1 if plain_cfg(r)]
            if ref:
                chosen = chosen[:a.top - 1] + ref[:1]
    gold = [r for r in p1 if r['g'][0] == 'golden']
    if gold and gold[0] not in chosen:
        chosen.append(gold[0])
    gp2 = dict(gp, gomax=max(1, (os.cpu_count() or 2) // max(1, min(a.workers, len(chosen) * a.repeats))))
    tasks = []
    for r in chosen:
        sd = [r['rows']] + [s for s in seeds if s != r['rows']]
        for _ in range(a.repeats):
            tasks.append((tuple(r['g']), sd, rules, a.gen, gp2, len(tasks)))
    p2 = []
    for r in progress_iter(pool.imap_unordered(phase2, tasks), len(tasks), 'phase 2', prog,
                           every=lambda: write_summary(p1, p2, f'phase 2 running, {len(p2)}/{len(tasks)} full searches done')):
        p2.append(r)
        print(f'  {r["score"]:.2f}  {label(r["g"])}', flush=True)
        json.dump(sorted(p2, key=lambda x: -x['score']), open(os.path.join(RES, 'phase2.json'), 'w'), indent=1)
        write_summary(p1, p2, f'phase 2 running, {len(p2)}/{len(tasks)} full searches done')
    p2.sort(key=lambda x: -x['score'])

    write_summary(p1, p2, 'finished')
    shutil.rmtree(wroot, ignore_errors=True)
    print(f'Done in {(time.time() - t0) / 60:.0f} min. Results in {RES}', flush=True)


if __name__ == '__main__':
    main()
