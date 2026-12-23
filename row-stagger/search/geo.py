import driver as d, mk
U=19.05; C=110.0
GOLD={'P':[(17.7455,9.1460),(19.8331,24.0),(21.9207,38.8540)],'R':[(37.522,-2.0),(37.522,13.0),(37.522,28.0)],
      'M':[(54.521,-6.5),(54.521,8.5),(54.521,23.5)],'I':[(71.52,-2.0),(71.52,13.0),(71.52,28.0)],'A':[(88.52,0.0),(88.52,15.0),(88.52,30.0)]}
GOLD_T=[(62.192,43.042),(76.681,46.924),(91.170,50.806)]
ROW_T=[(62.086,44.685),(76.575,48.567),(91.064,52.449)]
HOME=[21.52,37.52,54.52,71.52,88.52]
CUR={}
# Tetra thumbs (TETRA_THUMBS): 'row' = a straight row of 3 thumb keys (15 x 15 mm units, 14.75 mm
# caps) one row under the bottom row, centred under the index column, so the thumb can also press a
# bottom-row key whose centre sits over one of its keys (thumb alt, TETRA_THUMB_ALT=0 turns that off);
# 'splay' = the older fanned thumb arc (ROW_T)
import os as _os
THUMB_STYLE = _os.environ.get('TETRA_THUMBS', 'row')
THUMB_ALT = _os.environ.get('TETRA_THUMB_ALT', '1') != '0'
THUMB_PITCH = 15.0   # thumb keys: 15 x 15 mm units
def thumb_keys(cs):
    if THUMB_STYLE == 'row':
        y = 28.0 + 15.0          # one row pitch under the bottom row (flat board)
        mid = 71.52              # the middle (resting) thumb key sits under the index column
        return [(mid - THUMB_PITCH, y), (mid, y), (mid + THUMB_PITCH, y)]
    return GOLD_T if cs == 'golden' else ROW_T
def mirror(pts): return [(2*C-x,y) for x,y in reversed(pts)]
def u(p): return [round(p[0]/U,4),round(p[1]/U,4)]
def set_geom(kind, s=0.0, trot_alt=False, alt_min=0.375):
    if kind=='gold':
        rows=[[GOLD[c][r] for c in 'PRMIA'] for r in range(3)]; T=GOLD_T
    else:
        rows=[[(x-s*17,-2.0) for x in HOME],[(x,13.0) for x in HOME],[(x-s*17,28.0) for x in HOME]]; T=ROW_T
    phys=[[u(p) for p in r+mirror(r)] for r in rows]
    tp=[[u(p) for p in T],[u(p) for p in mirror(T)]]
    F=["0 1 2 3 3 6 6 7 8 9"]*3
    if kind=='gold':
        A=["- - - 2 - - - - - -","- - - 2 - - - - - -","- - - - - - - - - -"] if trot_alt else ["- - - - - - - - - -"]*3
    else:
        a="- 0 1 2 - - 7 8 9 -" if s>=alt_min else "- - - - - - - - - -"
        A=[a,"- - - - - - - - - -",a]
    d.FING=[l.split() for l in F]; d.ALT=[l.split() for l in A]
    def layout(rws,thumbs3):
        return {"layout":{"fingers":rws,"thumbs":[" ".join(t) for t in thumbs3]},
                "fingermap":F,"altFingermap":A,
                "board":{"isRowStaggered":True,"rowOrColumnStagger":[0,0,0]},
                "physical":phys,"thumbPhysical":tp,"scissorRowPitch":round(15/U,4)}
    mk.layout=layout
TROT=["q l d w k j f o u .","n r t s g y h a e i","b x m c v z p ' ; ,"]
TROT_MAGIC={'a':'o','b':'l','c':'s','d':'m','e':'u','f':'y','g':'s','h':'y','k':'y','n':'d','o':'a','p':'h','r':'l','s':'c','t':'m','u':'e','w':'s','y':'p','z':'y'}
TROT_ADAPT={}
for a,(x,y) in {'c':('x','k'),'l':('r','h'),'p':('y',"'"),'s':('x','k'),'w':('s','q')}.items():
    TROT_ADAPT[(a,y)]=x; TROT_ADAPT[(a,x)]=y
def trot_rules(constrained):
    m={k:v for k,v in TROT_MAGIC.items() if (not constrained or k in d.LOWDBL)}
    return {'magic':m,'adapt':dict(TROT_ADAPT),'chiral':False,'thumb':{}}

