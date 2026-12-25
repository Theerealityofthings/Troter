#!/usr/bin/env python3
"""T33: the rounds, with their price lists and their texts. prices.toml is the base, with T33's three changes. A round is
  - the base, searched on the even mix of the four types of typing,
  - the base searched on ONE type alone (what would the layout be if only that typing counted?), or on the mix with more text for the types that lose most,
  - or the base with ONE of the price changes taken back or made stronger.

    python3 variants.py                 writes prices_<round>.toml for every round and prints the list
    python3 variants.py names [a b]     the rounds, in running order (or only those given)
    python3 variants.py what <round>    what that round changes, in words
    python3 variants.py seed <round>    which random numbers that round uses
    python3 variants.py corpus <round>  the text that round searches on (BALANCE: ratios.py works it out from the rounds before)
"""
import os, re, sys, tomllib
H = os.path.dirname(os.path.abspath(__file__))
# the types of typing: (file name part, in words). type_<name> is searched on, check_<name> is text of the same type that no search sees.
TYPES = [('web', 'web pages'), ('reddit', 'Reddit comments'), ('quotes', 'typing quotes'), ('chat', 'chat')]
MIX = '+'.join('type_' + t for t, _ in TYPES)      # the search text: equal parts of the four
PART = 2290000                                      # characters in each part
# round kind: (in words, the lines of [text] and [rules] in prices.toml that get another value)
SETS = {
    'plainrules': ('every rule at one price, as until T32', {'seldom_times': 1.0, 'trap_times': 1.0, 'rotation_times': 1.0, 'two_letters_times': 1.0}),
    'near1': ('a short step with a key between counts in full, as until T32', {'same_finger_one_between_near': 1.0}),
    'ast32': ('all three changes taken back: T32\'s scoring, with T33\'s starts', {'seldom_times': 1.0, 'trap_times': 1.0, 'rotation_times': 1.0, 'two_letters_times': 1.0, 'same_finger_one_between_near': 1.0, 'magic_thumb_free': 12.0, 'both_thumbs_free': 26.5}),
    'dearrules': ('every rule one and a half times as dear, on top of how hard it is', {'each': -1.8, 'again': -0.675}),
    'balanced': ('the base prices; the types of typing that lose most on the even mix get more of the text', {}),
}
for _t, _w in TYPES: SETS['only' + _t] = (f'the base prices, searched on {_w} alone', {})

# in running order: first what the types of typing do, then what the price changes do. All begin from the same layouts, as they are.
ORDER = [('base', 1), ('onlyweb', 1), ('onlyreddit', 1), ('onlyquotes', 1), ('onlychat', 1), ('balanced', 1), ('ast32', 1), ('plainrules', 1), ('near1', 1), ('dearrules', 1)]
FAMILIES = {}; USE = []; LEVELS = {}      # (ratios.py: no price levels in this run)


def rounds():
    """(round, kind or None for the base, 1.0, random numbers)"""
    return [(f'{n}_s{s}', None if n == 'base' else n, 1.0, s) for n, s in ORDER]


NAMES = [r[0] for r in rounds()]
def find(name): return next(r for r in rounds() if r[0] == name)
def what(name):
    _, f, m, s = find(name)
    return f"the base prices (random numbers {s})" if f is None else f"{SETS[f][0]} (random numbers {s})"


def corpus(name):
    """the text a round searches on"""
    f = find(name)[1] or ''
    return 'BALANCE' if f == 'balanced' else 'type_' + f[4:] if f.startswith('only') else MIX


def text(name):
    """prices.toml with this round's change."""
    _, f, m, _ = find(name); ch = dict(SETS[f][1]) if f else {}; out = []; done = set()
    for ln in open(os.path.join(H, 'prices.toml'), encoding='utf8').read().split('\n'):
        r = re.match(r'(\w+) = (-?[\d.]+)', ln)
        if r and r.group(1) in ch: ln = f'{r.group(1)} = {ch[r.group(1)]}      # T33 {name}'; done.add(r.group(1))
        if ln.startswith('version = '): ln = f'version = "T33 {name}"      # {what(name)}'
        out.append(ln)
    assert done == set(ch), (name, done)
    return '\n'.join(out)


def check(name, t):
    """Only this round's lines may differ from prices.toml."""
    a = tomllib.load(open(os.path.join(H, 'prices.toml'), 'rb')); b = tomllib.loads(t); _, f, m, _ = find(name); ch = dict(SETS[f][1]) if f else {}
    assert a['line'] == b['line'], name
    for sec in a:
        if sec in ('line', 'version'): continue
        assert set(a[sec]) == set(b[sec]), (name, sec)
        for k, v in a[sec].items(): assert b[sec][k] == (ch[k] if k in ch else v), (name, sec, k)
    assert all(any(k in a[sec] for sec in ('text', 'rules')) for k in ch), name


def write():
    for name in NAMES:
        t = text(name); check(name, t); p = os.path.join(H, f'prices_{name}.toml')
        open(p + '.new', 'w', encoding='utf8').write(t); os.replace(p + '.new', p)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['names']: print('\n'.join([n for n in NAMES if n in a[1:]] if a[1:] else NAMES))
    elif a[:1] == ['what']: print(what(a[1]))
    elif a[:1] == ['seed']: print(find(a[1])[3])
    elif a[:1] == ['corpus']: print(corpus(a[1]))
    else:
        write()
        for n in NAMES: print(f'{n:18s}{what(n)}')
        print(f'{len(NAMES)} rounds')
