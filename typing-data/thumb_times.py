#!/usr/bin/env python3
"""What fingers and thumbs of one hand cost next to Space (search version T22), from TypeGG's typists.

    python3 extract_typegg.py FOLDER_WITH_THE_GZ_FILES/ OUT all        (once: makes OUT/*.npz and OUT/*.json)
    python3 thumb_times.py OUT

Some typists press Space with the left thumb and some with the right. So the same letters next to Space can be compared: on the
thumb's hand and on the other. The effects of the typist (with the layout) and of the two letters are taken out, every person counts
equally, and the range is a 95% bootstrap over people. Effects are in % of a typist's middle key time; below 0 is faster.
"""
import glob, os, sys
import numpy as np, pandas as pd
import lib
lib.W = os.path.abspath(sys.argv[1]); CELL = ['p', 'g', 'k', 't', 'f1', 'f0', 'r1', 'r0']
R = {'in': [], 'out': [], 'after': []}
for path in sorted(glob.glob(lib.W + '/*.npz')):
    n = os.path.basename(path)[:-4]; a, j = lib.load(n); names, gi, _, _ = lib.groups(n, a, j); ok, sh, adj = lib.flags(a)
    G = gi[a['race']]; ch = a['ch'].astype(int); f = a['fin'].astype(int); r = a['row'].astype(int); dt = a['dt'].astype(float)
    low = (ch >= 97) & (ch <= 122) & (f != 4) & (f != 5); sp = (ch == 32) & ((f == 4) | (f == 5)); base = adj & (G >= 0)
    for k, nm in enumerate(names):
        m = base & (G == k)
        if m.sum() < 4000: continue
        y = np.log(np.clip(dt / np.median(dt[m]), .1, 8))
        def add(what, i, th, now, before):      # th: the Space press, now and before: the two letters
            R[what].append(pd.DataFrame(dict(p=n, g=f'{n}|{nm}', k=ch[before] * 200 + ch[now], y=y[i], t=f[th], f1=f[now], f0=f[before], r1=r[now], r0=r[before])).groupby(CELL).agg(y=('y', 'mean'), n=('y', 'size')).reset_index())
        i = np.where(m & sp)[0]; i = i[i > 1]; i = i[low[i - 1] & low[i - 2] & adj[i - 1]]; add('in', i, i, i - 1, i - 2)             # x y SPACE
        i = np.where(m & low)[0]; i = i[i > 2]; q = i[sp[i - 1] & low[i - 2] & adj[i - 1]]; add('out', q, q - 1, q, q - 2)           # x SPACE Y
        q = i[low[i - 1] & sp[i - 2] & adj[i - 1]]; add('after', q, q - 2, q, q - 1)                                                 # SPACE x Y
D = {k: pd.concat(v, ignore_index=True) for k, v in R.items()}
def fit(d, F, B=300):
    X = np.column_stack([f(d).astype(float) for f in F.values()]); w = np.minimum(d.n.values, 300).astype(float); w /= pd.Series(w).groupby(d.p.values).transform('sum').values
    g, k, p = (pd.factorize(d[c])[0] for c in 'gkp'); nf, ng, nk, P = X.shape[1], g.max() + 1, k.max() + 1, p.max() + 1; Z = np.zeros((len(d), nf + ng + nk)); q = np.arange(len(d)); Z[:, :nf] = X; Z[q, nf + g] = 1; Z[q, nf + ng + k] = 1; y = d.y.values
    A = []; b = []
    for i in range(P): m = p == i; W = Z[m] * w[m, None]; A.append(W.T @ Z[m]); b.append(W.T @ y[m])
    A, b = np.array(A), np.array(b); ridge = np.diag([1e-7] * nf + [1e-6] * ng + [1e-4] * nk); sol = lambda c: np.linalg.solve(np.tensordot(c, A, 1) + ridge, c @ b)[:nf]; pc = lambda v: 100 * (np.exp(v) - 1)
    e = pc(sol(np.ones(P))); rng = np.random.default_rng(0); lo, hi = np.percentile([pc(sol(np.bincount(rng.integers(0, P, P), minlength=P).astype(float))) for _ in range(B)], [2.5, 97.5], axis=0)
    for n, x, l, u in zip(F, e, lo, hi): print(f'  {n:50s}{x:7.1f}  ({l:.1f} to {u:.1f})')
left = lambda f: f < 5; mir = lambda f: np.where(f < 5, f, 9 - f)      # 0 pinky ... 3 index
on1 = lambda d: left(d.f1) == left(d.t); on0 = lambda d: left(d.f0) == left(d.t); roll = lambda d: (left(d.f0) == left(d.f1)) & (d.f0 != d.f1); same = lambda d: d.f0 == d.f1
inward = lambda d: roll(d) & (mir(d.f0) < mir(d.f1)); outward = lambda d: roll(d) & (mir(d.f0) > mir(d.f1)); extra = {'(rolls inward)': inward, '(rolls outward)': outward, '(same finger)': same}
print(f"{D['in'].p.nunique()} people, {D['in'].n.sum() + D['out'].n.sum():,} presses\n\nA letter, then Space, against the other hand's thumb")
fit(D['in'], {**{f'{x} and its thumb': (lambda d, i=i: on1(d) & (mir(d.f1) == i)) for i, x in enumerate(('pinky', 'ring', 'middle', 'index'))}, 'a roll outward, then back to the thumb': lambda d: on1(d) & outward(d), 'the same finger twice, then its thumb': lambda d: on1(d) & same(d), **extra})
print('\nSpace, then a letter')
fit(D['out'], {'the thumb, then its hand: home or top row': lambda d: on1(d) & (d.r1 != 8), 'the thumb, then its hand: bottom row': lambda d: on1(d) & (d.r1 == 8), 'the same finger before and after Space': same, '  and the thumb is on that hand too': lambda d: on1(d) & same(d), 'two fingers of one hand before and after Space': roll})
print('\nSpace, then two letters')
fit(D['after'], {'a roll right after the thumb, on its hand': lambda d: on0(d) & roll(d), '(first letter on the thumb hand)': on0, **extra})
