"""Troter's scorer. Give it a board (where the keys are and which fingers reach them), a layout with its typing rules and a text;
it works out every key press and what the presses cost by prices.toml.

    from troter import Scorer
    s = Scorer('text.txt'); board = json.load(open('boards/tetra.json'))
    r = s.evaluate(board, rows, rules, thumbs)      # r['score'], r['by group'], r['measures']
The work is done in troter.c; this file only gets things ready for it."""
import ctypes as C, json, math, os, re, subprocess, tomllib
from collections import OrderedDict
H = os.path.dirname(os.path.abspath(__file__))
# characters and keys. Placeholders: ^ Shift, $ Enter, @ Magic, ` and _ the thumbs' spare keys (mirrored letters)
CH = ['\0'] + list('abcdefghijklmnopqrstuvwxyz') + list('.,\'-"?:!') + [' ', '\n', '^', '$', '@', '`', '_'] + list('<>|&{}[]') + list('0123456789') + [';', '/', '~', '#']
CODE = {c: i for i, c in enumerate(CH)}; NC = 64; assert len(CH) == NC
LETTERS = 'abcdefghijklmnopqrstuvwxyz'; SYMKEYS = ".,'-"; TYPED = LETTERS + " '.,-\"?^$@"
SHIFT, ENTER, MAGIC, XA, XB, NL, SPACE = (CODE[c] for c in '^$@`_\n '); WPAIR, CAP = 0x40, 0x80
MEASURE = {'key': {'ring down': 0, 'pinky down': 1, 'pinky up': 2, 'pinky sideways': 3, 'bottom row': 4, 'pinky off its key': 5, 'left hand': 6, 'right hand': 7, 'reach': 8, 'thumb reach': 9},
           'pair': {'same key': 10, 'same finger, as pressed': 11, 'same finger, count': 12, 'same finger': 13, 'same finger, saved': 14, 'same finger, saved, reach': 15, 'crowded, count': 16, 'same finger, saved, crowding': 17,
                    'scissor': 18, 'full scissor': 19, 'stretch': 20, 'same thumb, count': 21, 'same thumb': 22, 'cover': 23, 'roll': 24, 'one hand': 25, 'finger then its thumb': 42, 'thumb then its finger': 43, 'hand opened wide': 48, 'same finger, saved or not': 49, **{f'finger {i}': 26 + i for i in range(10)}},
           'triple': {'alternation': 36, 'redirect': 37, 'redirect without the index': 38, 'redirect without the index, same finger': 39, 'third key of a roll': 40, 'rolls': 41,
                      'turning back to the thumb': 44, 'thumb then a roll on its hand': 45, 'finger, its thumb, same finger': 46, 'finger, a thumb, same hand': 47}}
MEASURE['skip'] = MEASURE['pair']; KIND = {'key': 0, 'pair': 1, 'skip': 2, 'triple': 3}
# how often a thumb is needed for its own keys (share of all presses), for lending it to a bottom-row key
SHARE = {' ': .1691, 'space': .1691, '$': .0060, "'": .0033, ',': .0087, '-': .0022, '.': .0094, '"': .0014, '?': .0007, '@': .0184, '^': .0232, 'a': .0624, 'b': .0120, 'c': .0227, 'd': .0284, 'e': .0899, 'f': .0162, 'g': .0172,
         'h': .0375, 'i': .0568, 'j': .0015, 'k': .0057, 'l': .0284, 'm': .0191, 'n': .0532, 'o': .0595, 'p': .0150, 'q': .0008, 'r': .0456, 's': .0467, 't': .0707, 'u': .0237, 'v': .0098, 'w': .0157, 'x': .0024, 'y': .0161, 'z': .0007}
