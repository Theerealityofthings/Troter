#!/usr/bin/env python3
"""Compare a Tetra result with Gallium, chog-v2, Opal, Eclipse, Cure and Amber on the same board.

    python3 compare.py results/<run>/phase2.json [rank]     # rank 1 = best (default)
    python3 compare.py results/<run>/partial/3.json

Writes compare_<run>_<rank>.png (both layouts drawn on the board + a stats table)
and prints the table. The reference layouts are scored as their authors designed them.
"""
import os, sys, json, glob
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault('TETRA_CORPUS', 'iweb10m')
os.environ.setdefault('TETRA_SPLAY', '1')       # T7: the same board model as the search (it ran without splay)
os.environ.setdefault('TETRA_PINKY_ALT', '1')
import driver as d, geo
from search_all import unclean

PLAIN = {'magic': {}, 'adapt': {}, 'chiral': False, 'thumb': {}, 'mswap': {}}
# Layouts we compare against, scored as their authors designed them (Magic repeats unless listed).
# chog-v2 by lenchog (akl.gg); its four combos (dg e; lr oa) are left out (Tetra uses no combos).
REF = {
    # name: (rows, magic rules, adaptive swaps {(after, key): types}, Magic on a thumb?)
    # 10-token rows are standard 3x10 layouts widened onto Tetra's 18 keys; 12-token rows are
    # already placed (outer pinky column at both ends). From akl.gg, as their authors posted them.
    'Gallium': (["b l d c v j f o u ,", "n r t s g y h a e i", "x q m w z k p ' ; ."], {}, {}, True),
    # chog-v2 (lenchog); its combos dg e; lr oa are left out (Tetra uses no combos), and its
    # Magic-after-Space = Shift rule too (Shift sits beside Magic on the same thumb here)
    'chog-v2': (["x k l c p z y o h ,", "n t r d m ' s a e i", "b v j g w q f u ; ."],
                {'a': 'u', 'b': 'l', 'g': 'l', 'h': 'e', 'm': 'p', 'o': 'u', 'r': 'l', 'u': 'a',
                 'w': 'l', 'y': 's', "'": 's'}, {}, True),
    # opal (zak.7): its Magic key is a finger key (left top, middle finger)
    'Opal': (["- b f @ p w ' . u o y ?", '" n s t d g k r e a i ;', ": q v c m x l h , z j /"],
             {"'": 'r', 'a': 'y', 'h': 'r', 'i': 'k', 'j': 'o', 'k': 'e', 'r': 'l', 'u': "'", 'y': 'e'},
             {("'", 'l'): 'f', ("'", 'f'): 'l', ('j', 'n'): 'u', ('j', 'u'): 'n',
              ('u', 'e'): 'o', ('u', 'o'): 'e', ('y', ','): 'u', ('y', 'u'): ','}, False),
    # eclipse (duodeath): extra key at the right top outer pinky edge
    'Eclipse': (["- b f r l v j g o u . ,", "! n s h t d c y a e i :", "\" z x k m q p w ' ; ? /"], {}, {}, True),
    # cure (deeroh): its second extra right-top key (-) does not fit Tetra, moved to a spare key
    'Cure': (["- b l d m v ' f o u j ,", "! n r t s g y h a e i :", "; x q c w z k p . \" ? /"], {},
             {('p', 'h'): 'n', ('p', 'n'): 'h', ('s', 'c'): 'd', ('s', 'd'): 'c',
              ('u', 'e'): 'o', ('u', 'o'): 'e'}, True),
    # amber (nathrema, akl.gg, the version the user sent 21 Dec): E on the thumb with Magic and Shift,
    # Space on the other thumb, as Tetra's thumbs are. Placed by finger column: ' and y on the right
    # inner column, , and . on the right outer pinky column. Its io combo is left out (Tetra uses no
    # combos); its six adaptive swaps work both ways.
    'Amber': (["< b p m f z > j o u k ,", "| n t s d g ' r i a h .", "& q v c w { y l / ; x }"],
              {"'": 'r', 'a': 'u', 'h': ',', 'i': 'o', 'k': 'i', 'u': 'a', 'y': "'"},
              {('a', 'y'): 'e', ('a', 'e'): 'y', ('e', 'e'): 'u', ('e', 'u'): 'e',
               ('i', 'k'): 'h', ('i', 'h'): 'k', ('l', 'y'): 'h', ('l', 'h'): 'y',
               ('n', 'g'): 'w', ('n', 'w'): 'g', ('r', 'y'): 'h', ('r', 'h'): 'y'}, True,
              {'x': 'e', 'xa': True, 'xb': False, 'xf': False}),
}


