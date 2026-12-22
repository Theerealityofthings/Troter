import json, re, subprocess, sys, math, os, hashlib
from collections import Counter
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import mk
import os
M=os.environ.get('TETRA_MANA_DIR',os.path.join(os.path.dirname(os.path.abspath(__file__)),'build'))
ANSI=re.compile(r'\x1b\[[0-9;]*m')
CORPUS=os.environ.get('TETRA_CORPUS','monkeyracer')
RAW_CASE=open(M+'/data/corpus_raw/'+CORPUS,encoding='utf8',errors='ignore').read()
# T5: text that isn't typed prose goes before anything is counted: chat emoji codes (<:name:123>),
# web addresses and smileys (about 31% of the colons and 24% of the slashes in iweb10m)
for _p in (r'<a?:\w+:\d*>?', r'(?:https?://|www\.)\S+', r'(?<!\w)[:;]-?[()DPp/\\|](?!\w)'):
    RAW_CASE=re.sub(r' ?(?:'+_p+r') ?',' ',RAW_CASE)
RAW_CASE=re.sub('[\ue000-\ue0ff]','',RAW_CASE)   # (private-use characters: the stacked-symbol placeholders below)
RAW_CASE=RAW_CASE.replace('@',' ').replace('#',' ')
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
SYMKEYS=set(".,'-")
RULECH=LETTERS|SYMKEYS|{' '}   # T10: Space can trigger a rule too (the first letter of a word)   # characters rules can act on in the Tetra thumb setup (punctuation like letters)
# T5: Shift-stacked punctuation. Shift does nothing for a punctuation key, so each one also carries a
# symbol on Shift. rules['shiftp'] = {symbol: base key}: the symbol is typed as Shift + that key, like a
# capital (Shift pressed once and held through a run). Which key carries which symbol is searched
# (best_shiftp); a symbol whose base key is not on the board is not typed (left out, as before).
STACK_SYMS=['.',',',"'",'-','"','?',':','!']   # the symbols that live on the punctuation keys
DEFAULT_SHIFTP={'"':"'",'?':'.',':':',','!':'-'}   # where a search starts (a symbol with a key of its own leaves it: stack_for)
PH={s:chr(0xE000+i) for i,s in enumerate(STACK_SYMS)}   # placeholders: one typed text serves every pairing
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
            elif (prev,ch) in adapt: emit=adapt[(prev,ch)]   # T7: a swap on a double letter (Amber's e e/u) comes before Magic's repeat
            elif ch==prev: emit='M'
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
def mirrored(T):
    """T11: mirrored keys: (letter copied to thumb A's spare key, letter copied to thumb B's), '' = none. The letter keeps
    its finger key, which must be on the other hand."""
    m=(T or {}).get('m') or ('','')
    return (m[0] or '', m[1] or '')
_EMIT_CACHE={}
# T5: what a Shift symbol held as a chord costs, per % of key presses, for each one that needs a NEW Shift
# press (Shift already held for a capital or another Shift symbol, also across spaces, costs nothing more).
# From the 136M-keystroke data (Dhakal et al. 2018), accurate fast-to-mid touch typists: Shift + key takes
# 116 ms longer than the key alone, 1.83x a same-finger pair (63 ms), so 1.83 x the same-finger pair weight
# (usfbw first band, 12) = 22. Measured with the other hand's pinky pressing Shift on QWERTY: an upper
# bound for Tetra's thumb.
SHIFT_HOLD_W=float(os.environ.get('TETRA_SHIFT_HOLD_W','-22.0'))
TYPEABLE=None
# T12: a Magic rule may type several letters at once ("he " after Space t). The analyser scores per key press, so it can't
# see that there are fewer of them. SAVE_W: what 1% fewer presses is worth. A same-finger pair costs 63 ms more than another
# pair and 12 points per 1%; a whole press takes about 110-150 ms, so 21-28 points by time. Half of that is counted, because
# choosing the rule in time takes thought. Thumbs: per 100 typed characters the Magic thumb (Shift, Magic, its letter) may do
# THUMB_A presses and both thumbs THUMB_AB, about what the T11 winner's thumbs do; each press over that costs THUMB_W.
SAVE_W=float(os.environ.get('T12_SAVE','2')); THUMB_A=float(os.environ.get('T12_THUMB_A','12')); THUMB_AB=float(os.environ.get('T12_THUMB_AB','26.5')); THUMB_W=float(os.environ.get('T12_THUMB_W','25'))
_CNT={}
LASTQ=[]      # T13: the scores of the last eval_many without the points for saved presses: how good the typing itself is
# T15: word pairs. At the start of a word, its first letter and then a second key type the whole word and the Space after it:
# b + c = "because ". rules['wpair'] = {word: second key}. Only pairs that hardly ever start an English word are allowed
# (wpair_ok), and the keyboard acts only when both keys are held together, so nothing has to wait. In the typed text the
# second key is a placeholder (chr(WP + key)) until the text is written for the analyser.
WP=0xE100
START=None
def starts():
    global START
    if START is None:
        START=Counter()
        for w,c in Counter(re.findall(r"(?<![a-z'])[a-z][a-z']*",RAW)).items():
            START['']+=c
            if len(w)>1: START[w[:2]]+=c
    return START