B, U, I, F, D = C.c_uint8, C.c_uint32, C.c_int, C.c_float, C.c_double
class Key(C.Structure): _fields_ = [('x', F), ('y', F), ('row', I), ('col', I), ('f', I), ('na', I), ('af', I * 4), ('ad', F * 4), ('hx', F), ('hy', F), ('home', I), ('thumb', I), ('left', I), ('owncol', I), ('sy', F), ('drift', F * 10), ('stack', D * 4)]
class Board(C.Structure): _fields_ = [('n', I), ('rowpitch', F), ('splay', F * 4), ('hassplay', I), ('share', D * 2), ('k', Key * 48)]
class Line(C.Structure): _fields_ = [('kind', I), ('what', I), ('nb', I), ('m', D * 4), ('b', D * 4)]
class Prices(C.Structure): _fields_ = [('nl', I), ('l', Line * 64)] + [(n, D) for n in 'base pair cover stacked skip skipcover skipstacked scissor skipscissor stretch skipstretch full skipfull thumbpair redirect weak third skipnear'.split()] + [('roll', D * 3 * 6), ('tothumb', D * 4), ('fromthumb', D * 2), ('scissorw', D * 2 * 4 * 4)]
class Rules(C.Structure): _fields_ = [('rule', B * 64), ('press', B * 64), ('sym', B * 64), ('ph', B * 64), ('ck', B * 64), ('m1', B * 8 * 64), ('m2', B * 8 * 64 * 64), ('ad', B * 64 * 64), ('ms', B * 2 * 64), ('a2', B * 64 * 64 * 64), ('nw', I), ('wa', B * 256), ('wb', B * 256), ('wl', B * 256), ('w', B * 24 * 256)]
class Hands(C.Structure): _fields_ = [('f', I * 64), ('hand', I * 64), ('x', D * 64), ('pos', I * 64), ('mk', I * 2), ('mt', I * 2), ('mth', I * 2), ('own', I), ('same', I), ('TA', I), ('pair', I * 64), ('ph', I * 64), ('memory', I), ('look', I)]

def _load():
    so, src = os.path.join(H, 'libtroter.so'), os.path.join(H, 'troter.c')
    if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src):
        t = f'{so}.{os.getpid()}'; subprocess.run(['gcc', '-O3', '-march=native', '-shared', '-fPIC', '-o', t, src, '-lm'], check=True); os.replace(t, so)
    L = C.CDLL(so); P = C.c_void_p
    for n, r, a in (('board_init', None, [P]), ('tables_new', P, [P, P]), ('tables_free', None, [P]), ('type_text', C.c_long, [P, P, C.c_long, P, P, P, P]), ('pick_copies', None, [P, P, P, C.c_long]), ('count', None, [P, C.c_long, P, P, P]),
                    ('grams_new', P, [P, P, C.c_long, I]), ('grams_free', None, [P]), ('gram_count', D, [P, I]), ('score', D, [P, P, P, P, P]), ('climb', I, [P, P, P, P, P, I, I, P, P]), ('fingers', None, [P, P, P, I, I, P]), ('whole', D, [P, P, P, P, C.c_long])):
        f = getattr(L, n); f.restype = r; f.argtypes = a
    return L
LIB = _load()

class PriceList:
    def __init__(s, path=None, cover=1.0):
        """cover: the part of a cover's price that does not depend on the reach (1 = as in the list). T30: with T30_PRICES set, that file of this folder is the price list."""
        t = tomllib.load(open(path or os.path.join(H, os.environ.get('T30_PRICES') or 'prices.toml'), 'rb')); s.version = t['version']; s.text = t['text']; s.rules = t['rules']; s.lines = t['line']; p = s.c = Prices(); p.nl = len(s.lines); p.base = cover; one = {}
        for l, q in zip(p.l, s.lines):
            st = q.get('steps', []); l.kind = KIND[q['of']]; l.what = MEASURE[q['of']][q['is']]; l.nb = 1 + len(st) // 2; l.m[:l.nb] = [q['points']] + st[1::2]; l.b[:l.nb - 1] = st[0::2]; one[q['of'], q['is']] = -q['points']
        for n, k in (('pair', ('pair', 'same finger')), ('cover', ('pair', 'same finger, saved, reach')), ('stacked', ('pair', 'same finger, saved, crowding')), ('skip', ('skip', 'same finger')), ('skipcover', ('skip', 'same finger, saved, reach')),
                     ('skipstacked', ('skip', 'same finger, saved, crowding')), ('scissor', ('pair', 'scissor')), ('skipscissor', ('skip', 'scissor')), ('stretch', ('pair', 'stretch')), ('skipstretch', ('skip', 'stretch')), ('full', ('pair', 'full scissor')),
                     ('skipfull', ('skip', 'full scissor')), ('thumbpair', ('pair', 'same thumb')), ('redirect', ('triple', 'redirect')), ('weak', ('triple', 'redirect without the index')), ('third', ('triple', 'third key of a roll'))): setattr(p, n, one.get(k, 0))
        p.skipnear = t['text'].get('same_finger_one_between_near', 1.0)      # T33
        fi = ['pinky', 'ring', 'middle', 'index']; ro = t['roll']; pairs = [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)]
        for i, (a, b) in enumerate(pairs): p.roll[i][:] = ro[f'{fi[a]}+{fi[b]}']
        th = t.get('thumb', {}); p.tothumb[:] = [th.get(f'{f} then thumb', 0) for f in fi]; p.fromthumb[:] = [th.get('thumb then home or top row', 0), th.get('thumb then bottom row', 0)]      # (older price lists have none)
        ind = [t['independence'][f] for f in fi]; tied = {(b, a): (1 - ind[a]) + (1 - ind[b]) for a, b in pairs}; mean = sum(tied.values()) / 6
        for (o, i), v in tied.items(): p.scissorw[o][i][:] = [x * v / mean for x in t['scissor'][f'{fi[o]}+{fi[i]}']]