def load_result(path, rank):
    J = json.load(open(path))
    rows = J if isinstance(J, list) else [J]
    rows = sorted(rows, key=lambda r: -r['score'])
    return rows[rank - 1]


def stats(rows, rules, tag, thumb_magic=True):
    if thumb_magic:
        d.write_layout(tag, rows, 0, rules)
    else:   # Magic sits on a finger key: no Magic on the thumbs
        th = d.thumbs_for(0, rules)
        th = [[('skip' if k == '@' else k) for k in t] for t in th]
        json.dump(d.mk.layout(d.rows_for(rows, rules), th), open(f'{d.M}/data/layouts/{tag}.jsonc', 'w'), indent=1)
    I_ = d.keyinfo(rows)
    nm_ = d.write_corpus(rules, I_, 0); d.set_corpus(nm_)
    o = d.run(f'json {tag}')
    J = json.loads(o[o.index('{'):o.rindex('}') + 1])
    out = {}
    for k, v in J.items():
        for s in v:
            out[s['Id']] = s['Value']
    # T5: new Shift presses for Shift symbols (a chord, outside the typed text): their share and charge
    sp_ = {s_: b_ for s_, b_ in (rules.get('shiftp') or {}).items() if b_ in I_ and s_ not in I_}
    out['shifthold'] = d.shift_hold_pct(dict(rules, shiftp=sp_), d.RAW_CASE) if (d.T3 and sp_) else 0.0
    out['perpress'] = d.score(tag) + d.shift_hold_adj(rules, I_); out['score'] = d.whole_score(out['perpress'], rules, I_, nm_)
    out['far2'], out['run4'], out['run5'], out['rollsf'] = d.flow(I_, nm_)
    out['ruleprice'] = d.rule_price(rules) if d.T3 else 0.0
    k_, a_, b_ = d.press_info(rules, I_, nm_) if d.T3 else (1, 0, 0); out['saved'] = 100 * (1 - k_); out['thumbA'] = a_; out['thumbB'] = b_
    # as a conventional analyzer counts it: every key always pressed by its own finger
    out['rawsfb'] = out.get('usfb', 0) + out.get('asfb', 0) + out.get('ksfb', 0)
    import collections
    global _FREQ
    if '_FREQ' not in globals():
        _FREQ = collections.Counter(ch for ch in d.RAW if ch.isalpha() or ch in ".,'")
    tot = sum(_FREQ.values())
    out['homerow'] = 100 * sum(_FREQ[t] for t in rows[1].split()[1:11]) / tot   # T6: the pinky alt keys are not home row
    return out