def wpair_drop(rules):
    """The word pairs that would clash: two words on one pair, a pair that does start words (as the rules now type it), or one with a key that a Magic swap moves."""
    wp=rules.get('wpair')
    if not wp: return {}
    S=starts(); lim=S['']/20000; a2=a2_full(rules); ad=rules.get('adapt') or {}; ms=rules.get('mswap') or {}; bad={}; seen=set()
    for w,b in wp.items():
        a=w[0]; L=[t for t in LETTERS|SYMKEYS if a2.get((' ',a,t),ad.get((a,t),t))==b]
        if b==a or (a,b) in seen or S[a+b]>lim or any(S[a+t]>lim for t in L) or (a in ms and b in (a,*ms[a])): bad[w]=b
        else: seen.add((a,b))
    return bad
# T15: costs that need the whole typed text (they span 3 or 4 presses), measured from TypeGG's typists, points per 1% of
# presses (12 = a same-finger pair = half a key press): the same finger with two keys between (7% of a key), the 4th step
# of a one-hand run (rolls gain less by then) and later ones, and a roll right after a same-finger pair (it loses half its gain).
FLOW_W=[float(x) for x in os.environ.get('T15_FLOW','-1.7,-1,-2,-3').split(',')]
_TXT={}
def _keep(name,t=None):
    if name not in _TXT:
        if t is None: t=open(M+'/data/corpus_raw/'+name).read()
        while _TXT and sum(map(len,_TXT.values()))>4e7: _TXT.pop(next(iter(_TXT)))
        _TXT[name]=t.encode('latin-1','replace')
    return _TXT[name]
def flow(I, name):
    """(same finger 2 between, 4th step, 5th+ step, roll after a same-finger pair), % of presses"""
    t=_keep(name); f=[-1]*256
    for k,v in I.items():
        if len(k)==1 and ord(k)<256: f[ord(k)]=v['f']
    if FAST: return fast.flow(t,f)
    n=len(t); c=[0]*4; F=[f[x] for x in t]; r=0
    for i in range(1,n):
        a,b=F[i-1],F[i]; r=r+1 if a>=0 and b>=0 and a!=b and (a<=4)==(b<=4) else 0
        if r==4: c[1]+=1
        elif r>4: c[2]+=1
        if r and i>1 and F[i-2]==a and t[i-2]!=t[i-1]: c[3]+=1
        if i>2 and b>=0 and F[i-3]==b and t[i-3]!=t[i] and a!=b and F[i-2]!=b: c[0]+=1
    return [100.0*x/max(n,1) for x in c]
# T16: what a rule must earn: RULE_P points each, taken off the score, instead of a limit on their number. In T14's best layout
# the 20th to 30th rule still earned about 0.5 each, the 40th 0.25, the 80th 0.13. The same swap after another letter is mostly
# learned already, so it costs FAM_P.
RULE_P=float(os.environ.get('T16_RULE','0.5')); FAM_P=float(os.environ.get('T16_FAM','0.2'))
def rule_price(rules):
    sw=[frozenset(c) for _,c in cycles(rules.get('adapt') or {},1)]+[frozenset(c) for _,c in cycles(rules.get('adapt2') or {},2)]; k=len(set(sw))
    n=len(rules.get('magic') or {})+len(rules.get('magic2') or {})+len(rules.get('mswap') or {})+len(rules.get('cswap') or {})+len(rules.get('wpair') or {})
    return RULE_P*(n+k)+FAM_P*(len(sw)-k)
def press_info(rules, I, name, screen=False):
    """(presses per character, Magic thumb and Space thumb presses per 100 characters) of a typed text"""
    raw=SCREEN_RAW_CASE if screen else RAW_CASE
    sp={s:b for s,b in (rules.get('shiftp') or {}).items() if b in I and s not in I}
    _,_,nhold,ntype,saved=_emit_entry(dict(rules,shiftp=sp), raw)
    if name not in _CNT:
        t=open(M+'/data/corpus_raw/'+name).read()
        if len(_CNT)>4000: _CNT.clear()
        _keep(name,t)
        _CNT[name]=(t.count(SHIFT)+t.count('@')+t.count(XA), t.count(' ')+t.count(ENTER)+t.count(XB))
    a,b=_CNT[name]; n=max(ntype+saved,1)
    return ntype/n, 100.0*(a+nhold)/n, 100.0*b/n
def whole_score(per_press, rules, I, name, screen=False):
    """T12: the analyser's score per 100 presses turned into one per 100 typed characters, plus the presses saved, less thumb overwork"""
    if not T3: return per_press
    # T15: the average over the presses that are left (before: times the presses per character, which punished saving presses
    # once the average is above 0), the text-wide costs, and 2 points for each word pair on one finger (it can't be held together)
    k,a,b=press_info(rules,I,name,screen)
    bad=sum(1 for w,q in (rules.get('wpair') or {}).items() if q in I and w[0] in I and I[q]['f']==I[w[0]]['f'])
    return per_press+sum(w*x for w,x in zip(FLOW_W,flow(I,name)))+SAVE_W*100*(1-k)-THUMB_W*(max(0.0,a-THUMB_A)+max(0.0,a+b-THUMB_AB))-2.0*bad-rule_price(rules)
