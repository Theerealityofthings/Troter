import json, re, subprocess, sys, math, os, hashlib
from collections import Counter
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import mk
import os
M=os.environ.get('TETRA_MANA_DIR',os.path.join(os.path.dirname(os.path.abspath(__file__)),'build'))
ANSI=re.compile(r'\x1b\[[0-9;]*m')
CORPUS=os.environ.get('TETRA_CORPUS','monkeyracer')
RAW_CASE=open(M+'/data/corpus_raw/'+CORPUS,encoding='utf8',errors='ignore').read().replace('@',' ').replace('#',' ')
for _c in '<>|&{}[]': RAW_CASE=RAW_CASE.replace(_c,' ')   # dead keys (removed board positions)
for _c in '^$`_%': RAW_CASE=RAW_CASE.replace(_c,'')        # placeholders: Shift, Enter, thumb letter copies, finger duplicate
RAW=RAW_CASE.lower()
DEAD=''
SHARE_NEAR=10.7   # alt within this many mm counts as a shared key in reports and candidate scoring
def altd(tok):
    """Distance (mm) of the nearest alt finger in an altFingermap token, 99 if none."""
    if tok=='-': return 99
    ds=[float(t.split('@')[1]) if '@' in t else (17.0 if t.startswith('r') else 5.0) for t in tok.split('+')]
    return min(ds)
for a,b in (("’","'"),("‘","'"),("“",'"'),("”",'"')): RAW=RAW.replace(a,b); RAW_CASE=RAW_CASE.replace(a,b)
LETTERS=set('abcdefghijklmnopqrstuvwxyz')
RULECH=LETTERS|set(".,'-")   # characters rules can act on in the Tetra thumb setup (punctuation like letters)
N=len(RAW)
BI=Counter(RAW[i:i+2] for i in range(N-1))
DBL={c:BI[c+c]/N for c in LETTERS}
MONO=Counter(c for c in RAW if c in LETTERS)
# letters free for non-repeat magic outputs: doubled in under 0.1% of their uses
MONO.update(c for c in RAW if c in ".,'-")
LOWDBL=sorted(c for c in RULECH if MONO[c] and BI[c+c]/MONO[c] < 0.001)
# exception: 'ww' only shows up in WWE / WWF / WWII / www. web addresses, not in normal words
if 'w' not in LOWDBL: LOWDBL=sorted(LOWDBL+['w'])

def run(cmd):
    r=subprocess.run(['./tetra_mana',cmd],cwd=M,capture_output=True,text=True)
    return ANSI.sub('',r.stdout+r.stderr)

def set_corpus(name):
    p=M+'/config.jsonc'; s=open(p).read()
    s=re.sub(r'"corpus": "[^"]*"',f'"corpus": "{name}"',s); open(p,'w').write(s)

# ---------- geometry for the proxy ----------
FING=[l.split() for l in ["0 1 2 3 3 3 6 6 6 7 8 9","0 0 1 2 3 3 6 6 7 8 9 9","0 1 2 3 3 3 6 6 6 7 8 9"]]
ALT=[l.split() for l in ["- 0 1 2 - - - - 7 8 9 -","- - - - - - - - - - - -","- 0 1 2 - - - - 7 8 9 -"]]
PHYS=None
def keyinfo(rows):
    global PHYS
    lay=mk.layout(rows,[['skip']*3,['skip']*3]); PHYS=lay['physical']
    info={}
    for r,row in enumerate(rows):
        for c,ch in enumerate(row.split()):
            info[ch]=dict(f=int(FING[r][c]),alt=altd(ALT[r][c])<=SHARE_NEAR,reach=SHARE_NEAR<altd(ALT[r][c])<99,x=PHYS[r][c][0],y=PHYS[r][c][1],r=r)
    return info
def wsfb(a,b,I):
    A,B=I.get(a),I.get(b)
    if not A or not B or a==b or A['f']!=B['f']: return 0,False
    fp=2.5 if A['f'] in (0,9) else 1.3 if A['f'] in (1,8) else 1.0
    d=max(1.0,math.hypot(A['x']-B['x'],A['y']-B['y'])-0.15)
    return d*fp, (A['alt'] or B['alt'])
def hand(ch,I,space_side):
    if ch in I: return 0 if I[ch]['f']<=4 else 1
    return None