LINES = [  # (label, stat id, better: +1 higher / -1 lower, format)
    ('Score (higher is better)', 'score', 1, '{:.2f}'),
    ('  score per key press, as in T11', 'perpress', 1, '{:.2f}'),
    ('  key presses saved', 'saved', 1, '{:.2f}%'),
    ('  Magic thumb / Space thumb, presses per 100 characters', ('thumbA', 'thumbB'), 0, '{:.1f} / {:.1f}'),
    ('Same-finger pairs left (after alt-fingering)', 'sfb', -1, '{:.2f}%'),
    ('Same-finger pairs avoided by alt-fingering', 'asfb', 0, '{:.2f}%'),
    ('Same-finger pairs, conventional count (no alt-fingering)', 'rawsfb', -1, '{:.2f}%'),
    ('Same-finger skips left (1 key between)', 'sfs', -1, '{:.2f}%'),
    ('Lateral stretches', 'lsb', -1, '{:.2f}%'),
    ('Full scissors (AKL definition)', 'fullscissor', -1, '{:.3f}%'),
    ('Scissors, all vertical', 'vsb', -1, '{:.2f}%'),
    ('Rolls (letters only)', 'rollnothumbs', 1, '{:.1f}%'),
    ('  inward 2-key', 'inroll2nothumbs', 1, '{:.1f}%'),
    ('  outward 2-key', 'outroll2nothumbs', 0, '{:.1f}%'),
    ('Rolls (incl. Space & Magic)', 'roll', 1, '{:.1f}%'),
    ('Hand alternation (incl. thumbs)', 'alt', 1, '{:.1f}%'),
    ('Redirects (letters only)', 'redirectnothumbs', -1, '{:.2f}%'),
    ('  weak (no index)', 'redirectweak', -1, '{:.2f}%'),
    ('Pinky off home row', 'offpinky', -1, '{:.2f}%'),
    ('Pinky/ring curl', 'pinkyringcurl', -1, '{:.2f}%'),
    ('Inward minus outward pairs', 'inpair', 1, '{:.2f}%'),
    ('New Shift presses for Shift symbols', 'shifthold', -1, '{:.3f}%'),
    ('Home row share of letters', 'homerow', 1, '{:.1f}%'),
    ('Reach (avg distance from home, u x100)', 'reach', -1, '{:.1f}'),
    ('Left / right hand', ('lefthand', 'righthand'), 0, '{:.1f} / {:.1f}'),
    ('Pinky  L / R', ('afu-LP', 'afu-RP'), -1, '{:.1f} / {:.1f}'),
    ('Ring   L / R', ('afu-LR', 'afu-RR'), 0, '{:.1f} / {:.1f}'),
    ('Middle L / R', ('afu-LM', 'afu-RM'), 0, '{:.1f} / {:.1f}'),
    ('Index  L / R', ('afu-LI', 'afu-RI'), 0, '{:.1f} / {:.1f}'),
]


def fmt(S, key, f):
    if isinstance(key, tuple):
        return f.format(*(S.get(k, 0) for k in key))
    return f.format(S.get(key, 0))