# Per-column stagger: offsets in half keys (8.5 mm) for each column P R M I A,
# -1 = toward the pinky, +1 = toward the index side. Must be non-decreasing
# from pinky to alt column or neighbouring caps would overlap.
LF=[0,1,2,3,3]
def set_cols(top,bot):
    for o in (top,bot):
        assert all(o[i]<=o[i+1] for i in range(4)), o
    rows=[[(HOME[c]+8.5*top[c],-2.0) for c in range(5)],[(x,13.0) for x in HOME],[(HOME[c]+8.5*bot[c],28.0) for c in range(5)]]
    phys=[[u(p) for p in r+mirror(r)] for r in rows]
    tp=[[u(p) for p in ROW_T],[u(p) for p in mirror(ROW_T)]]
    F=["0 1 2 3 3 6 6 7 8 9"]*3
    def altrow(o):
        L=[]
        for c in range(5):
            n=c+o[c] if o[c] else None
            a='-'
            if n is not None and 0<=n<=4 and LF[n]!=LF[c]: a=str(LF[n])
            L.append(a)
        R=[('-' if a=='-' else str(9-int(a))) for a in reversed(L)]
        return ' '.join(L+R)
    A=[altrow(top),"- - - - - - - - - -",altrow(bot)]
    d.FING=[l.split() for l in F]; d.ALT=[l.split() for l in A]
    def layout(rws,thumbs3):
        return {"layout":{"fingers":rws,"thumbs":[" ".join(t) for t in thumbs3]},
                "fingermap":F,"altFingermap":A,
                "board":{"isRowStaggered":True,"rowOrColumnStagger":[0,0,0]},
                "physical":phys,"thumbPhysical":tp,"scissorRowPitch":round(15/U,4)}
    mk.layout=layout
    return A
import itertools
def monotone():
    return [o for o in itertools.product((-1,0,1),repeat=5) if all(o[i]<=o[i+1] for i in range(4))]

# Pinky column on its own: no row stagger, optional column stagger (dy, mm lower),
# splay (deg, top tilts outward) and extra outward offset (mm). Other columns use
# offsets o (R M I A) in half keys as in set_cols.
import math
def _rect(cx,cy,w,h,ang):
    c,s=math.cos(math.radians(ang)),math.sin(math.radians(ang))
    return [(cx+dx*c-dy*s,cy+dx*s+dy*c) for dx,dy in ((-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2))]
def _overlap(A,B):
    for P in (A,B):
        for i in range(4):
            x1,y1=P[i]; x2,y2=P[(i+1)%4]; nx,ny=y2-y1,x1-x2
            pa=[nx*x+ny*y for x,y in A]; pb=[nx*x+ny*y for x,y in B]
            if max(pa)<=min(pb) or max(pb)<=min(pa): return False
    return True
def pinky_geom(dy,splay,extra,o):
    # o: offsets for R M I A, same for top and bottom
    p1=(HOME[0]-extra,13.0+dy)
    a=math.radians(splay)
    # column direction rotated: top key goes up and outward (toward -x)
    P=[(p1[0]-15*math.sin(a)*k*-1*-1 if False else p1[0]+15*math.sin(a)*(k), p1[1]+15*math.cos(a)*k) for k in (-1,0,1)]
    # k=-1 top: x = p1 - 15 sin(a) (outward), y = p1 - 15 cos(a)
    P=[(p1[0]+15*math.sin(a)*k, p1[1]+15*math.cos(a)*k) for k in (-1,0,1)]
    rows=[]
    for r,y in ((0,-2.0),(1,13.0),(2,28.0)):
        ks=[P[r]]
        for c in range(1,5):
            off=0 if r==1 else o[c-1]
            ks.append((HOME[c]+8.5*off,y))
        rows.append(ks)
    rects=[[_rect(x,y,14.75 if c==0 else 16.75,14.75,-splay if c==0 else 0) for c,(x,y) in enumerate(row)] for row in rows]
    allr=[(r,c,rects[r][c]) for r in range(3) for c in range(5)]
    for i in range(len(allr)):
        for j in range(i+1,len(allr)):
            if _overlap(_rect_pad(allr[i][2]),allr[j][2]): return None
    return rows
def _rect_pad(R):
    cx=sum(x for x,_ in R)/4; cy=sum(y for _,y in R)/4
    return [(cx+(x-cx)*(1+0.25/15),cy+(y-cy)*(1+0.25/15)) for x,y in R]