def clean(t):
    """Typed prose only: no chat codes, web addresses or smileys, none of the characters used as placeholders, plain quotes and dashes."""
    for p in (r'<a?:\w+:\d*>?', r'(?:https?://|www\.)\S+', r'(?<!\w)[:;]-?[()DPp/\\|](?!\w)'): t = re.sub(r' ?(?:' + p + r') ?', ' ', t)
    for a, b in (('@', ' '), ('#', ' '), *((c, ' ') for c in '<>|&{}[]'), *((c, '') for c in '^$`_%'), *((c, "'") for c in '’‘´«»'), *((c, '"') for c in '“”'), *((c, '-') for c in '‐–—'), ('…', '...'), ('÷', '/')): t = t.replace(a, b)
    return re.sub('  +', ' ', t)      # (taking things out leaves double spaces)
_TR = {**{ord(c): i for c, i in CODE.items() if c != '\0'}, **{ord(c.upper()): CODE[c] | CAP for c in LETTERS}}
_TRB = bytes(_TR.get(i, 0) for i in range(256))
_FOLD = bytes(i & 63 if i & CAP and 1 <= (i & 63) <= 26 else i for i in range(256))      # T33: a capital as its small letter
def codes(t): return t.encode('latin-1', 'replace').translate(_TRB) if t.isascii() else re.sub('[^\0-\x7f]', '\0', t).encode('latin-1').translate(_TRB)
def cycles(m, n):
    """The swaps in a rule table {(last letters..., typed): key}, as (last letters, (a, b)) or (last letters, (a, b, c)): a is typed with b's key, b with c's, c with a's."""
    out = []; seen = set()
    for k in m:
        if k in seen: continue
        cx = k[:n]; c = [k[n]]; seen.add(k)
        while (t := m.get(cx + (c[-1],))) is not None and t not in c: c.append(t); seen.add(cx + (t,))
        i = c.index(min(c)); out.append((cx, tuple(c[i:] + c[:i])))
    return out
def swaps2(ru):
    """A swap after two letters may use keys that a swap after the last letter moves too: there that whole one-letter swap is off, and the keys it leaves over type their own letters."""
    a2 = dict(ru.get('adapt2') or {}); by = {}; ctx = {}
    for (y,), c in cycles(ru.get('adapt') or {}, 1): by.setdefault(y, []).append(c)
    for x, y, z in a2: ctx.setdefault((x, y), set()).add(z)
    for (x, y), ks in ctx.items():
        for c in by.get(y, ()):
            if ks & set(c):
                for t in c:
                    if t not in ks: a2[x, y, t] = t
    return a2
def from_json(ru):
    """Rules read from JSON have their letters joined ('th': 'e'); split them."""
    r = {k: dict(v) if isinstance(v, dict) else v for k, v in ru.items()}
    for k, n in (('adapt', 2), ('magic2', 2), ('adapt2', 3)): r[k] = {tuple(a): b for a, b in (r.get(k) or {}).items()}
    return r