def main():
    path = sys.argv[1]
    rank = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    R = load_result(path, rank)
    g = R['g']
    geo.STEP = 0.25; geo.SHARE_MM = R.get('share', 10.7)
    # 16-key board results carry dead characters on the removed keys
    geo.KEYS16 = any(t in geo.DEAD_CH for r in R['rows'] for t in r.split())
    # Tetra 3-key thumbs: the thumb setup travels with the board (g[3])
    d.T3 = json.loads(g[3]) if len(g) > 3 and g[3] else None
    geo.set_board18(g[0], tuple(g[1]), tuple(g[2]))
    rules = unclean(R['rules'])
    if geo.KEYS16:
        # a result from a board without the pinky alt keys: put the symbols this board gives keys to
        # (" ?) on them, as the T5 starting layouts do (a no-op for a result made on this board)
        R['rows'] = geo.apply_dead(R['rows'])
    ours = stats(R['rows'], rules, 'cmp_o')
    if d.T3 and (d.T3.get('x') or any(d.mirrored(d.T3)) or d.T3.get('dup')):
        # the others get the same thumb keys (Shift, Magic, Enter, Space), without a thumb letter
        # or a second letter key
        d.T3 = dict(d.T3, x=None, dup=None, m=None, mode='opp')
        geo.set_board18(g[0], tuple(g[1]), tuple(g[2]))
    others = {}
    T3_plain = d.T3
    for name, (base, magic, adapt, thumb_magic, *t3o) in REF.items():
        # a reference with its own thumb letter (Amber's E) keeps it on the same thumb keys
        d.T3 = dict(T3_plain, **t3o[0]) if (t3o and T3_plain) else T3_plain
        geo.set_board18(g[0], tuple(g[1]), tuple(g[2]))
        rw = base if len(base[0].split()) == 12 else geo.widen(base)
        if geo.KEYS16:
            rw = geo.apply_dead(rw)
        # T5: on this board a reference keeps . , ' - as its punctuation keys; it stacks the same
        # Shift symbols on them, each on the key that suits it best (the search done for ours)
        ref_rules = unclean(dict(PLAIN, magic=magic, adapt={''.join(k): v for k, v in adapt.items()}))
        fn = None if thumb_magic else (lambda rw_, r_, t='cmps_' + name[:2].lower(): stats(rw_, r_, t, False)['score'])
        rw, ref_rules, _ = d.best_shiftp(rw, ref_rules, tag='cmps', log=lambda *x: None, score_fn=fn)
        others[name] = (rw, stats(rw, ref_rules, 'cmp_' + name[:2].lower(), thumb_magic))
    d.T3 = T3_plain
    geo.set_board18(g[0], tuple(g[1]), tuple(g[2]))
    names = {-2: '1/2 key toward pinky', -1: '1/4 key toward pinky', 0: 'straight',
             1: '1/4 key toward index', 2: '1/2 key toward index'}
    board = f"TOP {names.get(g[1][0], g[1][0])} | BOTTOM {names.get(g[2][0], g[2][0])}"
    if len(g[1]) == 12 and (g[1][0], g[2][0]) != (g[1][6], g[2][6]):
        board = (f"LEFT top {names.get(g[1][0], g[1][0])}, bottom {names.get(g[2][0], g[2][0])} | "
                 f"RIGHT top {names.get(g[1][6], g[1][6])}, bottom {names.get(g[2][6], g[2][6])}")
    if len(g) > 3 and g[3]:
        from search_all import t3_label
        board += '\n' + t3_label(g[3])
    print(board)
    refs = list(REF)
    print(f"{'':46s}{'Tetra':>12s}" + ''.join(f'{n:>12s}' for n in refs))
    table = []
    lines = list(LINES)
    if len(g) > 3 and g[3]:
        lines[1:1] = [('Same-thumb pairs (thumb keys back to back)', 'tsfb', -1, '{:.2f}%'),
                      ('Same-thumb skips (1 key between)', 'tsfs', -1, '{:.2f}%'),
                      ('Thumb reach (avg distance from middle key, u x100)', 'thumbreach', -1, '{:.1f}')]
    for label, key, better, f in lines:
        vals = [fmt(ours, key, f)] + [fmt(others[n][1], key, f) for n in refs]
        print(f'{label:46s}' + ''.join(f'{v:>12s}' for v in vals))
        best = None
        if better and not isinstance(key, tuple):
            allv = [ours.get(key, 0)] + [others[n][1].get(key, 0) for n in refs]
            top = max(allv) if better > 0 else min(allv)
            best = [i for i, v in enumerate(allv) if abs(v - top) < 1e-9]
        table.append((label, vals, best))
    draw(R, ours, others, table, board, path, rank)