def set_pinky(dy,splay,extra,o):
    rows=pinky_geom(dy,splay,extra,o)
    if rows is None: return None
    phys=[[u(p) for p in r+mirror(r)] for r in rows]
    tp=[[u(p) for p in ROW_T],[u(p) for p in mirror(ROW_T)]]
    F=["0 1 2 3 3 6 6 7 8 9"]*3
    p1x=rows[1][0][0]
    def altrow(r):
        L=['-']
        for c in range(1,5):
            off=o[c-1]; a='-'
            if off<0:
                if c==1:
                    if abs(rows[r][1][0]-p1x)<=10: a='0'
                else:
                    n=c-1; a=str(LF[n]) if LF[n]!=LF[c] else '-'
            elif off>0 and c<4:
                n=c+1; a=str(LF[n]) if LF[n]!=LF[c] else '-'
            L.append(a)
        R=[('-' if x=='-' else str(9-int(x))) for x in reversed(L)]
        return ' '.join(L+R)
    A=[altrow(0),"- - - - - - - - - -",altrow(2)]
    d.FING=[l.split() for l in F]; d.ALT=[l.split() for l in A]
    def layout(rws,thumbs3):
        return {"layout":{"fingers":rws,"thumbs":[" ".join(t) for t in thumbs3]},
                "fingermap":F,"altFingermap":A,
                "board":{"isRowStaggered":True,"rowOrColumnStagger":[0,0,0]},
                "physical":phys,"thumbPhysical":tp,"scissorRowPitch":round(15/U,4)}
    mk.layout=layout
    return A

# General board: column stagger (per-column dy, mm, + = lower; pinky splay deg)
# combined with per-key half-key row offsets. Returns None if keycaps collide.
COLSTAG={'flat':dict(dy=[0,0,0,0,0],splay=0),
         'golden':dict(dy=[11.0,0.0,-4.5,0.0,2.0],splay=8,px=-1.69)}
STEP=0.5   # offset unit, fraction of a 17 mm key
def board(cs,top,bot):
    C=COLSTAG[cs]; rows=[]; angs=[]
    for r,(base,o) in enumerate(((-2.0,top),(13.0,(0,)*5),(28.0,bot))):
        row=[];ar=[]
        for c in range(5):
            x=HOME[c]+17*STEP*o[c]; y=base+C['dy'][c]; a=0
            if c==0 and C['splay']:
                a=C['splay']; k=r-1
                x=HOME[0]+C.get('px',0)+17*STEP*o[c]+15*math.sin(math.radians(a))*k; y=13.0+C['dy'][0]+15*math.cos(math.radians(a))*k
            row.append((x,y)); ar.append(a)
        rows.append(row); angs.append(ar)
    R=[_rect(x,y,14.75 if c==0 else 16.75,14.75,-angs[r][c]) for r in range(3) for c,(x,y) in enumerate(rows[r])]
    for i in range(len(R)):
        for j in range(i+1,len(R)):
            if _overlap(_rect_pad(R[i]),R[j]): return None
    return rows
def set_board(cs,top,bot):
    rows=board(cs,top,bot)
    if rows is None: return None
    phys=[[u(p) for p in r+mirror(r)] for r in rows]
    T=GOLD_T if cs=='golden' else ROW_T
    tp=[[u(p) for p in T],[u(p) for p in mirror(T)]]
    F=["0 1 2 3 3 6 6 7 8 9"]*3
    def altrow(o):
        L=[]
        for c in range(5):
            n=c+o[c] if o[c] else None; a='-'
            if n is not None and 0<=n<=4 and LF[n]!=LF[c]: a=str(LF[n])
            L.append(a)
        R=[('-' if a=='-' else str(9-int(a))) for a in reversed(L)]
        return ' '.join(L+R)
    def altrow_d(r):
        # share with the neighbouring finger whose column (at its home key) is within SHARE_MM
        L=[]
        for c in range(5):
            x=rows[r][c][0]; best=None
            for n in (c-1,c+1):
                if 0<=n<=4 and LF[n]!=LF[c]:
                    dist=abs(x-rows[1][n][0])
                    if dist<=SHARE_MM and (best is None or dist<best[0]): best=(dist,n)
            L.append(str(LF[best[1]]) if best else '-')
        R=[('-' if a=='-' else str(9-int(a))) for a in reversed(L)]
        return ' '.join(L+R)
    A=[altrow_d(0),"- - - - - - - - - -",altrow_d(2)]
    d.FING=[l.split() for l in F]; d.ALT=[l.split() for l in A]
    def layout(rws,thumbs3):
        return {"layout":{"fingers":rws,"thumbs":[" ".join(t) for t in thumbs3]},
                "fingermap":F,"altFingermap":A,
                "board":{"isRowStaggered":True,"rowOrColumnStagger":[0,0,0]},
                "physical":phys,"thumbPhysical":tp,"scissorRowPitch":round(15/U,4)}
    mk.layout=layout
    return A
def all_boards():
    out=[]
    for cs in COLSTAG:
        for t in monotone():
            for b in monotone():
                if board(cs,t,b) is not None: out.append((cs,t,b))
    return out

