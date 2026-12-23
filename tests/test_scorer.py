"""Quick checks of the scorer that need no other program or text:   python3 tests/test_scorer.py"""
import json, math, os, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..', 'scorer'))
import troter
board = json.load(open(os.path.join(H, '..', 'scorer', 'boards', 'tetra.json')))
rows = ['skip b l d c v j f o u , skip', "? n r t s g y h a e i -", "skip q x m w z k p ' \" . skip"]; thumbs = [['$', 'space', '_'], ['^', '@', '`']]; TH = dict(aside=1, m=['', ''], mode='own')
def typed(text, rules=None, th=TH):
    s = troter.Scorer(text, cleaned=True); keys = {k: dict(f=int(f), x=p[0], r=r) for r in range(3) for k, f, p in zip(rows[r].split(), board['fingermap'][r].split(), board['physical'][r]) if k != 'skip'}
    return s._grams(troter.from_json(rules or {}), keys, th, 'all', want=True)[0]
def is_(got, want, what): assert got == want, f'{what}: {got!r}, not {want!r}'; print('ok  ', what)
# ^ Shift, $ Enter, @ Magic, ` and _ the thumbs' mirrored letters
is_(typed('The cat. Yes\nNO'), '^the cat. ^yes$^no', 'capitals and line breaks: Shift is held through a run of them')
is_(typed('hello'), 'hel@o', 'Magic repeats a letter')
is_(typed('that hat', {'magic': {'h': 'at '}}), 'th@hat', 'Magic types several letters, with their Space')
is_(typed('the then', {'adapt': {'he': 'o', 'ho': 'e'}}), 'tho thon', 'a swap after a letter')
is_(typed('can cat', {'adapt2': {'can': 't', 'cat': 'n'}}), 'cat can', 'a swap after two letters')
is_(typed('ok not on', {'wpair': {'not': 's'}}), 'ok n\ue173on', 'a word pair types the word and its Space')
is_(typed('Wow!', {'shiftp': {'!': '-'}}), '^wow-', 'a Shift symbol is typed with its own key')
is_(typed('so ran', {'magic': {'r': 'a'}, 'mswap': {'s': ['o', 'x']}}), 's@ r@n', 'Magic after a letter, and a Magic swap')
# numbers worked out by hand
s = troter.Scorer('no no no no ', cleaned=True); r = s.evaluate(board, rows, {}, thumbs, TH); m = r['measures']
is_(round(m['sfb'], 6), 0.0, 'n o on two hands: no same finger pair'); is_(round(m['rollpay'], 6), 0.0, 'and no roll')
s = troter.Scorer('nr' * 50, cleaned=True); m = s.evaluate(board, rows, {}, thumbs, TH)['measures']
is_(round(m['rollpay'], 6), 430.0, 'n and r are pinky and ring on one row: 4.3 for each'); is_(round(m['sks'], 6), 100.0, 'and every second key is the same')
s = troter.Scorer('ntr' * 40, cleaned=True); m = s.evaluate(board, rows, {}, thumbs, TH)['measures']; is_(round(m['redirectnothumbs']), 67, 'n t r: two of three groups turn around'); is_(round(m['third']), 33, 'and the third, t r n, runs on')
s = troter.Scorer('nrt' * 40, cleaned=True); m = s.evaluate(board, rows, {}, thumbs, TH)['measures']; is_(round(m['third']), 34, 'n r t: one of three groups runs on')
for l, v, want in (([dict(points=-1, steps=[2, -3])], 1.5, -1.5), ([dict(points=-1, steps=[2, -3])], 4, -8.0), ([dict(points=0, steps=[1, -1, 2, -2])], 3, -3.0)): is_(troter._price(l[0], v), want, f'price steps at {v}')
# thumbs with fingers. Left thumb: Space. On the board above n r t s are the left pinky, ring, middle and index on the home row, e and h are on the right hand
def thumb(t): s = troter.Scorer(t, cleaned=True); return s.evaluate(board, rows, {}, thumbs, TH)['measures']
m = thumb('s ' * 60); is_((round(m['tothumb']), round(m['fromthumb'])), (131, 50), 'index, its thumb, and back: 2.6 and 1.0 for each'); is_(round(m['thumbskip']), 50, 'the same finger around its thumb'); is_(round(m['thumbstay']), 0, 'which is not two fingers')
m = thumb('e ' * 60); is_((round(m['tothumb']), round(m['fromthumb'])), (0, 0), 'the other hand and the thumb: neither')
m = thumb('sn ' * 40); is_(round(m['thumbturn']), 34, 'index, pinky, thumb: turns back'); is_(round(m['thumbroll']), 33, 'and a roll right after the thumb'); is_(round(m['thumbstay']), 33, 'on one hand before and after it')
m = thumb('ns ' * 40); is_(round(m['thumbturn']), 0, 'pinky, index, thumb: goes on')
# moving letters never makes it worse, and keeps every key
t = 'the quick brown fox jumps over the lazy dog and then the other one runs into that same river ' * 30; s = troter.Scorer(t); n = s.climb(board, rows, {}, thumbs, TH, pins='')
assert sorted(' '.join(n).split()) == sorted(' '.join(rows).split()); a, b = s.last; assert b > a and math.isfinite(b); print(f'ok   moving letters: {a:.1f} -> {b:.1f}')
