#!/usr/bin/env python3
"""Thumb-setup lists for the stages of tetra_t3.sh (Tetra 3-key thumbs).

    python3 t3_plan.py singles OUT.json
        every single option: no thumb letter; a thumb letter (each copy rule); a second key for
        a finger letter on the other hand (each copy rule)
    python3 t3_plan.py combos OUT.json RESULTS_DIR
        thumb letter AND second finger key together: the 3 best thumb letters x the 3 best
        second keys of the screen in RESULTS_DIR (each with both copy rules); none when no
        second keys are tried

ONE KEY PER LETTER (default since 20 Dec, 17:15): a thumb letter moves from its finger key to ONE
thumb (the Shift thumb or the Space thumb), and no letter gets a second key. The old options come
back with T3_ARRANGEMENTS=both,A,B,fA,fB T3_DUP_LETTERS=e,t,a,o,i,n,s,h,r,l,d,c,u,y T3_MODES=opp,same
    python3 t3_plan.py top OUT.json N RESULTS_DIR [RESULTS_DIR ...]
        the N best setups of the screens (plus "no thumb letter", always kept as the reference)
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

THUMB_LETTERS = [v for v in os.environ.get('T3_THUMB_LETTERS', 'e,t,a,o,i,n,s,h,r').split(',') if v]
# one key per letter: no second keys (set T3_DUP_LETTERS to try them)
DUP_LETTERS = [v for v in os.environ.get('T3_DUP_LETTERS', '').split(',') if v]
MODES = [v for v in os.environ.get('T3_MODES', 'opp').split(',') if v]


ARRANGEMENTS = {   # copies of a thumb letter: (on the Shift/Magic thumb, on the Enter/Space thumb, keeps its finger key)
    'both': (True, True, False), 'A': (True, False, False), 'B': (False, True, False),
    'fA': (True, False, True), 'fB': (False, True, True)}
# one key per letter: a thumb letter sits on ONE thumb only and leaves its finger key ('A' = the
# Shift thumb, 'B' = the Space thumb); set T3_ARRANGEMENTS to try the two-key ones too
ARRS = [v for v in os.environ.get('T3_ARRANGEMENTS', 'A,B').split(',') if v]


def default(x, dup, mode, arr='both'):
    # same as search_all.t3_default (kept here so this script needs nothing else)
    xa, xb, xf = ARRANGEMENTS[arr] if x else (False, False, False)
    two = (x and (xa + xb + xf) >= 2) or dup
    A = ['shift', 'x', 'magic'] if (x and xa) else ['shift', 'magic', 'x']
    c = dict(x=x, dup=dup, mode=mode if two else 'opp', A=A, B=['enter', 'space', 'x'], aside=1)
    if x and arr != 'both':
        c.update(xa=xa, xb=xb, xf=xf)
    return json.dumps(c, sort_keys=True)


def arr_of(j):
    return (j.get('xa', True), j.get('xb', True), j.get('xf', False)) if j.get('x') else None


def screen(dirs):
    """best quick score of every thumb setup in the phase1.json files of the given result folders"""
    best = {}
    for dr in dirs:
        f = os.path.join(dr, 'phase1.json')
        if not os.path.exists(f):
            print(f'  (no screen results in {dr})')
            continue
        for r in json.load(open(f)):
            g = r['g']
            if len(g) < 4 or not g[3]:
                continue
            if g[3] not in best or r['score'] > best[g[3]]:
                best[g[3]] = r['score']
    return best


def main():
    cmd, out = sys.argv[1], sys.argv[2]
    if cmd == 'singles':
        cf = [default(None, None, 'opp')]
        for x in THUMB_LETTERS:
            for arr in ARRS:
                for m in MODES:
                    c = default(x, None, m, arr)
                    if c not in cf:
                        cf.append(c)     # (one copy only: the copy rule doesn't matter, one entry)
        cf += [default(None, u, m) for u in DUP_LETTERS for m in MODES]
    elif cmd == 'combos':
        best = screen(sys.argv[3:])
        xs, us = {}, {}
        for c, sc in best.items():
            j = json.loads(c)
            if j.get('x') and not j.get('dup'):
                if j['x'] not in xs or sc > xs[j['x']][0]:
                    xs[j['x']] = (sc, j)          # each thumb letter in its best arrangement
            if j.get('dup') and not j.get('x'):
                us[j['dup']] = max(us.get(j['dup'], -1e9), sc)
        tx = [v[1] for _, v in sorted(xs.items(), key=lambda kv: -kv[1][0])[:3]]
        tu = [k for k, _ in sorted(us.items(), key=lambda kv: -kv[1])[:3]]
        if not DUP_LETTERS:
            tu = []          # one key per letter: no second keys, so nothing to combine
        cf = []
        for j in tx:
            for u in tu:
                if u == j['x'] or (j.get('xf') and u == j['x']):
                    continue
                for m in MODES:
                    c = json.dumps(dict(j, dup=u, mode=m), sort_keys=True)
                    if c not in cf:
                        cf.append(c)
        print(f"  combos of thumb letters {[(j['x'], 'finger+Shift thumb' if j.get('xf') and j.get('xa') else 'finger+Space thumb' if j.get('xf') else 'Shift thumb' if not j.get('xb', True) else 'Space thumb' if not j.get('xa', True) else 'both thumbs') for j in tx]} and second keys {tu}")
    elif cmd == 'top':
        n = int(sys.argv[3])
        best = screen(sys.argv[4:])
        ranked = sorted(best.items(), key=lambda kv: -kv[1])
        # one copy rule per letter choice (the better one in the screen), so the full search
        # spends its time on different thumb letters / second keys
        cf, seen = [], set()
        for c, _ in ranked:
            j = json.loads(c)
            k = (j.get('x'), arr_of(j), j.get('dup'))
            if k in seen:
                continue
            seen.add(k)
            if len(cf) < n:
                cf.append(c)
        none = default(None, None, 'opp')
        if none not in cf:
            cf.append(none)
        for c, sc in ranked[:n + 3]:
            j = json.loads(c)
            a = arr_of(j)
            where = '-' if not a else ('finger+Shift thumb' if a[2] and a[0] else 'finger+Space thumb' if a[2] else 'both thumbs' if a[0] and a[1] else 'Shift thumb' if a[0] else 'Space thumb')
            print(f"  {sc:8.2f}  thumb letter {j.get('x') or '-'} ({where})  second key {j.get('dup') or '-'}  copy rule {j.get('mode')}" + ('   <- kept' if c in cf else ''))
    else:
        raise SystemExit(__doc__)
    json.dump(cf, open(out, 'w'), indent=0)
    print(f'  {len(cf)} thumb setups -> {out}')


if __name__ == '__main__':
    main()
