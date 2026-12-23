#!/usr/bin/env python3
"""Tetra T5: typing times from the 136M-keystroke dataset (Dhakal, Feit, Kristensson & Oulasvirta,
"Observations on Typing from 136 Million Keystrokes", CHI 2018, doi:10.1145/3173574.3174220),
read straight out of Keystrokes.zip (nothing is unzipped).

    python3 ~/Downloads/Tetra_T5/typing_times.py ~/Downloads/Keystrokes.zip

Writes small tables to ~/Downloads/Tetra_T5/typing_data_v3/ (Claude fits the weights from them). v3 adds the
typists on QWERTZ, AZERTY and Dvorak (letters and Space only for them): the same letter on another key separates
a key's position from how familiar its letter is. v2 splits
every table by the typist's speed (fast / mid / slow by their median interval), keyboard (laptop / full /
other) and error rate (low <= 1% / high), so each result can be checked on the cleanest typists alone:
  probe.txt      the zip's layout, the metadata header and the first lines of one keystroke file
  summary.json   how many typists and sentences were used, and why the others were left out
  bigrams.csv    per fold (typists split 10 ways by id) and group, per pair of keys in a row and whether the
                 second was typed with Shift held: n, sum and sum of squares of
                 log(interval / that typist's median interval), and the sum of the intervals in ms
  trigrams.csv   per fold and speed group, per three keys in a row (no Shift): n, sums for log(1st-to-3rd time /
                 typist median), its square, log(2nd-to-3rd interval / typist median), and 1st-to-3rd ms
Who is used: QWERTY typists who type with 9-10 fingers and took a typing course (the closest to
touch typing the metadata allows), on a physical keyboard. Which sentences: typed with no
Backspace and no Caps Lock, final text equal to the sentence. Intervals over 3 s (pauses) are
left out. Options: --workers N (default: all cores but one), --limit N (only N typists, a quick
test), --no-filter (every typist), --out DIR.
"""
import sys, os, io, csv, json, math, time, zipfile, argparse, collections
import multiprocessing as mp

KEYNAME = {' ': 'SP', ',': 'COMMA', '.': 'DOT', "'": 'APOS', ';': 'SEMI', '/': 'SLASH', '-': 'DASH'}
# JavaScript key codes -> the key (US QWERTY); 59 and 173 are Firefox's codes for ; and -
KC = {32: ' ', 188: ',', 190: '.', 222: "'", 186: ';', 59: ';', 191: '/', 189: '-', 173: '-'}
for _c in range(65, 91):
    KC[_c] = chr(_c).lower()
SHIFT_KC, BKSP_KC, CAPS_KC = 16, 8, 20
# a typed character -> its key, for rows whose key code can't be read
CH = {'"': "'", '?': '/', ':': ';', '<': ',', '>': '.', '_': '-'}
MAX_MS = 3000.0
FOLDS = 10
LAYOUTS = ('qwerty', 'qwertz', 'azerty', 'dvorak')


def keyname(k):
    return KEYNAME.get(k, k)


def find_cols(header):
    h = [c.strip().upper() for c in header]
    def col(*names):
        for n in names:
            if n in h:
                return h.index(n)
        return None
    return dict(pid=col('PARTICIPANT_ID'), sec=col('TEST_SECTION_ID'), sent=col('SENTENCE'),
                inp=col('USER_INPUT'), kid=col('KEYSTROKE_ID'), press=col('PRESS_TIME'),
                rel=col('RELEASE_TIME'), letter=col('LETTER', 'KEY'), code=col('KEYCODE', 'KEY_CODE'))


def classify(letter, code):
    """(kind, key): kind is 'shift', 'bksp', 'caps', 'key' or 'other'."""
    try:
        kc = int(float(code)) if code not in (None, '') else None
    except ValueError:
        kc = None
    L = (letter or '')
    U = L.strip().upper()
    if kc == SHIFT_KC or U == 'SHIFT':
        return 'shift', None
    if kc == BKSP_KC or U in ('BKSP', 'BACKSPACE'):
        return 'bksp', None
    if kc == CAPS_KC or U in ('CAPS_LOCK', 'CAPSLOCK', 'CAPS'):
        return 'caps', None
    if kc in KC:
        return 'key', KC[kc]
    if len(L) == 1:
        c = L.lower()
        if c.isalpha() and c.isascii():
            return 'key', c
        if c in KEYNAME:
            return 'key', c
        if c in CH:
            return 'key', CH[c]
    return 'other', None


_ZF = None
_META = {}


def _init(zpath, meta):
    global _ZF, _META
    _ZF = zipfile.ZipFile(zpath)
    _META = meta or {}


