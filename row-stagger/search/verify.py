"""An independent check of the rules: a keyboard simulator that knows only the rules is fed the key presses the
search scores, and must type the original text back."""
import collections
import driver as d

def simulate(keys, held, ru, I):
    magic=ru.get('magic',{}); ms=ru.get('mswap',{}); m2=ru.get('magic2',{}); cs=ru.get('cswap') or {}
    ad={(p,k):c for (p,c),k in ru.get('adapt',{}).items()}
    a2={(x,y,k):z for (x,y,z),k in d.a2_full(ru).items()}
    sym={b:s for s,b in (ru.get('shiftp') or {}).items() if s not in I and b in I}
    aside=d.T3.get('aside',0); hand={k:(0 if v['f']<=4 else 1) for k,v in I.items()}
    hand.update({d.XA:aside,d.XB:1-aside,d.SHIFT:aside,'@':aside,d.ENTER:1-aside,' ':1-aside})
    pair={}
    for a,b in cs.items():
        if a in hand and b in hand and hand[a]!=hand[b]: pair[a]=(b,hand[a]); pair[b]=(a,hand[a])
    out=[]; p1=p2=''; mg=False; last=None; use=collections.Counter()
    tx=(d.T3 or {}).get('x'); mir=dict(zip((d.XA,d.XB),d.mirrored(d.T3)))
    wp={(w[0],b):w[1:]+' ' for w,b in (ru.get('wpair') or {}).items()}
    for k,h in zip(keys,held):
        if '\ue100'<=k<'\ue180':      # T15: a second key held together with the first: a word pair
            b=chr(ord(k)-d.WP); w=wp.get((p1,b)) if p2 in (' ','\n') else None
            if w: out.append(w); use['wpair']+=1; p2,p1=(w[-2] if len(w)>1 else p1),' '
            else: out.append('?!')
            mg=False; last=hand.get(b,last); continue
        kh=hand.get(k); mk=bool(mir.get(k))
        if mk: k=mir[k]      # a mirrored key is its letter's key once more
        elif tx and k in (d.XA,d.XB): k=tx      # the thumb letter's key
        if k==d.SHIFT: last=kh; continue
        if k==d.ENTER: out.append('\n'); p2,p1,mg=p1,' ',False; last=kh; continue      # T29: after Enter a word starts, as after Space
        if not mk and k in pair and last==pair[k][1]: k=pair[k][0]; use['cswap']+=1
        if kh is not None: last=kh
        if h and k in sym: out.append(sym[k]); use['capital']+=sym[k].isupper(); p2,p1,mg=p1,(sym[k].lower() if sym[k].isupper() else '\x01'),False; continue   # Shift + a punctuation key is always its Shift symbol
        act=p1 in d.RULECH and not mg; c=k; nm=False
        if k=='@':
            nm=True
            if act and (p2,p1) in m2: c=m2[(p2,p1)]; use['magic2']+=1
            elif act and p1 in ms: c=ms[p1][0]; use['mswap']+=1
            elif act and p1 in magic: c=magic[p1]; use['magic']+=1
            else: c=p1; use['repeat']+=1
        elif act and (p2,p1,k) in a2:      # (with Shift held, a swap with a punctuation key is off: the key types its own letter)
            if not (h and {k,a2[(p2,p1,k)]}&d.SYMKEYS): c=a2[(p2,p1,k)]; use['adapt2']+=1
        elif act and not h and p1 in ms and k==ms[p1][1]: c=p1; use['mswap']+=1
        elif act and not h and p1 in ms and k==ms[p1][0]: c=ms[p1][1]; use['mswap']+=1
        elif act and (p1,k) in ad and not (h and {k,ad[(p1,k)]}&d.SYMKEYS): c=ad[(p1,k)]; use['adapt']+=1
        if len(c)>1:      # T12: Magic typed several letters; rules go on from the last two on the screen
            out.append(c); use['several']+=1; p2,p1,mg=c[-2],c[-1],False; continue
        out.append(c.upper() if h and c.isalpha() else c); p2,p1,mg=p1,c,nm
    return ''.join(out),use

def check(rows, rules):
    """(wrong ASCII characters, characters, how often each kind of rule fired, examples)"""
    raw=d.RAW_CASE
    I=d.keyinfo(rows); ru=dict(rules, shiftp={s:b for s,b in (rules.get('shiftp') or {}).items() if b in I and s not in I})
    keys,held=d.typed(rows,ru); got,use=simulate(keys,held,ru,I); got=''.join(got)
    bad=[i for i in range(min(len(got),len(raw))) if got[i]!=raw[i] and raw[i].lower() in d.troter.CODE]
    ex=collections.Counter((raw[max(0,i-3):i+1],got[max(0,i-3):i+1]) for i in bad).most_common(5)
    return len(bad)+abs(len(got)-len(raw)),len(raw),dict(use),ex