HOLD=os.environ.get('T12_HOLD','1')=='1'      # T12: Magic still held down after a phrase that ends in Space makes the next letter a capital
def cycles(m, n):
    """The swaps of a rule table {(last letters..., typed): key}, as (last letters, (a, b)) or (last letters, (a, b, c)): a is
    typed with b's key, b with c's and c with a's."""
    out=[]; seen=set()
    for k in m:
        if k in seen: continue
        cx=k[:n]; c=[k[n]]; seen.add(k)
        while True:
            t=m.get(cx+(c[-1],))
            if t is None or t==c[0] or t in c: break
            c.append(t); seen.add(cx+(t,))
        i=c.index(min(c)); out.append((cx,tuple(c[i:]+c[:i])))
    return out
def a2_full(rules):
    """T12: a swap after two letters may use keys that a swap after the last letter moves too: there, that whole one-letter
    swap is off, and the keys it leaves over type their own letters."""
    a2=dict(rules.get('adapt2') or {}); ad=rules.get('adapt') or {}
    if not a2 or not ad: return a2
    by={}
    for (y,),c in cycles(ad,1): by.setdefault(y,[]).append(c)
    ctx={}
    for x,y,z in a2: ctx.setdefault((x,y),set()).add(z)
    for (x,y),ks in ctx.items():
        for c in by.get(y,()):
            if ks&set(c):
                for t in c:
                    if t not in ks: a2[(x,y,t)]=t
    return a2
def _emit_entry(rules, raw):
    """(text with placeholders, held flags, new Shift holds for chords, key presses) for the rules,
    cached: it depends only on the rules and on WHICH symbols are stacked, not on their keys."""
    global TYPEABLE
    sp=rules.get('shiftp') or {}
    ck=(json.dumps([sorted(rules.get('magic',{}).items()),sorted((''.join(k),v) for k,v in rules.get('adapt',{}).items()),
                    sorted((''.join(k),v) for k,v in rules.get('magic2',{}).items()),sorted((''.join(k),v) for k,v in rules.get('adapt2',{}).items()),
                    sorted((k,list(v)) for k,v in rules.get('mswap',{}).items()),sorted(sp),HOLD,sorted((rules.get('wpair') or {}).items())]),len(raw),raw[:64])
    if ck in _EMIT_CACHE:
        return _EMIT_CACHE[ck]
    out,held,saved=_t3_emissions(rules, raw)
    es=''.join(out)
    if TYPEABLE is None:
        TYPEABLE=set(LETTERS)|set(" '.,-\"?")|{SHIFT,ENTER,'@'}|set(PH.values())
    nhold=held.count(2)
    ntype=sum(es.count(c) for c in TYPEABLE)+nhold+sum(es.count(chr(WP+ord(b))) for b in set((rules.get('wpair') or {}).values()))
    if len(_EMIT_CACHE)>=3: _EMIT_CACHE.pop(next(iter(_EMIT_CACHE)))
    _EMIT_CACHE[ck]=(es,held,nhold,ntype,saved)
    return _EMIT_CACHE[ck]

def t3_emissions(rules, raw):
    """What is typed for the text on the Tetra thumbs, before any copy is chosen (as one string):
    capitals become Shift + letter, line breaks Enter, Magic '@' with the rules as in transform().
    A capital that Magic would type is typed with its own key: the thumb holding Shift can't press
    Magic too. It depends only on the rules, so the last few results are kept."""
    sp=rules.get('shiftp') or {}
    # the cache holds the text with a placeholder for each stacked symbol, so it depends on WHICH
    # symbols are stacked but not on their keys: every pairing relabels the same text
    es,held,_,_,_=_emit_entry(rules, raw)
    if sp:
        es=es.translate({ord(PH[s]):b for s,b in sp.items()})
    return es,held

def shift_hold_pct(rules, raw):
    """T5: new Shift presses made for Shift symbols (a chord, so not in the typed key sequence), as a %
    of all key presses."""
    if not rules.get('shiftp'):
        return 0.0
    _,_,nhold,ntype,_=_emit_entry(rules, raw)
    return 100.0*nhold/max(ntype,1)

def shift_hold_adj(rules, I, screen=False):
    """The score's charge for those Shift presses (0 outside the Tetra thumb setup). The stacked symbols are
    the ones write_corpus types: base key on the board, no key of their own."""
    if not T3 or not rules.get('shiftp'):
        return 0.0
    sp={s:b for s,b in rules['shiftp'].items() if b in I and s not in I}
    if not sp:
        return 0.0
    return SHIFT_HOLD_W*shift_hold_pct(dict(rules,shiftp=sp), SCREEN_RAW_CASE if screen else RAW_CASE)

