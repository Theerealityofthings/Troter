"""Loads libfast.so (fast.c compiled) for driver.py. Built with gcc when there is one, else the one that came along is used.
A self-test compares it with the Python code first; if anything differs, or it can't be loaded, the Python code is used."""
import ctypes as C, os, subprocess
H = os.path.dirname(os.path.abspath(__file__)); B = C.c_uint8; U = C.c_uint32
class R(C.Structure): _fields_ = [('rule', B * 128), ('let', B * 128), ('sym', B * 128), ('ph', U * 128), ('m1', B * 8 * 128), ('m2', B * 8 * 128 * 128), ('ad', B * 128 * 128), ('ms', B * 2 * 128), ('a2', B * 128 * 128 * 128), ('nw', C.c_int), ('wa', B * 256), ('wb', B * 256), ('wl', B * 256), ('w', B * 24 * 256)]
class K(C.Structure): _fields_ = [('f', C.c_int * 128), ('hand', C.c_int * 128), ('pos', C.c_int * 128), ('x', C.c_double * 128), ('mk', U * 2), ('mt', U * 2), ('mth', C.c_int * 2), ('own', C.c_int), ('same', C.c_int), ('TA', C.c_int), ('pair', U * 128), ('ph', C.c_int * 128)]
def load():
    try:
        L = C.CDLL(os.path.join(H, 'libfast.so')); L.emit.restype = C.c_long
        L.emit.argtypes = [C.c_int, C.c_void_p, C.c_char_p, C.c_char_p, C.c_long, C.c_void_p, C.c_void_p, U, U, C.POINTER(C.c_long)]
        L.copies.argtypes = [C.c_void_p, C.c_void_p, C.c_char_p, C.c_long]; L.copies.restype = None
        L.flow.argtypes = [C.c_char_p, C.c_long, C.c_void_p, C.c_void_p]; L.flow.restype = None
        return L
    except (OSError, AttributeError): return None
LIB = load(); _raw = {}
def text(raw):
    k = (len(raw), raw[:64], raw[-64:])
    if k not in _raw:
        if len(_raw) > 3: _raw.clear()
        _raw[k] = (raw.encode('utf-32-le'), ''.join(c.lower() if len(c.lower()) == 1 else c for c in raw).encode('utf-32-le') if len(raw.lower()) != len(raw) else raw.lower().encode('utf-32-le'))
    return _raw[k]
def emissions(d, rules, raw):
    """(keys as a string, held flags, characters saved)"""
    r = R(); o = ord
    for c in d.RULECH: r.rule[o(c)] = 1
    for c in d.LETTERS: r.let[o(c)] = 1
    for c in d.SYMKEYS: r.sym[o(c)] = 1
    for s in (rules.get('shiftp') or {}): r.ph[o(s)] = o(d.PH[s])
    for a, w in rules.get('magic', {}).items(): r.m1[o(a)][:len(w)] = list(w.encode())
    for (a, b), w in rules.get('magic2', {}).items(): r.m2[o(a)][o(b)][:len(w)] = list(w.encode())
    for (a, c), b in rules.get('adapt', {}).items(): r.ad[o(a)][o(c)] = o(b)
    for (x, y, z), b in d.a2_full(rules).items(): r.a2[o(x)][o(y)][o(z)] = o(b)
    for a, (c, x) in rules.get('mswap', {}).items(): r.ms[o(a)][0] = o(c); r.ms[o(a)][1] = o(x)
    for j, (w, b) in enumerate((rules.get('wpair') or {}).items()):
        t = (w[1:] + ' ').encode(); r.wa[j] = o(w[0]); r.wb[j] = o(b); r.wl[j] = len(t); r.w[j][:len(t)] = list(t); r.nw = j + 1
    A, L = text(raw); n = len(raw); out = (U * (2 * n + 2))(); held = (B * (2 * n + 2))(); sv = C.c_long()
    m = LIB.emit(int(d.HOLD), C.byref(r), A, L, n, out, held, o(d.SHIFT), o(d.ENTER), C.byref(sv))
    return C.string_at(out, 4 * m).decode('utf-32-le'), bytearray(C.string_at(held, m)), sv.value
def copies(d, es, held, I, T, cswap):
    k = K(); o = ord; aside = T.get('aside', 0)
    for c in range(128): k.f[c] = k.hand[c] = -1
    for c, v in I.items():
        if len(c) == 1 and o(c) < 128: k.f[o(c)] = v['f']; k.hand[o(c)] = 0 if v['f'] <= 4 else 1; k.pos[o(c)] = 1; k.x[o(c)] = v['x']
    for c, f, h in ((d.SHIFT, 20, aside), ('@', 20, aside), (d.XA, 20, aside), (d.ENTER, 21, 1 - aside), (' ', 21, 1 - aside), (d.XB, 21, 1 - aside)): k.f[o(c)] = f; k.hand[o(c)] = h
    for i, (m, t, h) in enumerate(zip(d.mirrored(T), (d.XA, d.XB), (aside, 1 - aside))):
        if m and (m in I or m == '@'): k.mk[i] = o(m); k.mt[i] = o(t); k.mth[i] = h
    k.own = T.get('mode') == 'own'; k.same = T.get('mode') == 'same'; k.TA = 20
    for a, b in (cswap or {}).items():
        if a in I and b in I and a != b and k.hand[o(a)] != k.hand[o(b)]: k.pair[o(a)] = o(b); k.pair[o(b)] = o(a); k.ph[o(a)] = k.ph[o(b)] = k.hand[o(a)]
    buf = C.create_string_buffer(es.encode('utf-32-le')); LIB.copies(C.byref(k), buf, bytes(held), len(es))
    return C.string_at(buf, 4 * len(es)).decode('utf-32-le')
def flow(t, f):
    c = (C.c_long * 4)(); LIB.flow(t, len(t), (C.c_int * 256)(*f), c); return [100.0 * x / max(len(t), 1) for x in c]