# ---------------------------------------------------------------------------
# Pinky-column family: pinky has its own straight column with column stagger
# (dy, mm lower than the home row) and splay (deg, top tilts outward). Ring,
# middle, index and alt keep a flat home row; every top and bottom key has its
# own sideways offset (fraction of a 17 mm key, - toward pinky, + toward index).
# The pinky column is pushed outward only as far as needed to clear the keys.
# A top/bottom key is shared with the neighbouring finger whose column is
# within SHARE_MM of the key centre (horizontally, at that key's height).
SHARE_MM = 10.7
def pinky_rows(dy, splay, top, bot):
    a = math.radians(splay)
    def build(px):
        P = [(px + 15*math.sin(a)*k, 13.0+dy + 15*math.cos(a)*k) for k in (-1, 0, 1)]
        rows = []
        for r, (y, o) in enumerate(((-2.0, top), (13.0, (0, 0, 0, 0)), (28.0, bot))):
            rows.append([P[r]] + [(HOME[c] + 17*o[c-1], y) for c in range(1, 5)])
        return rows
    def ok(rows):
        R = [_rect(x, y, 14.75 if c == 0 else 16.75, 14.75, -splay if c == 0 else 0)
             for row in rows for c, (x, y) in enumerate(row)]
        for i in range(len(R)):
            for j in range(i+1, len(R)):
                if _overlap(_rect_pad(R[i]), R[j]):
                    return False
        return True
    # the R..A keys must not collide among themselves (pinky far away)
    if not ok(build(-200)):
        return None, None
    px = HOME[0]
    while px > HOME[0] - 14:
        rows = build(px)
        if ok(rows):
            return rows, px
        px -= 0.25
    return None, None
def pinky_alt(rows, px, dy, splay):
    a = math.radians(splay)
    def colx(n, y):
        if n == 0:
            return px + (y - (13.0+dy))*math.tan(a)
        return HOME[n]
    out = []
    for r in (0, 2):
        L = ['-']
        for c in range(1, 5):
            x, y = rows[r][c]
            best = None
            for n in (c-1, c+1):
                if 0 <= n <= 4 and LF[n] != LF[c]:
                    dist = abs(x - colx(n, y))
                    if dist <= SHARE_MM and (best is None or dist < best[0]):
                        best = (dist, n)
            L.append(str(LF[best[1]]) if best else '-')
        R = [('-' if v == '-' else str(9-int(v))) for v in reversed(L)]
        out.append(' '.join(L+R))
    return [out[0], "- - - - - - - - - -", out[1]]
def set_pinky_board(dy, splay, top, bot):
    rows, px = pinky_rows(dy, splay, top, bot)
    if rows is None:
        return None
    phys = [[u(p) for p in r+mirror(r)] for r in rows]
    tp = [[u(p) for p in ROW_T], [u(p) for p in mirror(ROW_T)]]
    F = ["0 1 2 3 3 6 6 7 8 9"]*3
    A = pinky_alt(rows, px, dy, splay)
    d.FING = [l.split() for l in F]; d.ALT = [l.split() for l in A]
    global DEAD_SLOTS
    DEAD_SLOTS = []; d.DEAD = ''
    def layout(rws, thumbs3):
        return {"layout": {"fingers": rws, "thumbs": [" ".join(t) for t in thumbs3]},
                "fingermap": F, "altFingermap": A,
                "board": {"isRowStaggered": True, "rowOrColumnStagger": [0, 0, 0]},
                "physical": phys, "thumbPhysical": tp, "scissorRowPitch": round(15/U, 4)}
    mk.layout = layout
    return dict(px=px, alt=A, rows=rows)

# ---------------------------------------------------------------------------
# 18-key board (per hand): top/bottom rows P R M I A X (X = extra key beyond the
# alt column), home row Ph P R M I A (Ph = extra outer pinky key).
KEYS18 = True
X6 = [6.52, 21.52, 37.52, 54.52, 71.52, 88.52]        # top/bottom columns: Ph P R M I A (extra keys on the outer pinky column)
H6 = [6.52, 21.52, 37.52, 54.52, 71.52, 88.52]        # home row: Ph P R M I A
F_TB = [0, 0, 1, 2, 3, 3]
F_H = [0, 0, 1, 2, 3, 3]
REACH_MM = 17.5   # reach-over limit: one key width (17 mm) plus a little
# Splay: fingertips converge as the fingers curl and fan out as they extend (Tan et al. 2008,
# J Hand Surg 33:832, not read in full; fingers flexed together: little 19 deg, ring 9 deg, index 11 deg off the
# middle finger), so a finger reaching one 15 mm row up drifts sideways by 15 x tan(angle):
# mm toward the pinky side per row up (negative = toward the thumb), and back the other way per
# row down. None = no splay (the old model). The analyser gets it as fingerDriftMM and measures
# reach and stretches from where each fingertip naturally lands; alt distances below use it too.
SPLAY_TAN = {0: 5.165, 1: 2.376, 2: 0.0, 3: -2.916}   # 15 mm x tan(19, 9, 0, -11 deg)
SPLAY = SPLAY_TAN if _os.environ.get('TETRA_SPLAY') == '1' else None   # a run turns it on with TETRA_SPLAY=1
def splay_drift(f, r):
    return (SPLAY or {}).get(f, 0.0) * (1 - r)
