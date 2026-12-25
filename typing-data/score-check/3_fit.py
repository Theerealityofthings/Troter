"""Step 3. How much real time goes with one point of the score?

    CHECK_OUT=out python3 3_fit.py        (about 35 seconds; needs numpy)

The same word, typed by different people on different layouts:  time per letter = word + person + b x (what the score charges).
b = 1: a point costs exactly the time it stands for (0.04% of typing time). b = 0: the score charges for something that takes no time.
The +- leaves out one layout at a time (jackknife)."""
import collections, json, os
import numpy as np
PARTS = ['Rolls', 'One key between', 'Redirects', 'Same finger', 'Scissors and stretches', 'Key places']

def table(R, C, keep, people):
    seen = collections.defaultdict(list); rows = []
    for i, x in enumerate(R):
        if keep(x):
            for w in C[i]['cost']: seen[w].append(i)
    for w, I in seen.items():
        if not 3 <= len(w) <= 10 or len(I) < people or len({R[i]['layout'] for i in I}) < 3: continue
        for i in I: n, _, median = R[i]['words'][w]; L = len(w) - 1; rows.append((w, i, median / L / R[i]['mean'], float(min(n, 60)), {k: v / L for k, v in C[i]['cost'][w].items()}))
    return rows

def center(M, groups, w, rounds=60):
    """take the word's and the person's own average out of every column"""
    M = M.copy(); sums = [np.bincount(g, w) for g in groups]
    for _ in range(rounds):
        for g, s in zip(groups, sums):
            for j in range(M.shape[1]): M[:, j] -= (np.bincount(g, w * M[:, j]) / s)[g]
    return M

def fit(rows, cols):
    number = lambda k: np.unique([str(r[k]) for r in rows], return_inverse=True)[1]
    w = np.array([r[3] for r in rows]); X = np.array([[r[2]] + [-.04 * sum(r[4].get(k, 0) for k in c) for c in cols] for r in rows])
    M = center(X, [number(0), number(1)], w); A = M[:, 1:]; return np.linalg.solve(A.T @ (A * w[:, None]), A.T @ (M[:, 0] * w))

def jackknife(R, rows, cols):
    names = sorted({R[r[1]]['layout'] for r in rows}); n = len(names); J = np.array([fit([r for r in rows if R[r[1]]['layout'] != l], cols) for l in names])
    return fit(rows, cols), np.sqrt((n - 1) / n * ((J - J.mean(0)) ** 2).sum(0))

if __name__ == '__main__':
    O = os.environ.get('CHECK_OUT', '.'); R = json.load(open(O + '/words.json')); C = json.load(open(O + '/costs.json')); fast = lambda x: x['wpm'] >= 75
    groups = (('Everyone', fast, 6), ('Fingers known for sure', lambda x: fast(x) and x['alts'] in ('none', 'layout'), 5), ('Without QWERTY', lambda x: fast(x) and 'werty' not in x['layout'].lower(), 5),
              ('140 wpm and up', lambda x: x['wpm'] >= 140, 4), ('100 to 139 wpm', lambda x: 100 <= x['wpm'] < 140, 4))
    for name, keep, people in groups:
        rows = table(R, C, keep, people); (a,), (ae,) = jackknife(R, rows, [PARTS + ['Same key']]); b, be = jackknife(R, rows, [[u] for u in PARTS]); who = {r[1] for r in rows}
        print(f"{name}: {len(who)} typist and layout combinations, {len({R[i]['layout'] for i in who})} layouts, {len({r[0] for r in rows})} words\n  the whole score {a:.2f} +- {ae:.2f}")
        for u, x, e in zip(PARTS, b, be): print(f'  {u:24s} {x:5.2f} +- {e:.2f}')