import fast, sys
FAST=fast.LIB is not None and not os.environ.get('T12_SLOW')      # (checked against the Python code by fast_ok())
def fast_ok(rows, sets, raw):
    """The C version must give exactly what the Python version gives; else it is switched off."""
    global FAST
    if not FAST: return False
    I=keyinfo(rows); saved=FAST
    try:
        for ru in sets:
            got=[]
            for f in (True,False):
                FAST=f; _EMIT_CACHE.clear(); got.append((transform_t3(ru,I,raw),bytes(t3_emissions(ru,raw)[1]),_emit_entry(ru,raw)[4]))
            if got[0]!=got[1]: saved=False; break
    except Exception: saved=False
    FAST=saved; _EMIT_CACHE.clear()
    return FAST
def _t3_emissions(rules, raw):
    if FAST: return fast.emissions(sys.modules[__name__], rules, raw)
    # held[j] = 1 when key j is pressed while Shift is held: Shift is pressed once for a run of
    # capitals (US, THE) and held through it, as a typist does
    magic=rules.get('magic',{}); adapt=rules.get('adapt',{})
    magic2=rules.get('magic2',{}); adapt2=a2_full(rules); mswap=rules.get('mswap',{})
    sp=rules.get('shiftp') or {}
    wp={}
    for w,b in (rules.get('wpair') or {}).items(): wp.setdefault(w[0],[]).append((w[1:]+' ',b))
    # down: Shift is being held. It goes down for a capital or a Shift symbol and stays down through
    # spaces (Shift + Space is still a space), so a capital or Shift symbol after it needs no new Shift
    # press ("! The": one press); any other key lets it go. held[j] = 2 marks a Shift symbol that needs a
    # new Shift press (charged by shift_hold_adj; a capital's new press is the Shift key in the text).
    out=[]; held=bytearray(); prev=''; prev2=''; lastmagic=False; down=False
    skip=saved=0; many=False      # T12: characters still covered by a Magic press that typed several; whether the last press was one
    longest={}                    # is any rule longer than one letter?
    multi=any(len(v)>1 for v in magic.values()) or any(len(v)>1 for v in magic2.values())
    for i0,ch0 in enumerate(raw):
        if skip: skip-=1; continue
        if wp and prev in wp and prev2 in (' ','\n'):      # T15: the second key of a word pair
            w,b=next(((w,b) for w,b in wp[prev] if raw.startswith(w,i0)),(None,None))
            if w:
                out.append(chr(WP+ord(b))); held.append(0); saved+=len(w)-1; skip=len(w)-1
                prev2,prev=w[-2] if len(w)>1 else prev,' '; lastmagic=many=False; down=False; continue
        if ch0=='\n':
            out.append(ENTER); held.append(0); prev2=prev; prev='\n'; lastmagic=many=False; down=False; continue
        if ch0 in sp:
            # a Shift-stacked symbol: its punctuation key (a placeholder here, relabelled in
            # t3_emissions), pressed while the Shift thumb holds Shift. Shift is a chord, not a key in
            # the finger sequence: the fingers still go straight from the key before to this one, so
            # no Shift press is put between them (that hid same-finger pairs and scissors and made
            # stacking a common symbol look cheaper than not stacking it). The Shift thumb's extra
            # load is in its press share (load_layout.go). No rule acts on it or on the key right
            # after it, and Magic never types it.
            if HOLD and many and prev==' ' and not down: down=True; saved+=1      # T12: Magic is still held
            out.append(PH[ch0]); held.append(1 if down else 2)
            prev2=prev; prev='\x01'; lastmagic=many=False; down=True
            continue
        ch=ch0.lower()
        cap=ch!=ch0 and ch in LETTERS
        if cap and not down:
            if HOLD and many and prev==' ': saved+=1      # T12: Magic is still held after its Space: no Shift press
            else: out.append(SHIFT); held.append(0)
        if cap: down=True
        elif ch0!=' ': down=False
        emit=ch
        if multi and not cap and not lastmagic and not many and prev in RULECH and prev not in mswap:
            w=magic2.get((prev2,prev)) or magic.get(prev)
            if w and len(w)>1 and raw.startswith(w,i0):
                out.append('@'); held.append(0); saved+=len(w)-1; skip=len(w)-1
                prev2,prev=w[-2],w[-1]; many=True; continue
        if prev in RULECH and not lastmagic:
            if prev in mswap:
                c_, x_ = mswap[prev]
                if cap and ch in (c_,prev,x_): emit=ch   # T9: while Shift is held a Magic swap is off (its thumb can't press Magic): every key types its own letter
                elif ch==c_: emit='M'
                elif ch==prev: emit=x_
                elif ch==x_: emit=c_
                elif (prev,ch) in adapt: emit=adapt[(prev,ch)]
            elif prev in magic:
                if magic[prev]==ch: emit='M'
                elif (prev,ch) in adapt: emit=adapt[(prev,ch)]
            elif (prev,ch) in adapt: emit=adapt[(prev,ch)]   # T7: a swap on a double letter (Amber's e e/u) comes before Magic's repeat
            elif ch==prev: emit='M'
            if magic2 and (prev2,prev) in magic2:
                if ch==magic2[(prev2,prev)]: emit='M'
                elif emit=='M': emit=adapt.get((prev,ch),ch)   # T9: Magic is taken here; the letter's key may itself be swapped after this letter
            if emit=='M' and (cap or (many and prev not in mswap)): emit=adapt.get((prev,ch),ch)   # T12: never Magic twice in a row
            if adapt2 and (prev2,prev,ch) in adapt2:
                t_=adapt2[(prev2,prev,ch)]
                if t_!=ch or emit!='M': emit=t_
        if cap and emit in SYMKEYS: emit=ch   # T9: Shift + a punctuation key is its Shift symbol, so a swap with one is off while Shift is held
        if emit=='M':
            out.append('@'); lastmagic=True
        else:
            out.append(emit); lastmagic=False
        many=False
        held.append(1 if down else 0)
        prev2=prev; prev=ch
    return out,held,saved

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
    if FAST and not x and not dup: return fast.copies(sys.modules[__name__], es, held, I, T, rules.get('cswap'))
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
    mA,mB=mirrored(T)
    if mA in fing_of: cps[mA]=[(mA,fing_of[mA],hand_of[mA]),(XA,TA,aside)]
    if mB=='@': cps['@']=[('@',TA,aside),(XB,TB,1-aside)]      # T15: a second Magic key on the Space thumb
    elif mB in fing_of: cps[mB]=[(mB,fing_of[mB],hand_of[mB]),(XB,TB,1-aside)]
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
            if '\ue100'<=k<'\ue180': o.append(k); last=handk.get(chr(ord(k)-WP),last); continue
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
        if '\ue100'<=k<'\ue180': return fing_of.get(chr(ord(k)-WP))
        if k in cps: return None          # a copy not chosen yet
        if k in where: return where[k]
        return fing_of.get(k)
    pos={k:(v['x'],v['f']) for k,v in I.items()}
    def stretch(a,b):
        # the analyzer's lateral stretch (core/stats.go StretchRating) between two finger keys of one hand
        A,B=[pos.get(chr(ord(q)-WP) if q and '\ue100'<=q<'\ue180' else q) for q in (a,b)]
        if not A or not B or A[1]==B[1] or (A[1]<=4)!=(B[1]<=4) or A[1] in (4,5) or B[1] in (4,5): return 0.0
        dx=max(abs(A[0]-B[0])-0.25,0.0); fx=abs(A[1]-B[1])
        return 80*max((dx/fx)**2-1,0.0)
    def hnd(j):
        if j<0: return None
        k=out[j]
        if '\ue100'<=k<'\ue180': k=chr(ord(k)-WP)
        if k in side: return side[k]
        return hand_of.get(k)
    for i in [m.start() for m in re.finditer('['+re.escape(''.join(cps))+']', es)]:
        c=cps[out[i]]
        if held[i]:
            c=[q for q in c if q[1]!=TA] or c   # the Shift thumb is busy holding Shift (if it is the only copy: one-shot Shift, then the letter)
        if len(c)==1: out[i]=c[0][0]; continue
        n1,a1,n2,a2=fid(i-1),fid(i+1),fid(i-2),fid(i+2)
        hard=[q for q in c if q[1]!=n1 and q[1]!=a1] or c
        soft=[q for q in hard if q[1]!=n2 and q[1]!=a2] or hard
        if len(soft)==1: out[i]=soft[0][0]; continue
        if mode=='own': out[i]=soft[0][0]; continue      # T11: the finger key, unless the thumb copy saves a same-finger pair or skip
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
    # T5: a stacked symbol is typed only when its base key is on this board (a reference layout
    # without that key leaves the symbol out, as before)
    sp0=rules.get('shiftp') or {}
    # a symbol with a key of its own (" and ? on the pinky alt keys) is typed with that key, not stacked
    sp={s:b for s,b in sp0.items() if b in I and s not in I}
    if sp!=sp0: rules=dict(rules,shiftp=sp)
    # the source text is part of the name: a typed corpus made from one text must never be reused
    # for another in the same folder (e.g. a monkeyracer check after an iweb10m run)
    key=hashlib.md5(json.dumps([CORPUS,len(RAW_CASE),sorted(sp.items()),sorted((k,list(v)) for k,v in rules.get('mswap',{}).items()),sorted(rules.get('magic',{}).items()),sorted(map(list,rules.get('adapt',{}).items())),sorted((''.join(k),v) for k,v in rules.get('magic2',{}).items()),sorted((''.join(k),v) for k,v in rules.get('adapt2',{}).items()),sorted((rules.get('wpair') or {}).items()),rules.get('chiral',False),sorted(rules.get('cswap',{}).items()),space_side,sorted((k,v['f']) for k,v in I.items()) if rules.get('chiral') else 0]).encode()).hexdigest()[:10]
    if T3:
        chir=bool(T3.get('x') or any(mirrored(T3)) or T3.get('dup') or rules.get('cswap'))
        key=hashlib.md5((key+('t3v11' if HOLD else 't3v11n')+json.dumps([[T3.get(k) for k in ('x','dup','mode','aside')]+list(t3_copies(T3))+list(mirrored(T3)),   # the key order on a thumb doesn't change what is typed
              # a chiral copy is picked by the hand of the keys around it, and a second finger
              # key also by their fingers and sideways positions (stretches)
              sorted((k,v['f'],round(v['x'],4)) for k,v in I.items()) if (T3.get('dup') or t3_copies(T3)[2] or any(mirrored(T3))) else sorted((k,v['f']<=4) for k,v in I.items()) if chir else 0],default=str)).encode()).hexdigest()[:10]
    name=('ts_' if screen else 'tc_')+key; p=M+'/data/corpus_raw/'+name
    if not os.path.exists(p):
        if T3:
            txt=transform_t3(rules,I,SCREEN_RAW_CASE if screen else RAW_CASE)
            if rules.get('wpair'): txt=txt.translate({WP+ord(b):b for b in rules['wpair'].values()})
        else:
            txt=transform(rules,I,space_side,SCREEN_RAW if screen else None)
        open(p,'w').write(txt)
    return name