def _splay_json(out):
    if SPLAY:
        out["fingerDriftMM"] = [round(SPLAY.get(f, 0.0), 3) for f in range(4)]
    return out
FINGER_COLS = {0: [6.52, 21.52], 1: [37.52], 2: [54.52], 3: [71.52, 88.52]}
WRAP_LIMIT = 0.5   # a top/bottom key more than this many keys past the outermost home key moves to the other end
def row_columns(o):
    """Columns of one top/bottom row as (home x, finger, key width, dy column), left to
    right. A key pushed more than half a key past the outer pinky or index-alt home key
    is removed and added back at the other end of the same row."""
    cols = [(X6[c], F_TB[c], 14.75 if c <= 1 else 16.75, max(c-1, 0)) for c in range(6)]
    if o[0] * STEP < -WRAP_LIMIT:                      # outer pinky key pushed out -> past the index alt
        cols = cols[1:] + [(X6[5] + 17, 3, 16.75, 4)]
    elif o[5] * STEP > WRAP_LIMIT:                     # index-alt key pushed out -> past the outer pinky
        cols = [(X6[0] - 15, 0, 14.75, 0)] + cols[:5]
    return cols
def board18(cs, top, bot):
    C = COLSTAG[cs]
    dy = list(C['dy'])
    a = math.radians(C.get('splay', 0)); px = C.get('px', 0)
    rows = []; angs = []; widths = []
    _p1 = (H6[1] + px, 13.0 + dy[0])
    row_home = [(_p1[0] - 15*math.cos(a), _p1[1] + 15*math.sin(a)), _p1]
    for r, (base, o) in enumerate(((-2.0, top), (13.0, None), (28.0, bot))):
        row = []; ar = []
        if r == 1:
            p1 = (H6[1] + px, 13.0 + dy[0])
            ph = (p1[0] - 15*math.cos(a), p1[1] + 15*math.sin(a))
            row = [ph, p1] + [(H6[c], 13.0 + dy[c-1]) for c in range(2, 6)]
            ar = [C.get('splay', 0), C.get('splay', 0), 0, 0, 0, 0]
            widths.append([14.75, 14.75] + [16.75]*4)
        else:
            cols = row_columns(o)
            for c, (hx0, f, w, dc) in enumerate(cols):
                x = hx0 + 17*STEP*o[c]; y = base + dy[dc]; an = 0
                if C.get('splay') and f == 0 and hx0 in (X6[0], X6[1]):
                    k = r - 1; an = C['splay']; hx, hy = row_home[X6.index(hx0)]
                    x = hx + 17*STEP*o[c] + 15*math.sin(a)*k
                    y = hy + 15*math.cos(a)*k
                row.append((x, y)); ar.append(an)
            widths.append([w for _, _, w, _ in cols])
        rows.append(row); angs.append(ar)
    R = [_rect(x, y, widths[r][c], 14.75, -angs[r][c])
         for r in range(3) for c, (x, y) in enumerate(rows[r])]
    for i in range(len(R)):
        for j in range(i+1, len(R)):
            if _overlap(_rect_pad(R[i]), R[j]):
                return None
    return rows