def draw(R, ours, others, table, board, path, rank):
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch
    g = R['g']
    if len(g[1]) == 12:   # each hand its own stagger
        rowsL = geo.board18(g[0], tuple(g[1][:6]), tuple(g[2][:6]))
        rowsR = geo.board18(g[0], tuple(g[1][6:]), tuple(g[2][6:]))
    else:
        rowsL = rowsR = geo.board18(g[0], tuple(g[1]), tuple(g[2]))
    FC = {0: '#c75b7a', 1: '#d99a3e', 2: '#5b8fc7', 3: '#4fa36b', 6: '#4fa36b', 7: '#5b8fc7', 8: '#d99a3e', 9: '#c75b7a'}
    fig = plt.figure(figsize=(16, 20))
    def kb(ax, L, title):
        ax.set_aspect('equal'); ax.axis('off'); GAP = 45
        for r in range(3):
            toks = L[r].split()
            for c in range(12):
                if c < 6:
                    x, y = rowsL[r][c]
                else:
                    x, y = rowsR[r][11 - c]; x = 2*(88.52+8.4) + GAP - x
                w = 14.75 if (c <= 1 or c >= 10) else 16.75
                if toks[c] in geo.DEAD_CH:
                    continue   # key removed on this board
                f = int(d.FING[r][c])
                ax.add_patch(FancyBboxPatch((x-w/2, y-7.4), w, 14.75, boxstyle='round,pad=0,rounding_size=1.8',
                                            fc=FC[f]+'33', ec=FC[f], lw=1.3))
                t = toks[c]
                ax.text(x, y+0.5, t, ha='center', va='center', fontsize=15 if t.isalpha() else 11,
                        weight='bold' if t.isalpha() else 'normal', color='#222' if t.isalpha() else '#777')
        ax.set_xlim(-12, 2*(88.52+8.4)+GAP+12); ax.set_ylim(40, -16); ax.set_title(title, fontsize=12)

    refs = list(REF)
    boards = [(R['rows'], 'Tetra (this run)')] + [(others[n][0], n) for n in refs]
    for i, (L, t) in enumerate(boards):
        kb(fig.add_axes([0.02 + 0.49*(i % 2), 0.865 - 0.095*(i // 2), 0.47, 0.088]), L, t)
    rl = R['rules']
    rtxt = ('Magic: ' + ', '.join(f'{a}→{b}' for a, b in sorted(rl.get('magic', {}).items())) + ' (otherwise repeat)\n'
            + 'Adaptive: ' + ', '.join(f'{k}→{k[0]}{v}' for k, v in list(rl.get('adapt', {}).items())[:14])
            + (' …' if len(rl.get('adapt', {})) > 14 else '') + '\n'
            + 'Magic-swaps: ' + (', '.join(f'{k}:{v}' for k, v in rl.get('mswap', {}).items()) or 'none')
            + '\n2-letter Magic (after these 2 letters Magic types): ' + (', '.join(f'{k}·Magic→{v}' for k, v in rl.get('magic2', {}).items()) or 'none')
            + '   2-letter swaps (after these 2 letters the two keys trade): ' + (', '.join(f'{k[:2]}: {k[2]}↔{v}' for k, v in list(rl.get('adapt2', {}).items())[::2]) or 'none'))
    fig.text(0.5, 0.5, 'Tetra rules — ' + rtxt.replace('\n', '   |   '), ha='center', va='top', fontsize=8.5, color='#333', wrap=True)
    ax = fig.add_axes([0.02, 0.01, 0.96, 0.47]); ax.axis('off')
    cols = ['', 'Tetra'] + refs
    cell = [[lab] + vals for lab, vals, _ in table]
    tb = ax.table(cellText=cell, colLabels=cols, loc='upper center', cellLoc='right', colLoc='right',
                  colWidths=[0.3] + [0.7/(len(cols)-1)]*(len(cols)-1))
    tb.auto_set_font_size(False); tb.set_fontsize(10); tb.scale(1, 1.4)
    for i, (lab, vals, best) in enumerate(table, start=1):
        tb[i, 0].set_text_props(ha='left'); tb[i, 0]._loc = 'left'
        for j in (best or []):
            tb[i, j + 1].set_facecolor('#d9efdf')
    for j in range(len(cols)):
        tb[0, j].set_text_props(weight='bold')
    fig.suptitle(f'Tetra vs Gallium, chog-v2, Opal, Eclipse, Cure and Amber — board: {board}\nAll scored on the same board with the same English text; '
                 'the others as their authors designed them (their own Magic and adaptive rules, no combos). Green = best on that line.',
                 fontsize=12, y=0.995)
    run = os.path.basename(os.path.dirname(os.path.abspath(path))).replace('partial', '')
    out = os.path.join(HERE, f'compare_{run or "x"}_{rank}.png')
    fig.savefig(out, dpi=90)
    print('saved', out)


if __name__ == '__main__':
    main()