def speed_group(norm):
    return 'fast' if norm < 115 else ('mid' if norm <= 150 else 'slow')


def _new_agg():
    return dict(bi=collections.defaultdict(lambda: [0, 0.0, 0.0, 0.0]),
                tri=collections.defaultdict(lambda: [0, 0.0, 0.0, 0.0, 0.0]),
                cnt=collections.Counter(), norms=[])


def process_file(name, agg):
    cnt = agg['cnt']
    with _ZF.open(name) as fh:
        lines = io.TextIOWrapper(fh, encoding='utf-8', errors='replace').read().split('\n')
    if not lines or not lines[0].strip():
        cnt['files_empty'] += 1
        return
    header = lines[0].rstrip('\r').split('\t')
    C = find_cols(header)
    if C['press'] is None or (C['letter'] is None and C['code'] is None):
        cnt['files_no_columns'] += 1
        return
    trials = collections.OrderedDict()
    pid = None
    for ln in lines[1:]:
        ln = ln.rstrip('\r')
        if not ln:
            continue
        f = ln.split('\t')
        if len(f) < len(header):
            cnt['rows_short'] += 1
            continue
        try:
            t = float(f[C['press']])
            r = float(f[C['rel']]) if C['rel'] is not None and f[C['rel']] not in ('', 'NULL') else t
        except ValueError:
            cnt['rows_bad_time'] += 1
            continue
        if pid is None and C['pid'] is not None:
            pid = f[C['pid']]
        sec = f[C['sec']] if C['sec'] is not None else '0'
        kind, key = classify(f[C['letter']] if C['letter'] is not None else '',
                             f[C['code']] if C['code'] is not None else None)
        kid = f[C['kid']] if C['kid'] is not None else '0'
        try:
            kid = int(kid)
        except ValueError:
            kid = 0
        T = trials.get(sec)
        if T is None:
            T = trials[sec] = dict(rows=[], ok=True,
                                   same=(C['sent'] is None or C['inp'] is None
                                         or f[C['sent']].strip() == f[C['inp']].strip()))
        if kind in ('bksp', 'caps'):
            T['ok'] = False
        T['rows'].append((t, kid, kind, key, r))
    if pid is None:
        pid = os.path.basename(name).split('_')[0]
    try:
        fold = int(''.join(ch for ch in pid if ch.isdigit()) or '0') % FOLDS
    except ValueError:
        fold = 0
    seqs = []
    for sec, T in trials.items():
        cnt['trials'] += 1
        if not T['ok']:
            cnt['trials_with_bksp_or_caps'] += 1
            continue
        if not T['same']:
            cnt['trials_text_differs'] += 1
            continue
        rows = sorted(T['rows'], key=lambda x: (x[0], x[1]))
        shifts = [(t, r) for t, _, kind, _, r in rows if kind == 'shift']
        seq = []
        for t, _, kind, key, r in rows:
            if kind == 'shift':
                continue
            held = any(a <= t <= b for a, b in shifts)
            seq.append((key if kind == 'key' else None, t, 1 if held else 0))
        cnt['trials_used'] += 1
        seqs.append(seq)
    # the typist's median interval between two unshifted keys (to put fast and slow typists on one scale)
    ik = [s[i + 1][1] - s[i][1] for s in seqs for i in range(len(s) - 1)
          if s[i][0] and s[i + 1][0] and not s[i][2] and not s[i + 1][2] and 0 < s[i + 1][1] - s[i][1] <= MAX_MS]
    if len(ik) < 50:
        cnt['typists_too_few_intervals'] += 1
        return
    ik.sort()
    norm = ik[len(ik) // 2]
    if norm <= 0:
        return
    agg['norms'].append(norm)
    cnt['typists_used'] += 1
    kb, er, lay = _META.get(pid, ('?', '?', 'qwerty'))
    sg = speed_group(norm)
    cnt['typists_' + sg] += 1
    cnt['typists_kb_' + kb] += 1
    cnt['typists_err_' + er] += 1
    cnt['typists_layout_' + lay] += 1
    if lay != 'qwerty':
        # punctuation key codes differ by layout: only letters and Space are used for these typists
        seqs = [[(k if (k == ' ' or (k is not None and k.isalpha())) else None, t, h) for k, t, h in sq] for sq in seqs]
    lg = math.log
    bi, tri = agg['bi'], agg['tri']
    for s in seqs:
        n = len(s)
        for i in range(n - 1):
            a, b = s[i], s[i + 1]
            if not a[0] or not b[0] or a[2]:
                continue
            dt = b[1] - a[1]
            if dt <= 0 or dt > MAX_MS:
                cnt['intervals_out_of_range'] += 1
                continue
            x = lg(dt / norm)
            e = bi[(fold, lay, sg, kb, er, a[0], b[0], b[2])]
            e[0] += 1; e[1] += x; e[2] += x * x; e[3] += dt
            if i + 2 < n:
                c = s[i + 2]
                if not c[0] or b[2] or c[2]:
                    continue
                d2 = c[1] - b[1]
                if d2 <= 0 or d2 > MAX_MS:
                    continue
                d13 = c[1] - a[1]
                y = lg(d13 / norm)
                z = lg(d2 / norm)
                e = tri[(fold, lay, sg, a[0], b[0], c[0])]
                e[0] += 1; e[1] += y; e[2] += y * y; e[3] += z; e[4] += d13


def work(names):
    agg = _new_agg()
    for nm in names:
        try:
            process_file(nm, agg)
        except Exception as ex:   # one broken file must not stop the run
            agg['cnt']['files_error'] += 1
            agg['cnt']['error: ' + type(ex).__name__] += 1
    return dict(bi=dict(agg['bi']), tri=dict(agg['tri']), cnt=agg['cnt'], norms=agg['norms'])


def read_meta(zf, names):
    meta = [n for n in names if 'metadata' in os.path.basename(n).lower() and n.lower().endswith('.txt')]
    if not meta:
        return None, None, []
    with zf.open(meta[0]) as fh:
        txt = io.TextIOWrapper(fh, encoding='utf-8', errors='replace').read()
    rows = [r.rstrip('\r').split('\t') for r in txt.split('\n') if r.strip()]
    return meta[0], [c.strip().upper() for c in rows[0]], rows[1:]


def select(header, rows, no_filter):
    """Ids of the typists to use, and the counts behind the choice."""
    info = {}
    def col(n):
        return header.index(n) if n in header else None
    ci = {k: col(k) for k in ('PARTICIPANT_ID', 'LAYOUT', 'FINGERS', 'HAS_TAKEN_TYPING_COURSE', 'KEYBOARD_TYPE')}
    for k in ('LAYOUT', 'FINGERS', 'HAS_TAKEN_TYPING_COURSE', 'KEYBOARD_TYPE'):
        if ci[k] is not None:
            info['values_' + k] = collections.Counter(r[ci[k]].strip() for r in rows if len(r) > ci[k]).most_common(15)
    if ci['PARTICIPANT_ID'] is None:
        return None, info
    keep = {}
    why = collections.Counter()
    ck, ce = col('KEYBOARD_TYPE'), col('ERROR_RATE')
    for r in rows:
        r = r + [''] * (len(header) - len(r))
        pid = r[ci['PARTICIPANT_ID']].strip()
        if not pid:
            why['no_id'] += 1
            continue
        if not no_filter:
            lay = r[ci['LAYOUT']].strip().lower() if ci['LAYOUT'] is not None else 'qwerty'
            if lay not in LAYOUTS:
                why['other_layout'] += 1; continue
            if ci['FINGERS'] is not None:
                fv = r[ci['FINGERS']].strip().replace(' ', '')
                if not (fv.startswith('9') or fv == '10'):
                    why['fewer_than_9_fingers'] += 1; continue
            if ci['HAS_TAKEN_TYPING_COURSE'] is not None and \
                    r[ci['HAS_TAKEN_TYPING_COURSE']].strip().lower() not in ('1', 'true', 'yes', 'y'):
                why['no_typing_course'] += 1; continue
            if ci['KEYBOARD_TYPE'] is not None and any(
                    w in r[ci['KEYBOARD_TYPE']].strip().lower() for w in ('screen', 'touch', 'tablet', 'phone', 'mobile')):
                why['not_a_physical_keyboard'] += 1; continue
        kbv = r[ck].strip().lower() if ck is not None else '?'
        kbv = kbv if kbv in ('laptop', 'full') else 'other'
        try:
            erv = 'low' if float(r[ce]) <= 1.0 else 'high'
        except (TypeError, ValueError, IndexError):
            erv = '?'
        lv = r[ci['LAYOUT']].strip().lower() if ci['LAYOUT'] is not None else 'qwerty'
        keep[pid] = (kbv, erv, lv if lv in LAYOUTS else 'qwerty')
    info['left_out'] = dict(why)
    info['selected'] = len(keep)
    return keep, info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('zip')
    ap.add_argument('--out', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'typing_data_v3'))
    ap.add_argument('--workers', type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--no-filter', action='store_true')
    a = ap.parse_args()
    t0 = time.time()
    os.makedirs(a.out, exist_ok=True)
    zf = zipfile.ZipFile(os.path.expanduser(a.zip))
    names = zf.namelist()
    ks = [n for n in names if n.lower().endswith('_keystrokes.txt')]
    probe = [f'{len(names)} files in the zip, {len(ks)} keystroke files', 'first names:'] + names[:12]
    mname, mhead, mrows = read_meta(zf, names)
    probe += ['', f'metadata file: {mname}', 'header: ' + '\t'.join(mhead or [])]
    probe += ['\t'.join(r) for r in mrows[:3]]
    if ks:
        with zf.open(ks[0]) as fh:
            first = io.TextIOWrapper(fh, encoding='utf-8', errors='replace').read().split('\n')[:15]
        probe += ['', f'first lines of {ks[0]}:'] + first
    open(os.path.join(a.out, 'probe.txt'), 'w').write('\n'.join(probe) + '\n')
    print('\n'.join(probe[:3]), flush=True)
    summary = dict(version=3, zip=os.path.basename(a.zip), files=len(names), keystroke_files=len(ks), metadata=mname)
    if mhead:
        keep, info = select(mhead, mrows, a.no_filter)
        summary.update(info)
    else:
        keep = None
        summary['note'] = 'no metadata file found: every typist used'
    if keep is not None:
        ks = [n for n in ks if os.path.basename(n).split('_')[0] in keep]
    meta = keep or {}
    if a.limit:
        ks = ks[:a.limit]
    summary['files_to_read'] = len(ks)
    print(f'{len(ks)} typists to read with {a.workers} workers ...', flush=True)
    if not ks:
        summary['error'] = 'no keystroke files selected (see the values_* lists for what the metadata holds)'
        json.dump(summary, open(os.path.join(a.out, 'summary.json'), 'w'), indent=1)
        sys.exit('No typists selected: see typing_data/summary.json')
    chunks = [ks[i:i + 200] for i in range(0, len(ks), 200)]
    bi = collections.defaultdict(lambda: [0, 0.0, 0.0, 0.0])
    tri = collections.defaultdict(lambda: [0, 0.0, 0.0, 0.0, 0.0])
    cnt = collections.Counter()
    norms = []
    with mp.Pool(a.workers, initializer=_init, initargs=(os.path.expanduser(a.zip), meta)) as pool:
        for j, res in enumerate(pool.imap_unordered(work, chunks)):
            for k, v in res['bi'].items():
                e = bi[k]
                for i in range(4): e[i] += v[i]
            for k, v in res['tri'].items():
                e = tri[k]
                for i in range(5): e[i] += v[i]
            cnt.update(res['cnt'])
            norms += res['norms']
            if (j + 1) % 20 == 0 or j + 1 == len(chunks):
                print(f'  {j + 1}/{len(chunks)} chunks, {cnt["typists_used"]} typists used, '
                      f'{time.time() - t0:.0f} s', flush=True)
    with open(os.path.join(a.out, 'bigrams.csv'), 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['fold', 'layout', 'speed', 'keyboard', 'errors', 'k1', 'k2', 'shift2', 'n', 'sum_log', 'sum_log2', 'sum_ms'])
        for (fo, lay, sg, kb, er, k1, k2, s2), e in sorted(bi.items()):
            w.writerow([fo, lay, sg, kb, er, keyname(k1), keyname(k2), s2, e[0], round(e[1], 6), round(e[2], 6), round(e[3], 1)])
    with open(os.path.join(a.out, 'trigrams.csv'), 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['fold', 'layout', 'speed', 'k1', 'k2', 'k3', 'n', 'sum_log13', 'sum_log13_2', 'sum_log23', 'sum_ms13'])
        for (fo, lay, sg, k1, k2, k3), e in sorted(tri.items()):
            w.writerow([fo, lay, sg, keyname(k1), keyname(k2), keyname(k3), e[0], round(e[1], 6), round(e[2], 6),
                        round(e[3], 6), round(e[4], 1)])
    norms.sort()
    q = lambda p: norms[min(len(norms) - 1, int(p * len(norms)))] if norms else None
    summary.update(counts=dict(cnt), typist_median_interval_ms=dict(p10=q(0.1), p50=q(0.5), p90=q(0.9)),
                   seconds=round(time.time() - t0))
    json.dump(summary, open(os.path.join(a.out, 'summary.json'), 'w'), indent=1)
    print(f'Done in {time.time() - t0:.0f} s: {cnt["typists_used"]} typists, {cnt["trials_used"]} sentences. '
          f'Tables in {a.out}', flush=True)


if __name__ == '__main__':
    main()