def set_board18(cs, top, bot):
    if len(top) == 12:
        # per-hand stagger: 6 offsets for the left hand, then 6 for the right hand
        return set_board18_lr(cs, (tuple(top[:6]), tuple(bot[:6])), (tuple(top[6:]), tuple(bot[6:])))
    rows = board18(cs, top, bot)
    if rows is None:
        return None
    phys = [[u(p) for p in r + mirror(r)] for r in rows]
    T = thumb_keys(cs)
    tp = [[u(p) for p in T], [u(p) for p in mirror(T)]]
    def fl(L): return ' '.join(str(f) for f in L) + ' ' + ' '.join(str(9-f) for f in reversed(L))
    FT = [[f for _, f, _, _ in row_columns(top)], F_H, [f for _, f, _, _ in row_columns(bot)]]
    F = [fl(FT[0]), fl(F_H), fl(FT[2])]
    def altrow(r):
        # Every top/bottom key may also be pressed by another finger whose home column is
        # within REACH_MM; the token "f@d" gives that finger and its distance in mm, and the
        # scorer makes the cost of using it grow with the distance (stagger shortens d).
        L = []
        for c in range(6):
            x = rows[r][c][0]; own = FT[r][c]
            # the key belongs to the finger it sits over: keep the column's finger while the
            # key is within SHARE_MM of its home, otherwise the nearest finger
            if min(abs(x - cx) for cx in FINGER_COLS[own]) > SHARE_MM:
                own = min(FINGER_COLS, key=lambda f: min(abs(x - cx) for cx in FINGER_COLS[f]))
                FT[r][c] = own
            alts = []
            for f, cols in FINGER_COLS.items():
                if f == own: continue
                # from where finger f's tip naturally lands at this row (splay; left hand: pinky side = -x)
                dr = splay_drift(f, r)
                dist = min(abs(x - (cx - dr)) for cx in cols)
                if dist <= REACH_MM: alts.append((dist, f))
            # straight thumb row: the thumb (finger 4) can also reach up to a bottom-row key whose
            # centre sits over one of its keys (within half a thumb key sideways); the distance is
            # the whole reach from that thumb key, so it is charged like a full reach-over
            if r == 2 and THUMB_STYLE == 'row' and THUMB_ALT:
                y = rows[r][c][1]
                td = [math.hypot(x - tx, ty - y) for tx, ty in T if abs(x - tx) <= THUMB_PITCH / 2]
                if td: alts.append((min(td), 4))
            alts.sort()
            L.append('+'.join(f'{f}@{dist:.1f}' for dist, f in alts) if alts else '-')
        def mir(v):
            if v == '-': return v
            return '+'.join(f"{9 - int(t.split('@')[0])}@{t.split('@')[1]}" for t in v.split('+'))
        R = [mir(v) for v in reversed(L)]
        return ' '.join(L + R)
    # home-row keys too: the finger next door may slide over to press one (situational, a full
    # key-width reach, only used to avoid using the same finger twice)
    A = [altrow(0), altrow(1), altrow(2)]
    F = [fl(FT[0]), fl(F_H), fl(FT[2])]
    d.FING = [l.split() for l in F]; d.ALT = [l.split() for l in A]
    global DEAD_SLOTS
    DEAD_SLOTS = dead_slots(top, bot)
    d.DEAD = ''.join(DEAD_CH[:len(DEAD_SLOTS)])
    d.THUMB_SYMBOLS = not KEYS16
    _x, _dup = t3_letters()
    d.REQUIRED = ((set('abcdefghijklmnopqrstuvwxyz') - {_x}) | set(".,'") | set(active_syms()) | ({d.DUPK} if _dup else set())) if KEYS16 \
        else (set('abcdefghijklmnopqrstuvwxyz') | set(".,';"))
    def layout(rws, thumbs3):
        return _splay_json({"layout": {"fingers": rws, "thumbs": [" ".join(t) for t in thumbs3]},
                "fingermap": F, "altFingermap": A,
                "board": {"isRowStaggered": True, "rowOrColumnStagger": [0, 0, 0]},
                "physical": phys, "thumbPhysical": tp, "scissorRowPitch": round(15/U, 4)})
    mk.layout = layout
    return A
def set_board18_lr(cs, left, right):
    """Board whose two halves have their own row stagger: build each half's stagger as a
    mirrored board and take the left half of one and the right half of the other."""
    global DEAD_SLOTS
    def snap():
        lay = mk.layout([' '.join(['x'] * 12)] * 3, [['skip'] * 3, ['skip'] * 3])
        return lay, [list(r) for r in d.FING], [list(r) for r in d.ALT], list(DEAD_SLOTS)
    if set_board18(cs, tuple(right[0]), tuple(right[1])) is None:
        return None
    layR, FR, AR, deadR = snap()
    if set_board18(cs, tuple(left[0]), tuple(left[1])) is None:
        return None
    layL, FL, AL, deadL = snap()
    F = [' '.join(layL['fingermap'][r].split()[:6] + layR['fingermap'][r].split()[6:]) for r in range(3)]
    A = [' '.join(layL['altFingermap'][r].split()[:6] + layR['altFingermap'][r].split()[6:]) for r in range(3)]
    phys = [layL['physical'][r][:6] + layR['physical'][r][6:] for r in range(3)]
    tp = layL['thumbPhysical']; pitch = layL.get('scissorRowPitch')
    d.FING = [l.split() for l in F]; d.ALT = [l.split() for l in A]
    dead = [x for x in deadL if x[1] <= 5] + [x for x in deadR if x[1] >= 6]
    DEAD_SLOTS = deadL if set(dead) == set(deadL) else dead
    d.DEAD = ''.join(DEAD_CH[:len(DEAD_SLOTS)])
    def layout(rws, thumbs3):
        out = {"layout": {"fingers": rws, "thumbs": [" ".join(t) for t in thumbs3]},
               "fingermap": F, "altFingermap": A,
               "board": {"isRowStaggered": True, "rowOrColumnStagger": [0, 0, 0]},
               "physical": phys, "thumbPhysical": tp}
        if pitch is not None:
            out["scissorRowPitch"] = pitch
        return _splay_json(out)
    mk.layout = layout
    return A