# ---------- corpus transform ----------
def transform(rules, I, space_side, raw=None):
    magic=rules.get('magic',{}); adapt=rules.get('adapt',{}); chiral=rules.get('chiral',False)
    magic2=rules.get('magic2',{})   # (x, y) -> z: after x then y, Magic types z (y is a rarely doubled letter)
    adapt2=rules.get('adapt2',{})   # (x, y, z) -> key: after x then y, that key types z (a swap: z's key types the key's letter)
    mswap=rules.get('mswap',{})   # A -> [C, X]: after A, Magic types C, key X repeats A, key C types X
    at_hand=1-space_side
    out=[]; prev=''; prev2=''; lastmagic=False
    for ch in (RAW if raw is None else raw):
        emit=ch
        if prev in LETTERS and not lastmagic:
            if prev in mswap:
                c_, x_ = mswap[prev]
                if ch==c_: emit='M'
                elif ch==prev: emit=x_
                elif ch==x_: emit=c_
                elif (prev,ch) in adapt: emit=adapt[(prev,ch)]
            elif prev in magic:
                if magic[prev]==ch: emit='M'
                elif (prev,ch) in adapt: emit=adapt[(prev,ch)]
            elif ch==prev: emit='M'
            elif (prev,ch) in adapt: emit=adapt[(prev,ch)]
            if magic2 and (prev2,prev) in magic2:
                # after this two-letter context Magic types the rule's letter; anything else
                # Magic would have typed here (a repeat, a one-letter Magic rule) uses its own key
                if ch==magic2[(prev2,prev)]: emit='M'
                elif emit=='M': emit=ch
            if adapt2 and (prev2,prev,ch) in adapt2: emit=adapt2[(prev2,prev,ch)]
        if emit=='M':
            emit='#' if (chiral and hand(prev,I,space_side)==at_hand) else '@'
            lastmagic=True
        else: lastmagic=False
        out.append(emit); prev2=prev; prev=ch
    return ''.join(out)

# ---------- Tetra thumbs: Shift + Magic + thumb letter on one thumb, Enter + Space + the same
# letter on the other; optional chiral duplicate of a letter on finger keys ----------
T3=None   # None, or dict(x=thumb letter or None, dup=duplicated finger letter or None,
          #               mode='opp'|'same', A=[3 of shift,magic,x], B=[3 of enter,space,x], aside=0|1,
          #               xa/xb: a copy of x on thumb A / thumb B (default both), xf: x also keeps its finger key)
def t3_copies(T):
    """(copy on thumb A, copy on thumb B, letter also on its finger key) for a thumb setup"""
    if not T or not T.get('x'): return (False, False, False)
    return (T.get('xa', True), T.get('xb', True), T.get('xf', False))
SHIFT,ENTER,XA,XB,DUPK='^','$','`','_','%'
_EMIT_CACHE={}
def t3_emissions(rules, raw):
    """What is typed for the text on the Tetra thumbs, before any copy is chosen (as one string):
    capitals become Shift + letter, line breaks Enter, Magic '@' with the rules as in transform().
    A capital that Magic would type is typed with its own key: the thumb holding Shift can't press
    Magic too. It depends only on the rules, so the last few results are kept."""
    ck=(json.dumps([sorted(rules.get('magic',{}).items()),sorted((''.join(k),v) for k,v in rules.get('adapt',{}).items()),
                    sorted((''.join(k),v) for k,v in rules.get('magic2',{}).items()),sorted((''.join(k),v) for k,v in rules.get('adapt2',{}).items()),
                    sorted((k,list(v)) for k,v in rules.get('mswap',{}).items())]),len(raw),raw[:64])
    if ck in _EMIT_CACHE: return _EMIT_CACHE[ck]
    out,held=_t3_emissions(rules, raw)
    res=(''.join(out),held)
    if len(_EMIT_CACHE)>=3: _EMIT_CACHE.pop(next(iter(_EMIT_CACHE)))
    _EMIT_CACHE[ck]=res
    return res

def _t3_emissions(rules, raw):
    # held[j] = 1 when key j is pressed while Shift is held: Shift is pressed once for a run of
    # capitals (US, THE) and held through it, as a typist does
    magic=rules.get('magic',{}); adapt=rules.get('adapt',{})
    magic2=rules.get('magic2',{}); adapt2=rules.get('adapt2',{}); mswap=rules.get('mswap',{})
    out=[]; held=bytearray(); prev=''; prev2=''; lastmagic=False; prevcap=False
    for ch0 in raw:
        if ch0=='\n':
            out.append(ENTER); held.append(0); prev2=prev; prev='\n'; lastmagic=False; prevcap=False; continue
        ch=ch0.lower()
        cap=ch!=ch0 and ch in LETTERS
        if cap and not prevcap:
            out.append(SHIFT); held.append(0)
        prevcap=cap
        emit=ch
        if prev in RULECH and not lastmagic:
            if prev in mswap:
                c_, x_ = mswap[prev]
                if ch==c_: emit='M'
                elif ch==prev: emit=x_
                elif ch==x_: emit=c_
                elif (prev,ch) in adapt: emit=adapt[(prev,ch)]
            elif prev in magic:
                if magic[prev]==ch: emit='M'
                elif (prev,ch) in adapt: emit=adapt[(prev,ch)]
            elif ch==prev: emit='M'
            elif (prev,ch) in adapt: emit=adapt[(prev,ch)]
            if magic2 and (prev2,prev) in magic2:
                if ch==magic2[(prev2,prev)]: emit='M'
                elif emit=='M': emit=ch
            if adapt2 and (prev2,prev,ch) in adapt2: emit=adapt2[(prev2,prev,ch)]
        if emit=='M' and cap: emit=ch
        if emit=='M':
            out.append('@'); lastmagic=True
        else:
            out.append(emit); lastmagic=False
        held.append(1 if cap else 0)
        prev2=prev; prev=ch
    return out,held