FILL=list('~{}^[]_=+*')   # placeholders: chars that almost never occur
SYMS=['.',',',"'",'-','?','"','!',';',':','/']
def thumbs_for(space_side,rules):
    if T3:
        a=T3.get('aside',0); x=T3.get('x'); xa,xb,xf=t3_copies(T3)
        mA,mB=mirrored(T3); ma={'shift':SHIFT,'magic':'@','x':XA if (x and xa) or mA else 'skip'}; mb={'enter':ENTER,'space':'space','x':XB if (x and xb) or mB else 'skip'}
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
EXTRA_PINS=''   # T8: letters a search version keeps in place (search_t8.py)
def pins_for(rules):
    return EXTRA_PINS+' @#'+(SHIFT+ENTER+XA+XB if T3 else '')+DEAD+''.join(rules.get('thumb',{}).values())

THUMB_SYMBOLS = True   # False on the 16-key board: one thumb key per hand, no thumb symbols
REQUIRED = set('abcdefghijklmnopqrstuvwxyz') | set(".,';")
def complete(rows, rules):
    """True when every letter and the four symbols are on the board (finger rows
    or a thumb rule). Guards against layouts that lost keys to the thumbs."""
    have = set(' '.join(rows).split()) | set(rules.get('thumb', {}).values())
    # T5: a symbol stacked on Shift is on the board when its base key is
    have |= {s for s, b in (rules.get('shiftp') or {}).items() if b in have}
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
    if any(mirrored(T)):
        a = T.get('aside', 0); mA, mB = mirrored(T); mB = '' if mB == '@' else mB; right = {t: c >= len(r.split()) // 2 for r in rows for c, t in enumerate(r.split())}
        if (mA and (mA not in right or right[mA] == (a == 1))) or (mB and (mB not in right or right[mB] == (a == 0))) or (mA and mA == mB):
            return False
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
    parts = []; adj = []; info = []
    saved = T3
    try:
        for i, (rows, side, rules) in enumerate(items):
            if t3s is not None:
                T3 = t3s[i]
            I = keyinfo(rows)
            write_layout(f'{tag}{i}', rows, side, rules)
            nm = write_corpus(rules, I, side, screen); parts.append(f'(corpus {nm}) (score {tag}{i})')
            adj.append(shift_hold_adj(rules, I, screen)); info.append((whole_score(0.0, rules, I, nm, screen), press_info(rules, I, nm, screen)[0] if T3 else 1.0))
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
    global LASTQ
    tot = [v + a + w for v, a, (w, k) in zip(out, adj, info)]; LASTQ = [t - SAVE_W * 100 * (1 - k) + rule_price(it[2]) for t, (_, k), it in zip(tot, info, items)]
    return tot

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
    nm=write_corpus(rules,I,space_side); set_corpus(nm)
    return whole_score(score(tag)+shift_hold_adj(rules,I),rules,I,nm)

def candidates(rows,space_side,rules):
    I=keyinfo(rows)
    bad=[]
    for bg,n in BI.items():
        a,c=bg[0],bg[1]
        w,altable=wsfb(a,c,I)
        if w==0: continue
        pen=(6*w) if not altable else 2.2*w   # T7: a covered pair costs about 0.36 of a full one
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
            if x!=z and I[x]['f']==I[z]['f']: pen+=3.0 if not (I[x]['alt'] or I[z]['alt']) else 1.1
            w,altable=wsfb(y,z,I)
            if w: pen+=(6*w) if not altable else 2.2*w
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
            if x!=z and I[x]['f']==I[z]['f']: pen+=3.0 if not (I[x]['alt'] or I[z]['alt']) else 1.1
            w,altable=wsfb(y,z,I)
            if w: pen+=(6*w) if not altable else 2.2*w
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
    """The rules with one more. T9: rules that would claim the same key press are dropped, so a better rule can
    take the place of an earlier one (the score then decides)."""
    r=_copy(rules); k=cand[0]
    def drop1(a,keys):
        for (y,),c in cycles(r['adapt'],1):
            if y==a and set(c)&set(keys):
                for t in c: r['adapt'].pop((a,t),None)
    def drop2(y,keys,x=None):
        for p in [p for p in r['adapt2'] if p[1]==y and p[2] in keys and x in (None,p[0])]:
            q=r['adapt2'].pop(p,None)
            if q is not None: r['adapt2'].pop((p[0],y,q),None)
    if k=='cswap': r['cswap'][cand[1]]=cand[2]
    elif k=='magic2': r['mswap'].pop(cand[2],None); r['magic2'][(cand[1],cand[2])]=cand[3]
    elif k=='adapt2':
        x,y,z,b=cand[1:]; drop2(y,(z,b),x)
        if y in r['mswap'] and set((z,b))&{y,*r['mswap'][y]}: r['mswap'].pop(y)
        r['adapt2'][(x,y,z)]=b; r['adapt2'][(x,y,b)]=z
    elif k=='mswap':
        a,c,x=cand[1:]; r['magic'].pop(a,None); drop1(a,(a,c,x)); drop2(a,(a,c,x))
        for p in [p for p in r['magic2'] if p[1]==a]: del r['magic2'][p]
        r['mswap'][a]=[c,x]
    elif k=='thumb': r['thumb'][cand[2]]=cand[1]
    elif k=='magic': r['mswap'].pop(cand[1],None); r['magic'][cand[1]]=cand[2]
    elif k=='adapt':
        a,c,b=cand[1:]; drop1(a,(c,b))
        if a in r['mswap'] and set((c,b))&{a,*r['mswap'][a]}: r['mswap'].pop(a)
        r['adapt'][(a,c)]=b; r['adapt'][(a,b)]=c
    elif k=='rot':      # T12: three keys after one letter: p is typed with q's key, q with r's, r with p's
        a,*c=cand[1:]; drop1(a,c)
        if a in r['mswap'] and set(c)&{a,*r['mswap'][a]}: r['mswap'].pop(a)
        for i,t in enumerate(c): r['adapt'][(a,t)]=c[(i+1)%3]
    elif k=='chiral': r['chiral']=not r['chiral']
    elif k=='wpair':
        for w in [w for w,b in r['wpair'].items() if w[0]==cand[1][0] and b==cand[2]]: del r['wpair'][w]
        r['wpair'][cand[1]]=cand[2]
    for w in wpair_drop(r): r['wpair'].pop(w,None)
    return r

# Rule budget: each rule is something to learn, which the score does not charge for.
# Adaptive-swap designs use about 4-8 rules; a swap (two entries with the same trigger
# exchanging two keys) counts as one rule.
MAX_ADAPT=MAX_MAGIC=MAX_MSWAP=MAX_MAGIC2=MAX_ADAPT2=MAX_CSWAP=999   # one-key Magic: limited only by the rarely doubled keys
def adapt_rule_count(adapt):
    return len(cycles(adapt,1))
def within_budget(rules):
    return (adapt_rule_count(rules.get('adapt',{}))<=MAX_ADAPT and len(rules.get('magic',{}))<=MAX_MAGIC
            and len(rules.get('mswap',{}))<=MAX_MSWAP and len(rules.get('magic2',{}))<=MAX_MAGIC2 and adapt2_rule_count(rules.get('adapt2',{}))<=MAX_ADAPT2
            and len(rules.get('cswap',{}))<=MAX_CSWAP and cswap_ok(rules) and swaps_ok(rules))
def swaps_ok(rules):
    """After a given letter (or two) the swaps only trade keys among themselves, so every letter stays typable.
    T9: and no two rules claim the same key press: a Magic swap after y uses Magic, its letter's key and its repeat
    key, so no swap after y may use those keys and no two-key Magic rule may end in y; a two-key swap after x y may
    not use a key that a one-key swap after y already moves."""
    g={}; ad=rules.get('adapt',{}); a2=rules.get('adapt2',{}); ms=rules.get('mswap',{})
    for (a,c),b in ad.items(): g.setdefault((a,),[]).append((c,b))
    for (x,y,z),k in a2.items(): g.setdefault((x,y),[]).append((z,k))
    if not all({c for c,_ in v}=={b for _,b in v} and len({b for _,b in v})==len(v) for v in g.values()): return False
    if set(ms)&set(rules.get('magic',{})): return False
    if any(c==x or a in (c,x) for a,(c,x) in ms.items()): return False
    for a,(c,x) in ms.items():
        busy={a,c,x}
        if any(p==a and q in busy for p,q in ad): return False
        if any(y==a and z in busy for _,y,z in a2): return False
        if any(y==a for _,y in rules.get('magic2',{})): return False
    return True      # (T12: a two-letter swap wins over a one-letter one, see a2_full)
def cswap_ok(rules):
    """Chiral swaps: every letter in one pair at most, and never paired with itself."""
    cs=rules.get('cswap',{})
    lets=list(cs)+list(cs.values())
    return len(set(lets))==len(lets)
RULE_THR=0.15  # a Magic / adaptive / magic-swap rule must improve the score by at least this much to be kept

def _copy(rules):
    return {'magic':dict(rules.get('magic',{})),'adapt':dict(rules.get('adapt',{})),'chiral':rules.get('chiral',False),
            'thumb':dict(rules.get('thumb',{})),'mswap':{k:list(v) for k,v in rules.get('mswap',{}).items()},
            'magic2':dict(rules.get('magic2',{})),'adapt2':dict(rules.get('adapt2',{})),'cswap':dict(rules.get('cswap',{})),
            'shiftp':dict(rules.get('shiftp') or {}),'wpair':dict(rules.get('wpair') or {})}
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
    for (a,),c in cycles(rules.get('adapt',{}),1):
        r=_copy(rules)
        for t in c: r['adapt'].pop((a,t),None)
        out.append((('adapt' if len(c)==2 else 'rot',a,*c),r))
    if rules.get('chiral'):
        r=_copy(rules); r['chiral']=False; out.append((('chiral',),r))
    for a,b in rules.get('cswap',{}).items():
        r=_copy(rules); r['cswap'].pop(a,None); out.append((('cswap',a,b),r))
    for w,b in (rules.get('wpair') or {}).items():
        r=_copy(rules); del r['wpair'][w]; out.append((('wpair',w,b),r))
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

def rule_symbols(rules):
    """Every character a Magic / adaptive / swap rule mentions (trigger, typed letter or key)."""
    used=set()
    for k,v in rules.get('magic',{}).items(): used|={k,v}
    for (a,c),b in rules.get('adapt',{}).items(): used|={a,c,b}
    for k,v in rules.get('mswap',{}).items(): used|={k,*v}
    for (x,y),z in rules.get('magic2',{}).items(): used|={x,y,z}
    for (x,y,z),k in rules.get('adapt2',{}).items(): used|={x,y,z,k}
    for a,b in rules.get('cswap',{}).items(): used|={a,b}
    return used

def stack_for(rows,sp):
    """T5: the Shift-stacked symbols for these rows. A symbol with a key of its own (" and ? on the
    pinky alt keys) is typed with that key and leaves the Shift layer; every other symbol of
    DEFAULT_SHIFTP is stacked, one that had no key yet starting on its default key (or a free one)."""
    on={t for r in rows for t in r.split()}
    out={s:b for s,b in sp.items() if s not in on}
    for s,b in DEFAULT_SHIFTP.items():
        if s in on or s in out: continue
        free=[k for k in STACK_SYMS if k in on and k not in out.values()]
        out[s]=b if (b in on and b not in out.values()) else (free[0] if free else b)
    return out

def best_shiftp(rows,rules,flips=False,tag='sp',log=print,score_fn=None):
    """T5: the best keys for the Shift-stacked symbols. Every way to put them on the board's
    punctuation keys is scored (with the pinky alt keys, : and ! on 6 keys: 30 ways; without them,
    " ? : ! on 4 keys: 24 ways), each on the same typed text
    relabelled (t3_emissions), so it costs one typing of the text plus the scoring.
    flips=True: a punctuation key may also trade its two symbols (base <-> Shift), one key at a time
    while that pays, each followed by a new pairing search; only when the symbol going to Shift is
    the rarer one, and keys whose symbols a rule uses keep theirs.
    score_fn(rows, rules): scores one option instead of eval_many (compare.py, for a layout whose
    Magic is a finger key). Returns (rows, rules, score)."""
    import itertools
    if rules.get('shiftp'):
        sp=stack_for(rows,rules['shiftp'])
        if sp!=rules['shiftp']: rules=dict(rules,shiftp=sp)
    sp=dict(rules.get('shiftp') or {})
    if not sp:
        return rows,rules,(score_fn(rows,rules) if score_fn else eval_rules(rows,0,rules,tag=tag+'0'))
    def best_of(rw,sp_):
        on={t for r in rw for t in r.split()}
        keys=[s for s in STACK_SYMS if s in on and s not in sp_]
        syms=sorted(sp_)
        opts=[dict(zip(syms,p)) for p in itertools.permutations(keys,len(syms))] if len(keys)>=len(syms) else [sp_]
        sc=[score_fn(rw,dict(rules,shiftp=o)) for o in opts] if score_fn else eval_many([(rw,0,dict(rules,shiftp=o)) for o in opts],tag=tag)
        b=max(range(len(opts)),key=lambda i:sc[i])
        return sc[b],rw,opts[b]
    best=best_of(rows,sp)
    if flips:
        used=rule_symbols(rules)
        # Shift is not in the typed sequence (a chord), so the score can't see the extra Shift
        # presses a flip makes: a key only trades its symbols when the one going to Shift is the
        # rarer of the two (fewer Shift presses, never more)
        cnt={c:RAW_CASE.count(c) for c in STACK_SYMS}
        for _ in range(2):
            tried=[]
            for s,b in best[2].items():
                if s in used or b in used or cnt[b]>=cnt[s]: continue
                rw2=[' '.join(s if t==b else t for t in r.split()) for r in best[1]]
                sp2={x:(s if y==b else y) for x,y in best[2].items() if x!=s}; sp2[b]=s
                tried.append(best_of(rw2,sp2))
            top=max(tried,key=lambda t:t[0]) if tried else None
            if not top or top[0]<=best[0]+1e-9: break
            log(f'  flip: {best[0]:.4f} -> {top[0]:.4f}  {top[2]}')
            best=top
    return best[1],dict(rules,shiftp=best[2]),best[0]