def monotone6(levels=(-1, 0, 1)):
    return [o for o in itertools.product(levels, repeat=6) if all(o[i] <= o[i+1] for i in range(5))]
def all_boards18():
    out = []
    for cs in COLSTAG:
        for t in monotone6():
            for b in monotone6():
                if board18(cs, t, b) is not None: out.append((cs, t, b))
    return out
EXTRA_CHARS = ['-', '?', '"', '!', ':', '/']
# Keys removed because they sit more than half a key beyond the outermost home key
# (outer pinky on one side, index alt on the other). With whole-row shifts that is a
# 3/4-key shift: toward the pinky drops that row's outer-pinky key, toward the index
# drops that row's index-alt key. A removed key holds a dead character that never
# occurs in the text and is pinned, so nothing can be placed there.
DEAD_CH = ['<', '>', '|', '&', '{', '}', '[', ']']
DEAD_SLOTS = []
# Tetra 15-key board (per hand, flag KEYS16 for historical reasons): 5 keys per row, the
# outer pinky column removed (see dead_slots). One thumb key per hand (Space,
# Magic). Base layer = 26 letters + . , ' + as many of the most common other symbols below as
# there are keys left; the rest live on Shift of the punctuation keys (T5).
KEYS16 = False
# T5 (20 Dec, late): the pinky alt key is back on both halves: the home-row key just outside the
# pinky, pressed by the pinky only (its top and bottom neighbours stay off). Two more keys, so two
# more symbols get keys of their own. TETRA_PINKY_ALT=0 takes it off again (the board before).
PINKY_ALT = _os.environ.get('TETRA_PINKY_ALT', '1') != '0'
# most common first, counted in the cleaned iweb10m text (per 10,000 characters): - 17.8, " 14.3,
# ? 7.1, : 6.1, ! 5.3 (was - " : before T5's cleaning took the smileys and chat codes out)
KEEP_SYMS = ['-', '"', '?', ':', '!']
def t3_letters():
    """(thumb letter that is OFF the finger keys, duplicated finger letter) of the current Tetra thumb
    setup, or None. A thumb letter that also keeps its finger key counts as no thumb letter here
    (these are the finger keys' rules: it frees no key)."""
    T = getattr(d, 'T3', None) or {}
    x = T.get('x') if not T.get('xf') else None
    return x, T.get('dup')
def active_syms():
    """Base-layer symbols that fit the keys left on the current 16-key board (rarest dropped first).
    A letter on the thumbs frees a finger key; a duplicated finger letter takes one."""
    x, dup = t3_letters()
    # (T24: a symbol may be on the thumb too; then it needs no finger key)
    free = 36 - len(DEAD_SLOTS) - (26 - (1 if x and x.isalpha() else 0) + 3 - (1 if x and x in ".,'" else 0) + (1 if dup else 0))
    return [s for s in KEEP_SYMS if s != x][:max(0, free)]
def dead_slots(top, bot, limit=0.5):
    if KEYS16:
        # 5 keys in every row (pinky, ring, middle, index, index-extra): the outer pinky
        # column is gone, home row included unless the pinky alt key is on (PINKY_ALT: its home
        # key stays). Rows only shift toward the pinky (0, 1/4, 1/2);
        # if a row were shifted toward the index, its index-extra key would go instead.
        out = [] if PINKY_ALT else [(1, 0), (1, 11)]
        for r, o in ((0, top), (2, bot)):
            out += [(r, 5), (r, 6)] if o[5] > 0 else [(r, 0), (r, 11)]
        return out
    return []   # removed keys are now added back at the other end of the row (row_columns)
    out = []
    for r, o in ((0, top), (2, bot)):
        if o[0] * STEP < -limit:       # left hand outer pinky column (and its mirror)
            out += [(r, 0), (r, 11)]
        if o[5] * STEP > limit:        # index alt column
            out += [(r, 5), (r, 6)]
    return out