def transform_t3(rules, I, raw):
    """Corpus for the Tetra thumbs (see t3_emissions), with the two chiral keys: both copies of
    the thumb letter (one per thumb) and of the duplicated finger letter (one per hand) type the
    same letter, so the TYPIST picks the copy, knowing the keys around it (the rules decide what
    is typed, not which copy, so the whole sequence is known): first never the same thumb or
    finger as the key just before or just after, then preferably not the same as the key two
    before or two after (a skip), and otherwise the copy on the hand opposite to the last key
    ('opp') or on the same hand ('same')."""
    T=T3; x=T.get('x'); dup=T.get('dup'); mode=T.get('mode','opp'); aside=T.get('aside',0)
    es,held=t3_emissions(rules, raw)
    fing_of={k:v['f'] for k,v in I.items()}; hand_of={k:(0 if v['f']<=4 else 1) for k,v in I.items()}
    TA=('T',aside); TB=('T',1-aside)
    where={SHIFT:TA,'@':TA,XA:TA,ENTER:TB,' ':TB,XB:TB}
    side={SHIFT:aside,'@':aside,XA:aside,ENTER:1-aside,' ':1-aside,XB:1-aside}
    dupok=bool(dup) and dup in fing_of and DUPK in fing_of
    cps={}
    xa,xb,xf=t3_copies(T)
    if x:
        cps[x]=([(x,fing_of[x],hand_of[x])] if (xf and x in fing_of) else [])+([(XA,TA,aside)] if xa else [])+([(XB,TB,1-aside)] if xb else [])
        if not cps[x]: del cps[x]
    if dupok: cps[dup]=[(dup,fing_of[dup],hand_of[dup]),(DUPK,fing_of[DUPK],hand_of[DUPK])]
    handk=dict(hand_of); handk.update(side)
    def chiral_pass(seq):
        # chiral swaps {a: b}: two keys on different hands that trade letters by the hand that
        # pressed last: after a press by a's hand, a is typed with b's key and b with a's key, so a
        # is always typed by the other hand and b by the same hand (thumb presses count for their hand)
        cs=rules.get('cswap') or {}
        if not cs: return seq if isinstance(seq,str) else ''.join(seq)
        keyof={k:k for k in fing_of}
        if x and not xf and xa!=xb: keyof[x]=XA if xa else XB      # a thumb letter: its thumb key
        pairs={}
        for a,b in cs.items():
            if dup in (a,b): continue
            ka,kb=keyof.get(a),keyof.get(b)
            if ka is None or kb is None or ka==kb: continue
            ha,hb=handk.get(ka),handk.get(kb)
            if ha is None or hb is None or ha==hb: continue      # chiral only: the keys on different hands
            pairs[ka]=(kb,ha); pairs[kb]=(ka,ha)
        if not pairs: return seq if isinstance(seq,str) else ''.join(seq)
        o=[]; last=None
        for k in seq:
            if k in pairs:
                p,hs=pairs[k]
                if last==hs: k=p
            o.append(k)
            h=handk.get(k)
            if h is not None: last=h
        return ''.join(o)
    if not cps: return chiral_pass(es)
    out=list(es)
    n=len(out)
    def fid(j):
        if j<0 or j>=n: return None
        k=out[j]
        if k in cps: return None          # a copy not chosen yet
        if k in where: return where[k]
        return fing_of.get(k)
    pos={k:(v['x'],v['f']) for k,v in I.items()}
    def stretch(a,b):
        # the analyzer's lateral stretch (core/stats.go StretchRating) between two finger keys of one hand
        A=pos.get(a); B=pos.get(b)
        if not A or not B or A[1]==B[1] or (A[1]<=4)!=(B[1]<=4) or A[1] in (4,5) or B[1] in (4,5): return 0.0
        dx=max(abs(A[0]-B[0])-0.25,0.0); fx=abs(A[1]-B[1])
        return 80*max((dx/fx)**2-1,0.0)
    def hnd(j):
        if j<0: return None
        k=out[j]
        if k in side: return side[k]
        return hand_of.get(k)
    for i in [m.start() for m in re.finditer('['+re.escape(''.join(cps))+']', es)]:
        c=cps[out[i]]
        if held[i] and x and out[i]==x:
            c=[q for q in c if q[1]!=TA] or c   # the Shift thumb is busy holding Shift (if it is the only copy: one-shot Shift, then the letter)
        if len(c)==1: out[i]=c[0][0]; continue
        n1,a1,n2,a2=fid(i-1),fid(i+1),fid(i-2),fid(i+2)
        hard=[q for q in c if q[1]!=n1 and q[1]!=a1] or c
        soft=[q for q in hard if q[1]!=n2 and q[1]!=a2] or hard
        if len(soft)==1: out[i]=soft[0][0]; continue
        # then the copy that makes no lateral stretch (or the smallest) with the key before and after
        # (a copy not chosen yet next to it counts as unknown)
        pk=out[i-1] if i>0 else None
        nk=out[i+1] if i+1<n and out[i+1] not in cps else None
        cost=[stretch(pk,q[0])+stretch(q[0],nk) for q in soft]
        if max(cost)>min(cost):
            soft=[q for q,cq in zip(soft,cost) if cq<=min(cost)+1e-9]
            if len(soft)==1: out[i]=soft[0][0]; continue
        last=hnd(i-1)
        if last is None or soft[0][2]==soft[1][2]: out[i]=soft[0][0]; continue
        want=(1-last) if mode=='opp' else last
        out[i]=soft[0][0] if soft[0][2]==want else soft[1][0]
    return chiral_pass(out)

