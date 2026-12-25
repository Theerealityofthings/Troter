"""What the search knows about the text, the board's letters and the typing rules, and how it asks Troter's scorer for a score."""
import json, re, sys, math, os
from collections import Counter
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import mk, troter
from troter import cycles, swaps2 as a2_full
CORPUS=os.environ.get('TETRA_CORPUS') or 'type_web+type_reddit+type_quotes+type_chat'      # T33: the four types of typing, equal parts (it was mix9: web pages, Reddit and quotes)
def read_corpus(spec):
    """T33: 'a+b:1500000+c' = the files a, b and c of this folder one after the other; ':n' takes n characters of that file, in 20 pieces spread evenly over it"""
    out=[]
    for part in spec.split('+'):
        f,_,n=part.partition(':'); t=open(os.path.join(HERE,f),encoding='utf8',errors='ignore').read()
        if n and int(n)<len(t): t='\n'.join(t[i*len(t)//20:i*len(t)//20+int(n)//20] for i in range(20))
        out.append(t)
    return '\n'.join(out)
RAW_CASE=re.sub('[\ue000-\ue1ff]','',troter.clean(read_corpus(CORPUS)))
RAW=RAW_CASE.lower()
DEAD=''
SHARE_NEAR=10.7   # alt within this many mm counts as a shared key in reports and candidate scoring
def altd(tok):
    """Distance (mm) of the nearest alt finger in an altFingermap token, 99 if none."""
    if tok=='-': return 99
    ds=[float(t.split('@')[1]) if '@' in t else (17.0 if t.startswith('r') else 5.0) for t in tok.split('+')]
    return min(ds)
LETTERS=set('abcdefghijklmnopqrstuvwxyz')
SYMKEYS=set(".,'-")
RULECH=LETTERS|SYMKEYS|{' '}   # T10: Space can trigger a rule too (the first letter of a word)   # characters rules can act on in the Tetra thumb setup (punctuation like letters)
# T5: Shift-stacked punctuation. Shift does nothing for a punctuation key, so each one also carries a
# symbol on Shift. rules['shiftp'] = {symbol: base key}: the symbol is typed as Shift + that key, like a
# capital (Shift pressed once and held through a run). Which key carries which symbol is searched
# (best_shiftp); a symbol whose base key is not on the board is not typed (left out, as before).
STACK_SYMS=['.',',',"'",'-','"','?',':','!']   # the symbols that live on the punctuation keys
DEFAULT_SHIFTP={'"':"'",'?':'.',':':',','!':'-'}   # where a search starts (a symbol with a key of its own leaves it: stack_for)
N=len(RAW)
BI=Counter(RAW[i:i+2] for i in range(N-1))
DBL={c:BI[c+c]/N for c in LETTERS}
MONO=Counter(c for c in RAW if c in LETTERS)
# letters free for non-repeat magic outputs: doubled in under 0.1% of their uses
MONO.update(c for c in RAW if c in ".,'-")
LOWDBL=sorted(c for c in RULECH if MONO[c] and BI[c+c]/MONO[c] < 0.001)
# exception: 'ww' only shows up in WWE / WWF / WWII / www. web addresses, not in normal words
if 'w' not in LOWDBL: LOWDBL=sorted(LOWDBL+['w'])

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
# ---------- corpus transform ----------
# ---------- Tetra thumbs: Shift + Magic + thumb letter on one thumb, Enter + Space + the same
# letter on the other; optional chiral duplicate of a letter on finger keys ----------
T3=None   # None, or dict(x=thumb letter or None, dup=duplicated finger letter or None,
          #               mode='opp'|'same', A=[3 of shift,magic,x], B=[3 of enter,space,x], aside=0|1,
          #               xa/xb: a copy of x on thumb A / thumb B (default both), xf: x also keeps its finger key)
def shift_letter(T):
    """T24: True when a letter shares Shift's thumb: its capital would need that thumb twice in a row, so no layout may do it. (A symbol may be there: it has no capital.)"""
    return bool(T and T.get('x') and T['x'] in LETTERS and T.get('xa',True))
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
    if T3 and T3.get('x'):      # T25: nothing beside Space; a letter beside Shift only with its capital on a finger key
        if not T3.get('xa',True) or T3.get('xb'): return False
        if shift_letter(T3) and (rules.get('shiftp') or {}).get(T3['x'].upper()) not in {t for r in rows for t in r.split()}: return False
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
    on={t for r in rows for t in r.split()}; own=on|{(T3 or {}).get('x')}      # T24: a symbol on the thumb has its own key, and nothing is stacked on it (Shift is that same thumb)
    C=T3['x'].upper() if shift_letter(T3) else None      # T25: the capital of a letter that shares Shift's thumb goes on Shift + a symbol's finger key
    out={s:b for s,b in sp.items() if s not in own and b in on and (not s.isupper() or s==C)}
    for s,b in [*DEFAULT_SHIFTP.items(),*([(C,',')] if C else [])]:
        if s in own or s in out: continue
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
        if not score_fn and len(opts)>8:      # T25: many ways: the shorter text first
            q=eval_many([(rw,0,dict(rules,shiftp=o)) for o in opts],tag=tag,screen=True); opts=[opts[i] for i in sorted(range(len(opts)),key=lambda i:-q[i])[:4]]+[o for o in opts if o==sp_]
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

# ---------- the score: Troter's scorer (troter.c, troter.py, prices.toml)
_ENG={}; COVER=1.0      # COVER: what covering a key costs, to see how much a result depends on it
def engine():
    if COVER not in _ENG:
        e=_ENG[COVER]=troter.Scorer(prices=troter.PriceList(cover=COVER)); e.add_text('all',RAW_CASE,cleaned=True); e.add_text('screen',SCREEN_RAW_CASE,cleaned=True)
    return _ENG[COVER]
SCREEN_RAW_CASE=RAW_CASE[:2500000]
def set_screen(t):
    """The shorter text for quick scores."""
    global SCREEN_RAW_CASE
    SCREEN_RAW_CASE=t; _ENG.clear()
def rule_price(rules): return -engine().rule_price(rules)
def on_board(rows,rules,thumb_magic=True):
    """(board with this stagger, thumb keys)"""
    th=thumbs_for(0,rules); x=(T3 or {}).get('x'); xa,xb,xf=t3_copies(T3)
    if not thumb_magic: th=[['skip' if k=='@' else k for k in t] for t in th]      # Magic is a finger key there
    if x: assert xa!=xb and not xf,'a thumb letter has one key'; th=[[x if k==(XA if xa else XB) else k for k in t] for t in th]
    return mk.layout(rows_for(rows,rules),th),th
def evaluate(rows,rules,screen=False,thumb_magic=True):
    lay,th=on_board(rows,rules,thumb_magic); return engine().evaluate(lay,rows,rules,th,T3,'screen' if screen else 'all')
def eval_rules(rows,space_side,rules,tag=''): return evaluate(rows,rules)['score']
def eval_many(items,tag='',screen=False,t3s=None):
    """Scores of many (rows, 0, rules). t3s: a thumb setup for each, instead of the current one."""
    global T3,LASTQ
    saved=T3; out=[]
    try:
        for i,(rows,_,rules) in enumerate(items):
            if t3s is not None: T3=t3s[i]
            out.append(evaluate(rows,rules,screen))
    finally: T3=saved
    LASTQ=[r['score']-troter_saved(r)-r['rules_cost'] for r in out]
    return [r['score'] for r in out]
def troter_saved(r): return engine().p.text['saved_press']*r['saved']
def improve(rows,rules,tag=''):
    """Trades letters while it gets better. The climb keeps the text of the layout it starts from, so its result is checked with its own text and kept only if it really is better (up to 3 times)."""
    cur=evaluate(rows,rules)['score']
    for _ in range(3):
        lay,th=on_board(rows,rules); new=engine().climb(lay,rows,rules,th,T3,pins_for(rules))
        if new==rows or not complete(new,rules): break
        s=evaluate(new,rules)['score']
        if s<=cur+1e-9: break
        rows,cur=new,s
    return rows
def typed(rows,rules):
    """(the key presses for the text as one string, held flags), for verify.py"""
    lay,th=on_board(rows,rules); e=engine(); _,_,keys=e.board(lay,rows,th); return e._grams(rules,keys,T3 or {},'all',want=True)
def unclean(r):
    r=troter.from_json(r)
    for k,v in (('thumb',{}),('chiral',False),('magic',{}),('mswap',{}),('cswap',{}),('wpair',{})): r.setdefault(k,v)
    if 'shiftp' not in r: r['shiftp']=dict(DEFAULT_SHIFTP)
    return r
def clean(r): return {k:(v if k not in ('adapt','magic2','adapt2') else {''.join(q):b for q,b in v.items()}) for k,v in r.items()}