def apply_dead(rows):
    """Put the dead characters on the removed keys of the current board, moving any
    letter or needed symbol that was there onto a spare (symbol) key."""
    g = [r.split() for r in rows]
    for ch in DEAD_CH:
        for r in g:
            if ch in r: r[r.index(ch)] = '~'
    if KEYS16:
        # base-layer symbol set: replace symbols that moved to the layer with missing kept ones;
        # a thumb letter leaves the finger keys, a duplicated letter's second copy gets one
        x, dup = t3_letters()
        syms = active_syms()
        keep = (set(".,'") | set(syms) | {'@', '#'} | ({d.DUPK} if dup else set())) - {x}
        # a symbol on two keys (a 10-key-row layout widened with extra symbols on the outer pinky
        # column, which already had one of them): keep the copy on a key that stays, free the other
        gone = set(DEAD_SLOTS)
        for s in keep - {'@', '#'}:
            at = sorted(((rr, cc) for rr in range(len(g)) for cc in range(len(g[rr])) if g[rr][cc] == s),
                        key=lambda p: p in gone)
            for rr, cc in at[1:]:
                g[rr][cc] = '~'
        have = {t for r in g for t in r}
        # a layout made for another thumb setup may lack a letter (it was the thumb letter there):
        # it takes the place of a key this setup doesn't need
        lost = [c for c in 'etaoinsrhldcumwfgypbvkjxqz' if c != x and c not in have]
        missing = lost + ([d.DUPK] if dup and d.DUPK not in have else []) + [c for c in list(".,'") + [q for q in syms if q not in ".,'"] if c not in have and c != x]   # T7: . , ' are restored too
        isletter = lambda t: t.isalpha() and t != x
        for r in g:
            for i, t in enumerate(r):
                if not isletter(t) and t not in keep:
                    r[i] = missing.pop(0) if missing else '~'
        need = lambda t: isletter(t) or t in keep
    else:
        need = lambda t: t.isalpha() or t in ".,';"
    slots = set(DEAD_SLOTS)
    for i, (r, c) in enumerate(DEAD_SLOTS):
        t = g[r][c]
        if need(t):
            spare = [(rr, cc) for rr in range(3) for cc in range(12)
                     if (rr, cc) not in slots and not need(g[rr][cc])]
            if not spare and KEYS16 and t not in active_syms():
                # a layout with one character too many (e.g. Magic on a finger key):
                # the rarest kept symbol goes to the symbol layer instead
                for sym in reversed(active_syms()):
                    spare = [(rr, cc) for rr in range(3) for cc in range(12)
                             if (rr, cc) not in slots and g[rr][cc] == sym]
                    if spare: break
            if spare:
                rr, cc = spare[0]; g[rr][cc] = t
        g[r][c] = DEAD_CH[i]
    if KEYS16:
        # chiral second key: it must sit on the other hand from its letter. A layout made for another
        # setup puts it wherever a key was free, so if it landed on the letter's hand, it trades
        # places with the least used key on the other hand.
        x, dup = t3_letters()
        if dup:
            pos = {t: (rr, cc) for rr in range(3) for cc in range(12) for t in [g[rr][cc]]}
            if dup in pos and d.DUPK in pos and (pos[dup][1] >= 6) == (pos[d.DUPK][1] >= 6):
                other = pos[d.DUPK][1] < 6
                slots = set(DEAD_SLOTS)
                cand = [(d.MONO.get(g[rr][cc], 0), rr, cc) for rr in range(3) for cc in range(12)
                        if (cc >= 6) == other and (rr, cc) not in slots and g[rr][cc] not in DEAD_CH
                        and g[rr][cc] != dup]
                if cand:
                    _, rr, cc = min(cand)
                    (ar, ac) = pos[d.DUPK]
                    g[ar][ac], g[rr][cc] = g[rr][cc], g[ar][ac]
        # a thumb letter that keeps its finger key is chiral too: the finger key sits on the other hand
        # from its thumb copy. If it landed on the copy's hand, it trades places with the key at the
        # mirror spot on the other hand (or, if that key can't move, the least used key there).
        xa, xb, xf = d.t3_copies(d.T3)
        xt = (d.T3 or {}).get('x')          # (t3_letters() gives None for a letter that keeps its finger key)
        if xt and xf:
            a = d.T3.get('aside', 0)
            copy_right = bool((xa and a == 1) or (xb and a == 0))
            pos = {t: (rr, cc) for rr in range(3) for cc in range(12) for t in [g[rr][cc]]}
            if xt in pos and (pos[xt][1] >= 6) == copy_right:
                slots = set(DEAD_SLOTS)
                fixed = {xt, dup, d.DUPK} | set(DEAD_CH)
                ar, ac = pos[xt]
                mr, mc = ar, 11 - ac
                if (mr, mc) in slots or g[mr][mc] in fixed:
                    cand = [(d.MONO.get(g[rr][cc], 0), rr, cc) for rr in range(3) for cc in range(12)
                            if (cc >= 6) != copy_right and (rr, cc) not in slots and g[rr][cc] not in fixed]
                    mr, mc = (min(cand)[1:] if cand else (None, None))
                if mr is not None:
                    g[ar][ac], g[mr][mc] = g[mr][mc], g[ar][ac]
    return [' '.join(r) for r in g]
def widen(rows10):
    """10-token rows (5+5) -> 12-token rows for the 18-key board, extra slots get the
    next most common symbols."""
    ex = iter(EXTRA_CHARS); out = []
    for r, row in enumerate(rows10):
        t = row.split()
        out.append(' '.join([next(ex)] + t[:5] + t[5:] + [next(ex)]))   # extra slots on the outer pinky column
    return out
