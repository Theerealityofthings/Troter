#!/usr/bin/env python3
"""T32: the price lists of the rounds. prices.toml is the base; each round is the base with ONE family of prices multiplied by a level, searched with one
set of random numbers. Several levels show the curve; several sets of random numbers show how much of a difference is chance.

    python3 variants.py                 writes prices_<round>.toml for every round and prints the list
    python3 variants.py names [a b]     the rounds, in running order (or only those given)
    python3 variants.py what <round>    what that round changes, in words
    python3 variants.py seed <round>    which random numbers that round uses
"""
import os, re, sys, tomllib
H = os.path.dirname(os.path.abspath(__file__))
# family: (in words, the lines of prices.toml whose points and step prices are multiplied, the [rules] lines that are multiplied)
FAMILIES = {
    'samefinger': ('the same finger twice', ['usfbw', 'sfany', 'rsfbw', 'ksfbw'], []),
    'samekey': ('the same key twice', ['skb'], []),
    'redirects': ('redirects', ['redirectnothumbs', 'redirectweak', 'redirectsfsweak'], []),
    'onebetween': ('the same finger with one key between', ['usfsw', 'asfs', 'rsfsw', 'ksfsw'], []),
    'rules': ('a rule', [], ['each', 'again', 'two_ways']),
    'comfort': ('the bottom row, pinky movements and scissors', ['bottomrow', 'pinkyringcurl', 'pinkyup', 'pinkyside', 'offpinky', 'vsb', 'fullscissor', 'vss', 'fullscissors'], []),
}
USE = ['samefinger', 'redirects', 'rules']      # the families this run tests
# times the base price, for each family. The base is T31's with the same finger at double and redirects at 1.5, so these are 1, 1.5, 3 and 4 times T31's
# price for the same finger, and 1, 1.25, 1.75 and 2 times for redirects.
LEVELS = {'samefinger': [0.5, 0.75, 1.5, 2.0], 'redirects': [0.67, 0.83, 1.17, 1.33], 'rules': [0.7, 0.85, 1.25, 1.6]}
SEEDS = [1, 2]                                  # sets of random numbers for every level
BASE_SEEDS = [1, 2, 3]                          # and for the base itself


def tag(m): return ('%g' % m).replace('.', 'p')


def rounds():
    """(round, family or None, level, random numbers)"""
    R = []      # T32: one whole set of rounds with the first random numbers, then the next, so a run stopped early still has every level once
    for s in BASE_SEEDS:
        R.append((f'base_s{s}', None, 1.0, s))
        if s not in SEEDS: continue
        for f in USE:
            for m in LEVELS[f]: R.append((f'{f}_x{tag(m)}_s{s}', f, m, s))
    return R


NAMES = [r[0] for r in rounds()]
def find(name): return next(r for r in rounds() if r[0] == name)
def what(name):
    _, f, m, s = find(name)
    return f"the base prices (random numbers {s})" if f is None else f"the price of {FAMILIES[f][0]} is {m:g} times the base (random numbers {s})"
def num(x): x = round(float(x), 4); return ('%.1f' % x) if x == int(x) else ('%g' % x)


def text(name):
    """prices.toml with this round's change."""
    _, f, m, _ = find(name); lines, rules = (FAMILIES[f][1], FAMILIES[f][2]) if f else ([], []); out = []; seen = set(); done = set(); inrules = False
    for ln in open(os.path.join(H, 'prices.toml'), encoding='utf8').read().split('\n'):
        q = re.search(r'\{id = "([^"]+)"', ln)
        if q and q.group(1) in lines:
            seen.add(q.group(1))
            ln, k = re.subn(r'points = (-?[\d.]+)', lambda z: 'points = ' + num(float(z.group(1)) * m), ln, count=1); assert k == 1
            def steps(z):
                v = [x.strip() for x in z.group(1).split(',')]
                return 'steps = [' + ', '.join(x if i % 2 == 0 else num(float(x) * m) for i, x in enumerate(v)) + ']'
            ln = re.sub(r'steps = \[([^\]]*)\]', steps, ln, count=1) + f'   # T32 {name}: times {m:g}'
        if ln.startswith('['): inrules = ln.strip() == '[rules]'
        r = re.match(r'(\w+) = (-?[\d.]+)', ln)
        if r and inrules and r.group(1) in rules: ln = f'{r.group(1)} = {num(float(r.group(2)) * m)}      # T32 {name}: times {m:g}'; done.add(r.group(1))
        if ln.startswith('version = '): ln = f'version = "T32 {name}"      # {what(name)}'
        out.append(ln)
    assert seen == set(lines) and done == set(rules), (name, seen, done)
    return '\n'.join(out)


def check(name, t):
    """Only this round's family may differ from prices.toml, and by its level."""
    a = tomllib.load(open(os.path.join(H, 'prices.toml'), 'rb')); b = tomllib.loads(t); _, f, m, _ = find(name); lines, rules = (FAMILIES[f][1], FAMILIES[f][2]) if f else ([], [])
    near = lambda x, y: abs(x - y) < 1e-3
    for x, y in zip(a['line'], b['line']):
        if x['id'] in lines:
            assert near(y['points'], x['points'] * m) and len(y.get('steps', [])) == len(x.get('steps', [])), (name, x['id'])
            for i, (u, v) in enumerate(zip(x.get('steps', []), y.get('steps', []))): assert near(v, u if i % 2 == 0 else u * m), (name, x['id'], i)
            assert {k: v for k, v in x.items() if k not in ('points', 'steps')} == {k: v for k, v in y.items() if k not in ('points', 'steps')}
        else: assert x == y, (name, x['id'])
    assert len(a['line']) == len(b['line'])
    for k, v in a['rules'].items(): assert near(b['rules'][k], v * m if k in rules else v), (name, k)
    for k in a:
        if k not in ('line', 'rules', 'version'): assert a[k] == b[k], (name, k)


def write():
    for name in NAMES:
        t = text(name); check(name, t); p = os.path.join(H, f'prices_{name}.toml')
        open(p + '.new', 'w', encoding='utf8').write(t); os.replace(p + '.new', p)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['names']: print('\n'.join([n for n in NAMES if n in a[1:]] if a[1:] else NAMES))
    elif a[:1] == ['what']: print(what(a[1]))
    elif a[:1] == ['seed']: print(find(a[1])[3])
    else:
        write()
        for n in NAMES: print(f'{n:26s}{what(n)}')
        print(f'{len(NAMES)} rounds')