def _corpus_cleanup(keep=30):
    """Delete the oldest rule corpora (each candidate rule set writes its own 2.5-10 MB text), so
    a long run doesn't fill the disk. Called only BEFORE a batch writes its corpora, never while
    one is being scored (a corpus is written again when it is needed again)."""
    d0=M+'/data/corpus_raw'
    try:
        fs=[os.path.join(d0,f) for f in os.listdir(d0) if f.startswith(('tc_','ts_'))]
        if len(fs)>keep:
            fs.sort(key=os.path.getmtime)
            for f in fs[:len(fs)-keep]:
                try: os.remove(f)
                except OSError: pass
        pd=M+'/data/corpus_parsed/standard_engine'
        if os.path.isdir(pd):
            ps=[os.path.join(pd,f) for f in os.listdir(pd) if '_tc_' in f or '_ts_' in f]
            if len(ps)>4*keep:
                ps.sort(key=os.path.getmtime)
                for f in ps[:len(ps)-4*keep]:
                    try: os.remove(f)
                    except OSError: pass
    except OSError:
        pass

SCREEN_RAW=RAW[:2500000]
SCREEN_RAW_CASE=RAW_CASE[:2500000]
def write_corpus(rules,I,space_side,screen=False):
    # the source text is part of the name: a typed corpus made from one text must never be reused
    # for another in the same folder (e.g. a monkeyracer check after an iweb10m run)
    key=hashlib.md5(json.dumps([CORPUS,len(RAW_CASE),sorted((k,list(v)) for k,v in rules.get('mswap',{}).items()),sorted(rules.get('magic',{}).items()),sorted(map(list,rules.get('adapt',{}).items())),sorted((''.join(k),v) for k,v in rules.get('magic2',{}).items()),sorted((''.join(k),v) for k,v in rules.get('adapt2',{}).items()),rules.get('chiral',False),sorted(rules.get('cswap',{}).items()),space_side,sorted((k,v['f']) for k,v in I.items()) if rules.get('chiral') else 0]).encode()).hexdigest()[:10]
    if T3:
        chir=bool(T3.get('x') or T3.get('dup') or rules.get('cswap'))
        key=hashlib.md5((key+'t3v9'+json.dumps([[T3.get(k) for k in ('x','dup','mode','aside')]+list(t3_copies(T3)),   # the key order on a thumb doesn't change what is typed
              # a chiral copy is picked by the hand of the keys around it, and a second finger
              # key also by their fingers and sideways positions (stretches)
              sorted((k,v['f'],round(v['x'],4)) for k,v in I.items()) if (T3.get('dup') or t3_copies(T3)[2]) else sorted((k,v['f']<=4) for k,v in I.items()) if chir else 0],default=str)).encode()).hexdigest()[:10]
    name=('ts_' if screen else 'tc_')+key; p=M+'/data/corpus_raw/'+name
    if not os.path.exists(p):
        if T3:
            txt=transform_t3(rules,I,SCREEN_RAW_CASE if screen else RAW_CASE)
        else:
            txt=transform(rules,I,space_side,SCREEN_RAW if screen else None)
        open(p,'w').write(txt)
    return name