class Scorer:
    def __init__(s, text=None, prices=None, limit=0, memory=True, cleaned=False):
        """limit: count only the most common triples of keys (mana2 did: 2000); 0 = all. memory: see pick_copies in troter.c."""
        s.p = prices if isinstance(prices, PriceList) else PriceList(prices); s.limit = limit; s.memory = memory; s._tab = OrderedDict(); s._typed = OrderedDict(); s._room = 0; s.texts = {}; s._wd = {}; s._fold = {}
        if text is not None: s.add_text('all', open(text, encoding='utf8', errors='ignore').read() if os.path.exists(text) else text, cleaned)
    def add_text(s, name, t, cleaned=False): b = codes(t if cleaned else clean(t)); s.texts[name] = b; s._typed.clear(); s._wd.pop(name, None); s._fold.pop(name, None)
    # ---- the board
    def board(s, bd, rows, thumbs):
        """bd: fingermap, altFingermap, physical, thumbPhysical, scissorRowPitch, fingerDriftMM. Returns (tables, slots, finger keys): slots = the character of each key."""
        toks = [r.split() for r in rows]; th = [t.split() if isinstance(t, str) else list(t) for t in thumbs]; one = lambda k: ' ' if k == 'space' else k
        k0 = (id(bd.get('_k')) if '_k' in bd else json.dumps([bd[k] for k in ('fingermap', 'altFingermap', 'physical', 'thumbPhysical')] + [bd.get('scissorRowPitch'), bd.get('fingerDriftMM')]), tuple(tuple(t == 'skip' for t in r) for r in toks), tuple(tuple(None if t == 'skip' else SHARE.get(t, .03) for t in r) for r in th))
        slots = [one(t) for r in toks for t in r if t != 'skip'] + [one(t) for r in th for t in r if t != 'skip']
        if len(set(slots)) != len(slots): raise ValueError('the same character on two keys')
        if k0 not in s._tab:
            b = Board(); n = 0; b.rowpitch = bd.get('scissorRowPitch') or 0; dr = bd.get('fingerDriftMM') or []; b.hassplay = len(dr) == 4; b.splay[:len(dr)] = dr
            for h in (0, 1): b.share[h] = sum(SHARE.get(t, .03) for t in th[h] if t != 'skip')
            for r, row in enumerate(toks):
                fm, am = bd['fingermap'][r].split(), bd['altFingermap'][r].split()
                for c, t in enumerate(row):
                    if t == 'skip': continue
                    k = b.k[n]; n += 1; k.x, k.y = bd['physical'][r][c]; k.row, k.col, k.f = r, c, int(fm[c])
                    if am[c] != '-':
                        for q in am[c].split('+'): f, mm = q.split('@'); k.af[k.na] = int(f); k.ad[k.na] = float(mm); k.na += 1
            for h in (0, 1):
                ph = bd['thumbPhysical'][h]
                for c, t in enumerate(th[h]):
                    if t == 'skip': continue
                    k = b.k[n]; n += 1; k.x, k.y = ph[c]; k.row, k.col, k.f = len(toks), c + h * len(th[0]), 4 + h; k.hx, k.hy = ph[len(ph) // 2]; k.home = 1
            b.n = n; LIB.board_init(C.byref(b)); s._tab[k0] = (LIB.tables_new(C.byref(b), C.byref(s.p.c)), b)
            if len(s._tab) > 40: LIB.tables_free(s._tab.popitem(last=False)[1][0])
        s._tab.move_to_end(k0); keys = {}
        for r, row in enumerate(toks):
            fm = bd['fingermap'][r].split()
            for c, t in enumerate(row):
                if t != 'skip': keys[one(t)] = dict(f=int(fm[c]), x=bd['physical'][r][c][0], r=r)
        return s._tab[k0], slots, keys
    # ---- the text as typed
    def _rules(s, ru):
        sp = ru.get('shiftp') or {}
        r = Rules()
        for c in LETTERS + SYMKEYS + ' ': r.rule[CODE[c]] = 1
        for c in TYPED: r.press[CODE[c]] = 1
        for c in SYMKEYS: r.sym[CODE[c]] = 1
        for c, b in sp.items():
            if c.isupper(): r.ck[CODE[c.lower()]] = CODE[b]      # T25: 'V': ',' = capital V is Shift + comma
            else: r.ph[CODE[c]] = CODE[b]
        q = lambda w: [CODE[c] for c in w]
        for a, w in (ru.get('magic') or {}).items(): r.m1[CODE[a]][:len(w)] = q(w)
        for (a, b), w in (ru.get('magic2') or {}).items(): r.m2[CODE[a]][CODE[b]][:len(w)] = q(w)
        for (a, c), b in (ru.get('adapt') or {}).items(): r.ad[CODE[a]][CODE[c]] = CODE[b]
        for (x, y, z), b in swaps2(ru).items(): r.a2[CODE[x]][CODE[y]][CODE[z]] = CODE[b]
        for a, (c, x) in (ru.get('mswap') or {}).items(): r.ms[CODE[a]][:] = q((c, x))
        for j, (w, b) in enumerate((ru.get('wpair') or {}).items()): t = q(w[1:] + ' '); r.wa[j] = CODE[w[0]]; r.wb[j] = CODE[b]; r.wl[j] = len(t); r.w[j][:len(t)] = t; r.nw = j + 1
        return r
    def typed(s, ru, text='all'):
        """(keys, held flags, how many, characters saved, presses, new presses for Shift symbols): the same for every layout but for the Shift symbols' keys, which are placeholders"""
        key = (text, json.dumps([sorted((k, v) for k, v in (ru.get(n) or {}).items()) for n in ('magic', 'magic2', 'adapt', 'adapt2', 'mswap', 'wpair', 'shiftp')], default=list))
        if key in s._typed: s._typed.move_to_end(key); return s._typed[key]
        r = s._rules(ru)
        raw = s.texts[text]; n = len(raw)
        if s._room < n: s._room = n; s._out = (B * (2 * n + 2))(); s._held = (B * (2 * n + 2))()
        out, held = s._out, s._held; sv = C.c_long(); np = C.c_long(); m = LIB.type_text(C.byref(r), raw, n, out, held, C.byref(sv), C.byref(np))
        o = C.string_at(out, m); h = C.string_at(held, m)
        # (digits and the like, which have no key on the board, are no presses)
        s._typed[key] = (o, h, m, sv.value, np.value, h.count(2))
        if len(s._typed) > 2: s._typed.popitem(last=False)
        return s._typed[key]
    def _grams(s, ru, keys, th, text, want=False):
        """what is counted from the text typed on this layout: (grams, four long-range costs in %, (Magic thumb, Space thumb) presses, presses, saved, new Shift presses)"""
        ru = dict(ru, shiftp={a: b for a, b in (ru.get('shiftp') or {}).items() if b in keys and a not in keys})
        aside = th.get('aside', 0); m = list(th.get('m') or ('', '')); cs = ru.get('cswap') or {}; mirror = [k if k and (k in keys or k == '@') else '' for k in m]
        o, h, n, sv, presses, newshift = s.typed(ru, text); f = [-1] * 64
        for k, v in keys.items(): f[CODE[k]] = v['f']
        if any(mirror) or cs:
            k = s._hands(keys, th, cs, mirror)
            buf = C.create_string_buffer(o, n); LIB.pick_copies(C.byref(k), buf, h, n); o = buf
        if want == 'raw': return bytes(o if isinstance(o, bytes) else C.string_at(o, n))
        if want: return ''.join(CH[c & 63] if not c & WPAIR else chr(0xE100 + ord(CH[c & 63])) for c in (o if isinstance(o, bytes) else C.string_at(o, n))), h
        tri = (U * 64 ** 3)(); fl = (C.c_long * 4)(); LIB.count(o, n, (I * 64)(*f), tri, fl); g = LIB.grams_new(tri, o, n, s.limit); c = lambda *k: sum(LIB.gram_count(g, i) for i in k); x = [CODE[th['x']]] if th.get('x') and not th.get('xf') else []; xa = th.get('xa', True)      # (T24: the thumb's own letter or symbol is work for that thumb too)
        return g, [100 * x / max(n, 1) for x in fl], (c(SHIFT, MAGIC, XA, *(x if xa else [])), c(SPACE, ENTER, XB, *([] if xa else x))), presses, sv, newshift
    def _hands(s, keys, th, cs, mirror):
        aside = th.get('aside', 0)
        k = Hands(); k.memory = s.memory; k.look = {'around': 0, 'last two': 1, 'last': 2}[th.get('look', 'around')]
        for c in range(64): k.f[c] = k.hand[c] = -1
        for c, v in keys.items(): i = CODE[c]; k.f[i] = v['f']; k.hand[i] = int(v['f'] > 4); k.pos[i] = 1; k.x[i] = v['x']
        for i, a, b in ((SHIFT, 20, aside), (MAGIC, 20, aside), (XA, 20, aside), (ENTER, 21, 1 - aside), (SPACE, 21, 1 - aside), (XB, 21, 1 - aside)): k.f[i] = a; k.hand[i] = b
        for i, c in enumerate(mirror):
            if c: k.mk[i] = CODE[c]; k.mt[i] = (XA, XB)[i]; k.mth[i] = (aside, 1 - aside)[i]
        k.own = th.get('mode') == 'own'; k.same = th.get('mode') == 'same'; k.TA = 20
        for a, b in cs.items():
            a, b = CODE[a], CODE[b]
            if k.pos[a] and k.pos[b] and a != b and k.hand[a] != k.hand[b]: k.pair[a] = b; k.pair[b] = a; k.ph[a] = k.ph[b] = k.hand[a]
        return k
    def two_ways(s, ru, keys, th, text='all'):
        """T29: how many words, in %, come out in another way with a capital than without one ("can" with Magic, "Can" with C). Counted by a word's rarer form: a word that nearly always has a capital has one way."""
        W = s._words(text)
        if not W[3]: return 0.0
        ru = dict(ru, shiftp={a: b for a, b in (ru.get('shiftp') or {}).items() if b in keys and a not in keys}); m = list(th.get('m') or ('', '')); cs = ru.get('cswap') or {}; mirror = [k if k and (k in keys or k == '@') else '' for k in m]
        r = s._rules(ru); h = s._hands(keys, th, cs, mirror) if any(mirror) or cs else None; res = []
        for raw in W[:2]:
            n = len(raw); o = (B * (2 * n + 2))(); e = (B * (2 * n + 2))(); sv = C.c_long(); np = C.c_long(); k = LIB.type_text(C.byref(r), raw, n, o, e, C.byref(sv), C.byref(np))
            if h is not None: LIB.pick_copies(C.byref(h), o, e, k)
            res.append(C.string_at(o, k).replace(bytes([SHIFT]), b'').split(bytes([SPACE])))
        return 100 * sum(c for a, b, c in zip(*res, W[2]) if a != b) / W[3] if len(res[0]) == len(res[1]) else 0.0
    def _words(s, text):
        if text not in s._wd:
            import collections
            L = collections.Counter(bytes(w) for w in re.findall(rb'(?<=[%c%c])[\x01-\x1a\x81-\x9a][\x01-\x1a]+' % (SPACE, NL), s.texts[text])); lo = {w: n for w, n in L.items() if w[0] < CAP}; F = []
            for w, n in L.items():
                if w[0] >= CAP and (q := bytes([w[0] & 63]) + w[1:]) in lo: F.append((min(n, lo[q]), q, w))
            F = sorted(F, reverse=True)[:400]; sp = bytes([SPACE]); s._wd[text] = (sp + sp.join(q for _, q, _ in F) + sp, sp + sp.join(w for *_, w in F) + sp, [0] + [n for n, *_ in F] + [0], sum(L.values()) if F else 0)
        return s._wd[text]
    def whole(s, bd, rows, rules, thumbs, th=None, text='all', limit=400000):
        """T29: same finger pairs, in % of presses, when the fingers are chosen for the whole text (its first `limit` keys taken from 8 places), not for two keys at a time"""
        th = th or {}; (T, b), slots, keys = s.board(bd, rows, thumbs); at = (I * 64)(*[-1] * 64); o = s._grams(rules, keys, th, text, want='raw'); n = len(o); q = limit // 8
        for i, c in enumerate(slots): at[CODE[c]] = i
        o = o if n <= limit else b''.join(o[i * n // 8:i * n // 8 + q] for i in range(8)); return LIB.whole(C.byref(b), C.byref(s.p.c), at, o, len(o))
    def per10k(s, seq, text='all'):
        """T33: how often a run of letters comes up, per 10,000 characters of the text, capitals counted as their small letters."""
        if text not in s.texts: text = next(iter(s.texts))
        f = s._fold.get(text)
        if f is None: f = s._fold[text] = (s.texts[text].translate(_FOLD), {})
        b = bytes(CODE[c] for c in seq)
        if b not in f[1]: f[1][b] = 1e4 * f[0].count(b) / max(len(f[0]), 1)
        return f[1][b]
    def rule_weights(s, ru):
        """T33: every rule with how hard it is to live with: [(what it is, the letters it is about, times the price, most common side, rarest side)].
        A rule that seldom fires never becomes a habit; a rule whose odd side comes up now and then is a trap; three keys are harder than two; two letters before are harder than one."""
        R = s.p.rules; out = []
        def times(sides, rot=False, two=False):
            fr = [s.per10k(x) for x in sides]; hi = max(fr); lo = min(fr) if len(fr) > 1 else None; m = 1.0
            if hi < R.get('seldom_below', 0): m *= R.get('seldom_times', 1)
            if lo is not None and R.get('trap_from', 1) <= lo <= R.get('trap_to', 0): m *= R.get('trap_times', 1)
            if rot: m *= R.get('rotation_times', 1)
            if two: m *= R.get('two_letters_times', 1)
            return m, hi, lo
        for (a,), c in cycles(ru.get('adapt') or {}, 1): out.append(('swap', (a,) + c, frozenset(c), *times([a + t for t in c], rot=len(c) > 2)))
        for (x, y), c in cycles(ru.get('adapt2') or {}, 2): out.append(('swap', (x, y) + c, frozenset(c), *times([x + y + t for t in c], rot=len(c) > 2, two=True)))
        for a, b in (ru.get('magic') or {}).items(): out.append(('magic', (a, b), None, *times([a + b] + ([a + a] if a != ' ' else []))))
        for k, b in (ru.get('magic2') or {}).items(): out.append(('magic2', tuple(k) + (b,), None, *times([''.join(k) + b], two=True)))
        for a, v in (ru.get('mswap') or {}).items(): out.append(('mswap', (a, *v), None, *times([a + v[0], a + a])))
        for a, b in (ru.get('cswap') or {}).items(): out.append(('cswap', (a, b), None, *times([a, b])))
        for w in (ru.get('wpair') or {}): out.append(('wpair', (w,), None, 1.0, None, None))
        for c in (ru.get('shiftp') or {}):
            if c.isupper(): out.append(('shift', (c,), None, 1.0, None, None))
        return out
    def rule_price(s, ru):
        """Until T32 every rule cost `each` and the same swap after another letter `again`. T33: times what rule_weights says (1 where prices.toml sets no such line)."""
        W = s.rule_weights(ru); tot = 0.0; first = {}
        for kind, what, key, m, hi, lo in sorted(W, key=lambda w: w[3]):      # of the same swap after several letters, the easiest one is the full rule
            if kind == 'swap' and key in first: tot += s.p.rules['again'] * m
            else:
                tot += s.p.rules['each'] * m
                if kind == 'swap': first[key] = 1
        return tot
    def evaluate(s, bd, rows, rules, thumbs, th=None, text='all'):
        """thumbs: the six thumb keys, left and right ('skip' = none). th: aside (the Magic thumb's side), m (letters mirrored on the thumbs), mode."""
        th = th or {}; (T, _), slots, keys = s.board(bd, rows, thumbs); g, fl, (ta, tb), presses, sv, ns = s._grams(rules, keys, th, text); at = (I * 64)(*[-1] * 64)
        for i, c in enumerate(slots): at[CODE[c]] = i
        val = (D * 64)(); per = LIB.score(C.byref(s.p.c), T, g, at, val); LIB.grams_free(g); t = s.p.text; tot = max(presses + sv, 1); wp = rules.get('wpair') or {}
        a, b = 100 * (ta + ns) / tot, 100 * tb / tot; saved = 100 * (1 - presses / tot)
        tw = s.two_ways(rules, keys, th, text); rc = s.rule_price(rules) + s.p.rules.get('two_ways', 0) * tw      # T29: a word that is typed in two ways is harder to learn
        ex = {'Rolls': t['fourth_step_of_a_run'] * fl[1] + t['later_steps_of_a_run'] * fl[2] + t['roll_after_same_finger'] * fl[3], 'One key between': t['same_finger_two_between'] * fl[0], 'Saved presses': t['saved_press'] * saved,
              'Thumbs': t['thumb_overwork'] * (max(0, a - t['magic_thumb_free']) + max(0, a + b - t['both_thumbs_free'])) + t['shift_symbol'] * 100 * ns / max(presses, 1),
              'Rules': rc + s.p.rules['word_pair_on_one_finger'] * sum(1 for w, q in wp.items() if q in keys and w[0] in keys and keys[q]['f'] == keys[w[0]]['f'])}
        by = {}
        for i, l in enumerate(s.p.lines):
            if 'group' in l: by[l['group']] = by.get(l['group'], 0) + _price(l, val[i])
        for k, v in ex.items(): by[k] = by.get(k, 0) + v
        shift = t['shift_symbol'] * 100 * ns / max(presses, 1)
        return dict(score=per + sum(ex.values()), per_press=per + shift, measures={l['id']: val[i] for i, l in enumerate(s.p.lines)}, by_group=by, flow=fl, saved=saved, shifthold=100 * ns / max(presses, 1), thumbA=a, thumbB=b, rules_cost=rc, twoways=tw)
    def climb(s, bd, rows, rules, thumbs, th=None, pins='', text='all', maxit=2000):
        """Trade two keys again and again while the score per press gets better (the text stays as the starting layout types it). Returns the rows."""
        (T, _), slots, keys = s.board(bd, rows, thumbs); g = s._grams(rules, keys, th or {}, text)[0]; at = (I * 64)(*[-1] * 64)
        for i, c in enumerate(slots): at[CODE[c]] = i
        mv = [CODE[c] for c in keys if c not in pins and c != ' ' and LIB.gram_count(g, CODE[c])]; a, b = D(), D(); n0 = {at[CODE[c]]: c for c in keys}
        LIB.climb(C.byref(s.p.c), T, g, at, (I * 64)(*mv), len(mv), maxit, C.byref(a), C.byref(b)); LIB.grams_free(g); new = {at[CODE[c]]: c for c in keys}; it = iter(sorted(n0))
        s.last = (a.value, b.value); return [' '.join('skip' if t == 'skip' else new[next(it)] for t in r.split()) for r in rows]
def _price(l, v):
    m = [l['points']] + l.get('steps', [])[1::2]; b = l.get('steps', [])[0::2] + [math.inf]; s = lo = 0
    for x, hi in zip(m, b):
        if v <= lo: break
        s += x * (min(v, hi) - lo); lo = hi
    return s

def read_layout(path):
    """A layout file as in layouts/: (rows, rules, thumb keys, thumb setup)."""
    J = json.load(open(path)); name = {'enter': '$', 'space': 'space', 'shift': '^', 'magic': '@', 'none': 'skip', '-': 'skip'}; t = J['thumbs']; sides = [t['left_outer_to_inner'], t['right_inner_to_outer']]
    aside = int('Magic' in sides[1]); m = ['', '']; th = []
    for h, side in enumerate(sides):
        r = []
        for k in side:
            if k.lower() in name: r.append(name[k.lower()])
            elif 'mirrored' in k: i = int(h != aside); m[i] = k.split()[0].lower(); r.append('`_'[i])      # a second key for a letter
            else: r.append(k.split()[0].lower())      # a letter that lives on the thumb
        th.append(r)
    return [' '.join('skip' if k == '_' else k for k in r.split()) for r in J['rows']], from_json(J.get('rules') or {}), th, dict(aside=aside, m=m, mode=t.get('mirrored', 'own'))

if __name__ == '__main__':
    import sys
    if len(sys.argv) not in (4, 5): sys.exit('python3 troter.py BOARD.json LAYOUT.json TEXT.txt [PRICES.toml]')
    rows, rules, thumbs, setup = read_layout(sys.argv[2]); s = Scorer(sys.argv[3], *sys.argv[4:]); r = s.evaluate(json.load(open(sys.argv[1])), rows, rules, thumbs, setup); m = r['measures']
    print(f"score {r['score']:.2f}  (higher is better; prices {s.p.version})\n\nWhere the points come from")
    for k, v in sorted(r['by_group'].items(), key=lambda t: -t[1]): print(f'  {k:24s}{v:8.2f}')
    print('\n% of key presses')
    for k, v in (('rolls (three keys, no thumb)', m['rollnothumbs']), ('redirects', m['redirectnothumbs']), ('redirects without the index', m['redirectweak']), ('same finger twice', m['usfb'] + m['asfb'] + m['ksfb']), ('same finger, one key between', m['usfs'] + m['asfs'] + m['ksfs']), ('presses saved by rules', r['saved'])): print(f'  {k:32s}{v:6.2f}')
