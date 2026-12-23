"""Does Troter's scorer value every key, pair, skip and triple as the patched MANA2 did?   python3 compare_tables.py MANA2_FOLDER
MANA2_FOLDER: a copy of mana2 with patch/ copied over it, and the program built there with: go build -o dump ./cmd/dump   (see README.md)"""
import array, ctypes as C, json, os, random, subprocess, sys, tempfile
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..', '..', 'scorer'))
import troter
class Tables(C.Structure): _fields_ = [('n', C.c_int), ('c', C.c_int * 4), ('id', C.c_int * 64 * 4), ('t', C.POINTER(C.c_double) * 4)]
M = os.path.abspath(sys.argv[1]); board = json.load(open(os.path.join(H, '..', '..', 'scorer', 'boards', 'tetra.json'))); s = troter.Scorer(prices=os.path.join(H, 'prices-t19.toml')); random.seed(1); bad = total = 0
os.environ.update(TETRA_SPLAY='1')
for k in range(int(sys.argv[2]) if len(sys.argv) > 2 else 12):
    L = list("abcdefghijklmnopqrstuvwxyz.,'-\"?"); random.shuffle(L); it = iter(L); rows = [' '.join('skip' if r != 1 and c in (0, 11) else next(it) for c in range(12)) for r in range(3)]
    A = ['^', '@', '`']; B = ['$', 'space', '_']; random.shuffle(A); random.shuffle(B); th = [A, B] if k % 2 else [B, A]
    lay = dict(layout=dict(fingers=rows, thumbs=[' '.join(t) for t in th]), board=dict(isRowStaggered=True, rowOrColumnStagger=[0, 0, 0]), **{q: v for q, v in board.items() if q not in ('name', 'note')})
    with tempfile.TemporaryDirectory() as T:
        json.dump(lay, open(f'{T}/l.jsonc', 'w')); o = subprocess.run([f'{M}/dump', f'{T}/l.jsonc', f'{T}/o'], cwd=M, capture_output=True, text=True, check=True).stdout.split('\n'); v = array.array('d', open(f'{T}/o', 'rb').read())
    keys = o[0]; old = {}; p = 0
    for l in o[1:]:
        if l: name, n = l.split(); old[name] = v[p:p + int(n)]; p += int(n)
    (tab, _), slots, _ = s.board(board, rows, th); assert ''.join(slots) == keys; t = C.cast(tab, C.POINTER(Tables)).contents
    for kind, power in enumerate((1, 2, 2, 3)):
        for q in range(t.c[kind]):
            name = s.p.lines[t.id[kind][q]]['id']; ref = [a + b for a, b in zip(old['inroll3nothumbs'], old['outroll3nothumbs'])] if name == 'third' else old[name]; w = [i for i in range(t.n ** power) if abs(t.t[kind][i * t.c[kind] + q] - ref[i]) > 1e-6]
            bad += len(w); total += t.n ** power
            if w: print(f'layout {k}: {name} differs in {len(w)} places')
print(f'{bad} of {total:,} values differ'); sys.exit(bad > 0)