FILL=list('~{}^[]_=+*')   # placeholders: chars that almost never occur
SYMS=['.',',',"'",'-','?','"','!',';',':','/']
def thumbs_for(space_side,rules):
    if T3:
        a=T3.get('aside',0); x=T3.get('x'); xa,xb,xf=t3_copies(T3)
        ma={'shift':SHIFT,'magic':'@','x':XA if (x and xa) else 'skip'}; mb={'enter':ENTER,'space':'space','x':XB if (x and xb) else 'skip'}
        t=[['skip']*3,['skip']*3]
        t[a]=[ma[k] for k in T3['A']]; t[1-a]=[mb[k] for k in T3['B']]
        return t
    t=[['skip','skip','skip'],['skip','skip','skip']]
    t[space_side][1]='space'; t[1-space_side][1]='@'
    for slot,sym in rules.get('thumb',{}).items():
        sd,i=int(slot[0]),int(slot[1]); t[sd][i]=sym
    if rules.get('chiral'):
        for i in (0,2):
            if t[space_side][i]=='skip': t[space_side][i]='#'; break
    return t
def rows_for(rows,rules):
    on=set(rules.get('thumb',{}).values()); have={t for r in rows for t in r.split()}; fill=iter([f for f in FILL if f not in have])
    out=[]
    for r in rows:
        out.append(' '.join(next(fill) if tok in on else tok for tok in r.split()))
    return out
def write_layout(name,rows,space_side,rules):
    json.dump(mk.layout(rows_for(rows,rules),thumbs_for(space_side,rules)),open(f'{M}/data/layouts/{name}.jsonc','w'),indent=1)
def pins_for(rules):
    return ' @#'+(SHIFT+ENTER+XA+XB if T3 else '')+DEAD+''.join(rules.get('thumb',{}).values())

THUMB_SYMBOLS = True   # False on the 16-key board: one thumb key per hand, no thumb symbols
REQUIRED = set('abcdefghijklmnopqrstuvwxyz') | set(".,';")
def complete(rows, rules):
    """True when every letter and the four symbols are on the board (finger rows
    or a thumb rule). Guards against layouts that lost keys to the thumbs."""
    have = set(' '.join(rows).split()) | set(rules.get('thumb', {}).values())
    if T3 and T3.get('x'):
        if t3_copies(T3)[2]:
            if T3['x'] not in have: return False   # this setup keeps the letter's finger key too
        else:
            if T3['x'] in have: return False      # the thumb letter lives on the thumbs only
            have.add(T3['x'])
    if T3 and T3.get('dup'):
        # chiral: the two keys of the doubled letter sit on different hands
        side = {t: c >= len(r.split()) // 2 for r in rows for c, t in enumerate(r.split())}
        if T3['dup'] in side and DUPK in side and side[T3['dup']] == side[DUPK]:
            return False
    if not chiral_ok(rows):
        return False
    return REQUIRED <= have

def chiral_ok(rows, T=None):
    """A letter never has two keys on one hand: a thumb letter that also keeps its finger key
    must have that finger key on the other hand from its thumb copy (the second finger key of a
    doubled letter is checked in complete())."""
    T = T3 if T is None else T
    if not T or not T.get('x'):
        return True
    xa, xb, xf = t3_copies(T)
    if not xf:
        return True
    a = T.get('aside', 0)
    copy_right = bool((xa and a == 1) or (xb and a == 0))
    for r in rows:
        toks = r.split()
        if T['x'] in toks:
            return (toks.index(T['x']) >= len(toks) // 2) != copy_right
    return True

def eval_many(items, tag='bm', screen=False, t3s=None):
    """Score many (rows, space_side, rules) in ONE mana2 call (mana2 start-up
    dominates single calls, so this is several times faster). t3s: optional thumb setup
    for each item (Tetra 3-key thumbs), instead of the current one."""
    global T3
    if not items:
        return []
    _corpus_cleanup()
    parts = []
    saved = T3
    try:
        for i, (rows, side, rules) in enumerate(items):
            if t3s is not None:
                T3 = t3s[i]
            I = keyinfo(rows)
            write_layout(f'{tag}{i}', rows, side, rules)
            parts.append(f'(corpus {write_corpus(rules, I, side, screen)}) (score {tag}{i})')
    finally:
        T3 = saved
    out = []
    for k in range(0, len(parts), 40):
        o = run(' '.join(parts[k:k+40]))
        vals = []
        for l in o.split('\n'):
            try:
                vals.append(float(l.strip()))
            except ValueError:
                pass
        if len(vals) != len(parts[k:k+40]):
            raise RuntimeError('batch score parse failed: ' + o[-500:])
        out += vals
    return out

def score(name):
    o=run(f'score {name}')
    return float(o.strip().split()[-1])

def gen(base,n):
    o=run(f'generate {base} {n}')
    blocks=re.findall(r'Layout (\d+) \(appeared (\d+) times?\): (-?[\d.]+)\n[^\n]*\n((?:[^\n]*\n){3})thumbs',o)
    res=[]
    for num,cnt,sc,grid in blocks:
        rows=[' '.join(l.split()) for l in grid.strip('\n').split('\n')]
        res.append((float(sc),int(cnt),rows))
    res.sort(key=lambda t:-t[0]); return res

def set_pins(p):
    f=M+'/config.jsonc'; s=open(f).read()
    s=re.sub(r'"pins": ".*?"(,?)\s*\n',lambda m:'"pins": '+json.dumps(p)+m.group(1)+'\n',s); open(f,'w').write(s)

def eval_rules(rows,space_side,rules,tag='ev'):
    _corpus_cleanup()
    I=keyinfo(rows)
    write_layout(tag,rows,space_side,rules)
    set_corpus(write_corpus(rules,I,space_side))
    return score(tag)

def candidates(rows,space_side,rules):
    I=keyinfo(rows)
    bad=[]
    for bg,n in BI.items():
        a,c=bg[0],bg[1]
        w,altable=wsfb(a,c,I)
        if w==0: continue
        pen=(6*w) if not altable else 1.5
        bad.append((n*pen,a,c))
    bad.sort(reverse=True)
    mags=[]; ads=[]; sws=[]
    for p,a,c in bad[:60]:
        if a in LOWDBL and a not in rules.get('magic',{}): mags.append(('magic',a,c))
        # adaptive swap with Magic, for letters that need their repeat: after a,
        # Magic types c, a comfortable rarely-following key x takes over the repeat
        # (punctuation is handled like letters: . , ' - can trigger, be typed by and take a rule)
        if a in RULECH and c in RULECH and a not in LOWDBL and a not in rules.get('mswap',{}) and a not in rules.get('magic',{}):
            xs=[]
            for x in I:
                if x in (a,c) or x not in RULECH or BI[a+x]/N>=1e-5: continue
                if wsfb(a,x,I)[0] or I[x]['f']==I[a]['f']: continue
                xs.append((abs(I[x]['r']-1),x))
            xs.sort()
            for _,x in xs[:2]: sws.append(('mswap',a,c,x))
        if a in RULECH and c in RULECH and (a,c) not in rules.get('adapt',{}):
            used={(x,y) for (x,_),y in rules.get('adapt',{}).items()}
            opts=[]
            for b in I:
                if b==c or b not in RULECH or BI[a+b]/N>=1e-5 or (a,b) in used: continue
                w,_=wsfb(a,b,I)
                if w: continue
                if I[b]['f']==I[a]['f']: continue
                d=abs(I[b]['r']-1)+(0 if (I[b]['f']<=4)==(I[a]['f']<=4) else 0)
                opts.append((d,b))
            opts.sort()
            for _,b in opts[:5]: ads.append(('adapt',a,c,b))
    # two-letter Magic rules: after x then y (y rarely doubled, so its repeat is free), Magic
    # types z, for common x-y-z where x and z share a finger (a same finger skip) or y and z do
    m2=[]; have=rules.get('magic2',{})
    if len(have)<MAX_MAGIC2:
        for g,n in tri_counts().most_common(600):
            x,y,z=g
            if z==y or (x,y) in have or x not in I or y not in I or z not in I: continue
            pen=0.0
            if x!=z and I[x]['f']==I[z]['f']: pen+=3.0 if not (I[x]['alt'] or I[z]['alt']) else 0.5
            w,altable=wsfb(y,z,I)
            if w: pen+=(6*w) if not altable else 1.5
            if pen: m2.append((n*pen,('magic2',x,y,z)))
        m2.sort(reverse=True)
    # two-letter adaptive swaps: after x then y, a key K types z (and z's key types K's letter),
    # for common x-y-z where x and z share a finger (a skip) or y and z do (a same finger pair).
    # K is y's own key (press it again) or a comfortable key on a finger that avoids the problem;
    # the sequence x-y-K that the swap takes over must be rare.
    a2=[]; have2=rules.get('adapt2',{})
    if adapt2_rule_count(have2)<MAX_ADAPT2:
        T=tri_all()
        for g,n in T.most_common(800):
            x,y,z=g
            if z==y or (x,y,z) in have2 or x not in I or y not in I or z not in I: continue
            pen=0.0
            if x!=z and I[x]['f']==I[z]['f']: pen+=3.0 if not (I[x]['alt'] or I[z]['alt']) else 0.5
            w,altable=wsfb(y,z,I)
            if w: pen+=(6*w) if not altable else 1.5
            if not pen: continue
            opts=[]
            for K in I:
                if K not in RULECH or K==z or (x,y,K) in have2: continue
                if K!=y and (I[K]['f']==I[x]['f'] or I[K]['f']==I[y]['f']): continue
                if K==y and I[K]['f']==I[x]['f']: continue
                if T.get(x+y+K,0)/N>=2e-6: continue
                opts.append((0 if K==y else 1+abs(I[K]['r']-1),K))
            opts.sort()
            for _,K in opts[:2]: a2.append((n*pen,('adapt2',x,y,z,K)))
        a2.sort(reverse=True)
    return mags[:15]+[c for _,c in m2[:15]], ads[:45] + sws[:20] + [c for _,c in a2[:15]]

TRIALL=None
def tri_all():
    """All letter trigrams (counted once, on first use)."""
    global TRIALL
    if TRIALL is None:
        TRIALL=Counter(RAW[i:i+3] for i in range(N-2) if RAW[i] in RULECH and RAW[i+1] in RULECH and RAW[i+2] in RULECH)
    return TRIALL
def adapt2_rule_count(a2):
    return len({(x,y,frozenset((z,k))) for (x,y,z),k in a2.items()})

TRI=None
def tri_counts():
    """Letter trigrams whose middle letter is rarely doubled (counted once, on first use)."""
    global TRI
    if TRI is None:
        lo=set(LOWDBL)
        TRI=Counter(RAW[i:i+3] for i in range(N-2) if RAW[i+1] in lo and RAW[i] in RULECH and RAW[i+2] in RULECH)
    return TRI

def apply(rules,cand):
    r={'magic':dict(rules.get('magic',{})),'adapt':dict(rules.get('adapt',{})),'chiral':rules.get('chiral',False),'thumb':dict(rules.get('thumb',{})),'mswap':{k:list(v) for k,v in rules.get('mswap',{}).items()},'magic2':dict(rules.get('magic2',{})),'adapt2':dict(rules.get('adapt2',{})),'cswap':dict(rules.get('cswap',{}))}
    if cand[0]=='cswap': r['cswap'][cand[1]]=cand[2]
    if cand[0]=='magic2': r['magic2'][(cand[1],cand[2])]=cand[3]
    if cand[0]=='adapt2':
        x,y,z,k=cand[1:]; r['adapt2'][(x,y,z)]=k; r['adapt2'][(x,y,k)]=z
    if cand[0]=='mswap': r['mswap'][cand[1]]=[cand[2],cand[3]]
    if cand[0]=='thumb': r['thumb'][cand[2]]=cand[1]
    if cand[0]=='magic': r['magic'][cand[1]]=cand[2]
    elif cand[0]=='adapt': r['adapt'][(cand[1],cand[2])]=cand[3]
    elif cand[0]=='chiral': r['chiral']=not r['chiral']
    return r

# Rule budget: each rule is something to learn, which the score does not charge for.
# Adaptive-swap designs use about 4-8 rules; a swap (two entries with the same trigger
# exchanging two keys) counts as one rule.
MAX_ADAPT=8; MAX_MAGIC=99; MAX_MSWAP=3; MAX_MAGIC2=4; MAX_ADAPT2=4; MAX_CSWAP=3   # one-key Magic: limited only by the rarely doubled keys
def adapt_rule_count(adapt):
    seen=set(); n=0
    for (a,c),b in adapt.items():
        key=(a,frozenset((c,b)))
        if key in seen: continue
        seen.add(key); n+=1
    return n
def within_budget(rules):
    return (adapt_rule_count(rules.get('adapt',{}))<=MAX_ADAPT and len(rules.get('magic',{}))<=MAX_MAGIC
            and len(rules.get('mswap',{}))<=MAX_MSWAP and len(rules.get('magic2',{}))<=MAX_MAGIC2 and adapt2_rule_count(rules.get('adapt2',{}))<=MAX_ADAPT2
            and len(rules.get('cswap',{}))<=MAX_CSWAP and cswap_ok(rules))
def cswap_ok(rules):
    """Chiral swaps: every letter in one pair at most, and never paired with itself."""
    cs=rules.get('cswap',{})
    lets=list(cs)+list(cs.values())
    return len(set(lets))==len(lets)
RULE_THR=0.15  # a Magic / adaptive / magic-swap rule must improve the score by at least this much to be kept

def _copy(rules):
    return {'magic':dict(rules.get('magic',{})),'adapt':dict(rules.get('adapt',{})),'chiral':rules.get('chiral',False),
            'thumb':dict(rules.get('thumb',{})),'mswap':{k:list(v) for k,v in rules.get('mswap',{}).items()},
            'magic2':dict(rules.get('magic2',{})),'adapt2':dict(rules.get('adapt2',{})),'cswap':dict(rules.get('cswap',{}))}
def _removals(rules):
    """Every single rule, each as a copy of the rules without it (an adaptive swap's two entries go together)."""
    out=[]
    for k in rules.get('magic',{}):
        r=_copy(rules); del r['magic'][k]; out.append((('magic',k),r))
    for k in rules.get('mswap',{}):
        r=_copy(rules); del r['mswap'][k]; out.append((('mswap',k),r))
    for k in rules.get('magic2',{}):
        r=_copy(rules); del r['magic2'][k]; out.append((('magic2',)+tuple(k),r))
    seen2=set()
    for (x,y,z),k in rules.get('adapt2',{}).items():
        key=(x,y,frozenset((z,k)))
        if key in seen2: continue
        seen2.add(key); r=_copy(rules)
        r['adapt2'].pop((x,y,z),None)
        if r['adapt2'].get((x,y,k))==z: r['adapt2'].pop((x,y,k),None)
        out.append((('adapt2',x,y,z,k),r))
    seen=set()
    for (a,c),b in rules.get('adapt',{}).items():
        key=(a,frozenset((c,b)))
        if key in seen: continue
        seen.add(key); r=_copy(rules)
        r['adapt'].pop((a,c),None)
        if r['adapt'].get((a,b))==c: r['adapt'].pop((a,b),None)
        out.append((('adapt',a,c,b),r))
    if rules.get('chiral'):
        r=_copy(rules); r['chiral']=False; out.append((('chiral',),r))
    for a,b in rules.get('cswap',{}).items():
        r=_copy(rules); r['cswap'].pop(a,None); out.append((('cswap',a,b),r))
    return out
def prune(rows,space_side,rules,thr=RULE_THR,log=print):
    """Drop rules that no longer earn their keep (later rules can make earlier ones redundant):
    repeatedly remove the rule whose removal costs least, while that cost is below thr."""
    base=eval_rules(rows,space_side,rules)
    while True:
        cands=_removals(rules)
        if not cands: break
        scores=eval_many([(rows,space_side,r) for _,r in cands])
        loss,i=min((base-sc,i) for i,sc in enumerate(scores))
        if loss>=thr: break
        log(f'  -{cands[i][0]}  costs only {loss:.3f}')
        rules=cands[i][1]; base=scores[i]
    return rules,base

def cswap_candidates(rows,space_side,rules,na=3,nb=3):
    """Chiral swap candidates ('cswap', a, b) on the Tetra thumbs: a = the thumb letter and the letters
    that meet their own hand worst (same-finger pairs and stretches with keys of that hand), b = the
    least used keys on the other hand (after a press by a's hand the two trade keys)."""
    if not T3: return []
    I=keyinfo(rows)
    cs=rules.get('cswap',{}); used=set(cs)|set(cs.values())
    hand={k:(0 if v['f']<=4 else 1) for k,v in I.items() if k in RULECH}
    x=T3.get('x'); xa,xb,xf=t3_copies(T3); dup=T3.get('dup')
    if x and not xf and xa!=xb:
        a_=T3.get('aside',0); hand[x]=a_ if xa else 1-a_
    trouble=Counter()
    for bg,n in BI.items():
        p,q=bg[0],bg[1]
        if p==q or p not in I or q not in I or hand.get(p) is None or hand.get(p)!=hand.get(q): continue
        w,_=wsfb(p,q,I)
        A,B=I[p],I[q]; st=0.0
        if A['f']!=B['f']:
            st=max((max(abs(A['x']-B['x'])-0.25,0.0)/abs(A['f']-B['f']))**2-1,0.0)
        if w or st:
            trouble[p]+=n*(w+st); trouble[q]+=n*(w+st)
    As=([x] if (x and x in hand and x not in used) else [])
    As+=[k for k,_ in trouble.most_common() if k in hand and k not in used and k not in (x,dup)][:na]
    out=[]
    for a in As:
        others=sorted((MONO.get(k,0),k) for k,h in hand.items() if h!=hand[a] and k not in used and k not in (a,x,dup,DUPK))
        out+=[('cswap',a,b) for _,b in others[:nb]]
    return out

def greedy(rows,space_side,rules,thr,maxsteps=20,log=print,progress=None,stop_at=None):
    import time as _t
    base=eval_rules(rows,space_side,rules)
    for step in range(maxsteps):
        if stop_at and _t.time()>stop_at: break   # time-boxed run: keep the rules found so far
        mags,ads=candidates(rows,space_side,rules)
        used=thumbs_for(space_side,rules)
        free=[f'{sd}{i}' for sd in (0,1) for i in (0,2) if used[sd][i]=='skip'] if THUMB_SYMBOLS else []
        onrow={t for r in rows for t in r.split()}
        tc=[('thumb',s,f) for s in SYMS if s in onrow and s not in rules.get('thumb',{}).values() for f in free]
        # chiral as built here needs an extra thumb key, so it is only offered when the board has one
        csw=cswap_candidates(rows,space_side,rules) if T3 else []
        cands=[c for c in mags+ads+tc+csw+([('chiral',)] if THUMB_SYMBOLS else []) if within_budget(apply(rules,c))]
        if not cands: break
        quick=eval_many([(rows,space_side,apply(rules,c)) for c in cands], tag='sc', screen=True)
        top=[cands[i] for _,i in sorted(zip(quick,range(len(cands))),reverse=True)[:4]]
        scores=eval_many([(rows,space_side,apply(rules,c)) for c in top])
        best=max(zip(scores,range(len(top))))
        best=(best[0],top[best[1]])
        if best[0]-base<thr: break
        rules=apply(rules,best[1]); log(f'  +{best[1]}  {base:.4f} -> {best[0]:.4f}'); base=best[0]
        if progress: progress(rules, base)
    return rules,base
