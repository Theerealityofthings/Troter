/* Troter's scorer: a keyboard layout with typing rules + a text -> what is typed -> what it costs.
   troter.py loads it and prices.toml holds every price. Written from scratch; it gives the scores of the patched
   mana2 (codeberg.org/Zakkkk/mana2, MIT) that Troter used until T19, whose measures it follows (see README.md).
   Build: gcc -O3 -march=native -shared -fPIC -o libtroter.so troter.c -lm */
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
typedef uint8_t B; typedef uint32_t U;
#define NC 64                 /* characters (codes, see troter.py CH) */
#define MK 48                 /* keys on a board */
#define ML 64                 /* price lines */
enum { NL = 36, SHIFT = 37, ENTER = 38, MAGIC = 39, XA = 40, XB = 41, SPACE = 35, WPAIR = 0x40, CAP = 0x80 };

/* ---------------------------------------------------------------- the board */
typedef struct {
    float x, y;                /* centre, in key units of 19.05 mm */
    int row, col, f;           /* row 0-2 (3 = thumbs), column 0-11, finger 0-9 (0 left pinky ... 4 5 thumbs ... 9 right pinky) */
    int na, af[4]; float ad[4];/* the other fingers that can press it, nearest first, and how far they reach (mm) */
    float hx, hy; int home;    /* a thumb key: its thumb's resting key */
    /* filled in by board_init */
    int thumb, left, owncol; float sy, drift[10]; double stack[4];
} Key;
typedef struct { int n; float rowpitch, splay[4]; int hassplay; double share[2]; Key k[MK]; } Board;

/* ---------------------------------------------------------------- the prices */
typedef struct { int kind, what, nb; double m[4], b[4]; } Line;  /* m[0] up to b[0], m[1] up to b[1], ... per 1 of the measure */
typedef struct {
    int nl; Line l[ML];
    /* the same prices as the finger choice uses them (first step of each), points per 1% */
    double base, pair, cover, stacked, skip, skipcover, skipstacked, scissor, skipscissor, stretch, skipstretch, full, skipfull, thumbpair, redirect, weak, third, skipnear;
    double roll[6][3];         /* what a roll earns: pinky+ring, pinky+middle, pinky+index, ring+middle, ring+index, middle+index; 0-2 rows apart */
    double tothumb[4], fromthumb[2]; /* a finger (pinky to index) then its thumb; the thumb then a finger on the home or top row, on the bottom row */
    double scissorw[4][4][2];  /* how hard each finger pair is to pull apart: [outer][inner][outer finger higher] */
} Prices;
enum { KEY, PAIR, SKIP, TRIPLE };
enum { M_RINGDOWN, M_PINKYDOWN, M_PINKYUP, M_PINKYSIDE, M_BOTTOM, M_OFFPINKY, M_LEFT, M_RIGHT, M_REACH, M_THUMBREACH,          /* one key */
       M_SAMEKEY, M_SF, M_SFUN, M_SFUNW, M_SFCOV, M_SFCOVW, M_SFSTACK, M_SFSTACKW, M_SCISSOR, M_FULL, M_STRETCH, M_THUMBSF, M_THUMBSFW, M_COVER, M_ROLL, M_HANDPAIR, /* two keys */
       M_FINGER0, M_FINGER1, M_FINGER2, M_FINGER3, M_FINGER4, M_FINGER5, M_FINGER6, M_FINGER7, M_FINGER8, M_FINGER9,
       M_ALT, M_REDIRECT, M_REDWEAK, M_REDSKIPWEAK, M_THIRD, M_ROLLS,
       M_TOTHUMB, M_FROMTHUMB,                    /* two keys: a finger and the thumb of the same hand */
       M_THUMBTURN, M_THUMBROLL, M_THUMBSKIP, M_THUMBSTAY,
       M_WIDE, M_SFANY };                         /* two keys: the hand opened wide; two keys of one finger, saved or not */   /* three keys with the thumb of the same hand */                                                          /* three keys */

static int mir(int f) { return f >= 5 ? 9 - f : f; }
static double fw(int f) { int m = mir(f); return m == 0 || m == 4 ? 2.5 : m == 1 ? 1.3 : 1.0; }       /* pinky and thumb 2.5, ring 1.3 */
static int isthumb(int f) { return f == 4 || f == 5; }
static int same(const Key *a, const Key *b) { return a->x == b->x && a->y == b->y; }

void board_init(Board *bd) {
    float midx[2] = {0, 0}; int hasmid[2] = {0, 0}, homecol[10], hashome[10] = {0}; float bestd[10];
    for (int i = 0; i < bd->n; i++) { Key *k = &bd->k[i]; k->thumb = isthumb(k->f); k->left = k->f <= 4; k->sy = bd->rowpitch > 0 ? (float)k->row * bd->rowpitch : k->y;
        if (k->row == 1 && (k->f == 2 || k->f == 7)) { midx[k->f == 7] = k->x; hasmid[k->f == 7] = 1; } }
    /* a finger's home column: its home-row key nearest the middle finger */
    for (int i = 0; i < bd->n; i++) { Key *k = &bd->k[i]; int h = k->f >= 5; if (k->row != 1 || k->thumb || !hasmid[h]) continue;
        float dx = k->x - midx[h]; if (dx < 0) dx = -dx; if (!hashome[k->f] || dx < bestd[k->f]) { bestd[k->f] = dx; homecol[k->f] = k->col; hashome[k->f] = 1; } }
    for (int i = 0; i < bd->n; i++) { Key *k = &bd->k[i]; k->owncol = !k->thumb && hashome[k->f] && k->col == homecol[k->f];
        /* how much another finger's press crowds the key's own finger: 0 when the key sits half a key (8.5 mm) toward the helper, 1 in its own column */
        float own = 0; int okown = 0; for (int j = 0; j < bd->n; j++) if (bd->k[j].row == 1 && !bd->k[j].thumb && bd->k[j].col == k->col) { own = bd->k[j].x; okown = 1; }
        for (int a = 0; a < k->na; a++) { int f = k->af[a]; float h = 0; int any = 0;
            for (int j = 0; j < bd->n; j++) if (bd->k[j].row == 1 && !bd->k[j].thumb && bd->k[j].f == f && (!any || fabsf(bd->k[j].x - k->x) < fabsf(h - k->x))) { h = bd->k[j].x; any = 1; }
            if (isthumb(f) || !okown || !any) { k->stack[a] = 1; continue; }
            float dir = h < own ? -1 : 1; double t = 1 - (double)((k->x - own) * dir) * 19.05 / 8.5; k->stack[a] = t < 0 ? 0 : t > 1 ? 1 : t; }
        /* splay: fingertips drift sideways as they reach up or curl down */
        for (int f = 0; f < 10; f++) k->drift[f] = 0;
        if (bd->hassplay && k->row >= 0 && k->row <= 2) for (int f = 0; f < 10; f++) if (!isthumb(f)) k->drift[f] = (f >= 5 ? 1.f : -1.f) * bd->splay[mir(f)] / 19.05f * (float)(1 - k->row);
    }
}

/* ---------------------------------------------------------------- what two or three presses are (fa, fb: the fingers used) */
/* T33: near = what a step of one key or less counts (1 for two presses in a row; with a key between, prices.toml's
   same_finger_one_between_near). From two keys on the distance counts in full, as before; between one and two it rises evenly. */
static double wsfn(const Key *a, int fa, const Key *b, int fb, double near) {        /* same finger, by distance and finger; x100 */
    if (fa != fb || same(a, b)) return 0;
    double dx = (double)(b->x - a->x), dy = (double)(b->y - a->y), d = sqrt(dx * dx + dy * dy) - 0.15;
    return 100 * (d <= 1 ? near : d >= 2 ? d : near + (2 - near) * (d - 1)) * fw(fa);
}
static double wsf(const Key *a, int fa, const Key *b, int fb) { return wsfn(a, fa, b, fb, 1); }
static int flen(int f) { static const int L[5] = {1, 2, 3, 2, 0}; return L[mir(f)]; }
static int fullsc(const Key *a, int fa, const Key *b, int fb) {        /* the shorter finger up, its longer neighbour curled down */
    if (isthumb(fa) || isthumb(fb) || (fa <= 4) != (fb <= 4) || abs(fa - fb) != 1) return 0;
    if (a->row == 0 && b->row == 2) return flen(fa) < flen(fb); if (a->row == 2 && b->row == 0) return flen(fb) < flen(fa); return 0;
}
static double stretch(const Key *a, int fa, const Key *b, int fb) {
    if (a->owncol && b->owncol && fa == a->f && fb == b->f) return 0;
    if ((fa <= 4) != (fb <= 4) || isthumb(fa) || isthumb(fb) || fa == fb) return 0;
    double dx = fabs((double)(a->x - a->drift[fa]) - (double)(b->x - b->drift[fb])) - 0.25, r = (dx > 0 ? dx : 0) / abs(fa - fb); r = r * r - 1; return 80 * (r > 0 ? r : 0);
}
/* the hand opened wide: pinky and index of one hand both reaching outward, together a key or more further apart than at rest (0 up to one
   17 mm key further, 100 from two keys on: M and C of T26's first layouts) */
static double wide(const Board *bd, const Key *a, int fa, const Key *b, int fb) {
    if ((fa <= 4) != (fb <= 4) || isthumb(fa) || isthumb(fb) || abs(fa - fb) != 3) return 0;
    double ha = 0, hb = 0; int n = 0; for (int i = 0; i < bd->n; i++) { const Key *k = &bd->k[i]; if (k->row != 1 || !k->owncol) continue; if (k->f == fa) ha = k->x, n |= 1; if (k->f == fb) hb = k->x, n |= 2; }
    if (n != 3) return 0;
    double e = (fabs((double)a->x - b->x) - fabs(ha - hb)) * 19.05 / 17 - 1; return 100 * (e < 0 ? 0 : e > 1 ? 1 : e);
}
static double scissor(const Prices *p, const Key *a, int fa, const Key *b, int fb) {
    if (isthumb(fa) || isthumb(fb) || (fa <= 4) != (fb <= 4) || fa == fb || a->sy == b->sy) return 0;
    int m1 = mir(fa), m2 = mir(fb), out, in; float yo, yi; if (m1 > m2) out = m1, in = m2, yo = a->sy, yi = b->sy; else out = m2, in = m1, yo = b->sy, yi = a->sy;
    int up = !(yo > yi); double v = fabs((double)(yo - yi)) - 0.25; v = v > 0 ? pow(v, 2.5) : 0;
    return p->scissorw[out][in][up] * v * ((!up && m1 < m2) || (up && m1 > m2) ? 2 : 1) * 84.2;
}
static int handpair(const Key *a, int fa, const Key *b, int fb) { return !isthumb(fa) && !isthumb(fb) && (fa <= 4) == (fb <= 4) && fa != fb && a->f != b->f; }
static double rollpay(const Prices *p, const Key *a, int fa, const Key *b, int fb) {
    if (!handpair(a, fa, b, fb)) return 0;
    int x = mir(fa), y = mir(fb), d = abs(a->row - b->row); if (x > y) { int t = x; x = y; y = t; } if (d > 2) return 0; return p->roll[x * (7 - x) / 2 + y - x - 1][d];
}
static int redirect(int a, int b, int c) { return (a <= 4) == (b <= 4) && (b <= 4) == (c <= 4) && a != b && b != c && (a < b) != (b < c); }
static int third(int a, int b, int c) { if ((a <= 4) != (b <= 4) || (b <= 4) != (c <= 4)) return 0; int x = mir(a), y = mir(b), z = mir(c); return (x < y && y < z) || (x > y && y > z); }
static int roll3(int a, int b, int c) { return third(a, b, c) || ((a <= 4) != (c <= 4) && a != b && b != c); }

/* ---------------------------------------------------------------- another finger takes a key */
static double reach01(double mm) { double r = (mm - 4) / 13; return r < 0 ? 0 : r > 1 ? 1 : r; }
static double gap(const Key *a, const Key *b) { return !a->thumb && !b->thumb && ((a->row == 0 && b->row == 2) || (a->row == 2 && b->row == 0)) ? 0.75 : 1; }  /* top + bottom: room to pass over */
static int slides(const Key *k, const Key *o) { return fabsf(o->x - k->x) >= (float)(14.5 / 19.05); }   /* the own finger is a whole key away (T28: 15 mm counts, the outer pinky key) */
static double helperw(int h, int own) { return fw(isthumb(h) ? own : h) / fw(own); }
/* a finger rests on its home key until it presses another one, so nobody else can take that key before (T28) */
static int resting(const Key *k) { return k->row == 1 && k->owncol; }
/* the fingers a typist would use for these keys: the cheapest by the same prices as the score */
static double paircost(const Prices *p, const Key *a, int fa, const Key *b, int fb) {
    return (p->pair * wsf(a, fa, b, fb) + p->scissor * scissor(p, a, fa, b, fb) + p->stretch * stretch(a, fa, b, fb) + 100 * p->full * fullsc(a, fa, b, fb) - 100 * rollpay(p, a, fa, b, fb)) / 12; }
static double skipcost(const Prices *p, const Key *a, int fa, const Key *b, int fb) {
    return (p->skip * wsfn(a, fa, b, fb, p->skipnear) + p->skipscissor * scissor(p, a, fa, b, fb) + p->skipstretch * stretch(a, fa, b, fb) + 100 * p->skipfull * fullsc(a, fa, b, fb)) / 12; }
static void choose(const Board *bd, const Prices *p, const int *ks, int nk, int kind, int *fing) {
    const Key *K[3]; for (int i = 0; i < nk; i++) K[i] = &bd->k[ks[i]], fing[i] = K[i]->f;
    int u[3], nu = 0; for (int i = 0; i < nk; i++) { int d = 0; for (int j = 0; j < nu; j++) d |= u[j] == ks[i]; if (!d && K[i]->na) u[nu++] = ks[i]; }
    if (!nu) return;
    #define SM(i, j) (ks[i] != ks[j] && K[i]->f == K[j]->f)
    if (kind != PAIR && !(SM(0, 1) || (nk == 3 && (SM(1, 2) || SM(0, 2))))) return;      /* skips and triples only switch to save a same finger press */
    int direct = kind != SKIP; double alt = 100 * 0.5 * (direct ? p->cover : p->skipcover) / 12, share = 100 * (direct ? p->stacked : p->skipstacked) / 12;
    double best = 1e300; int pick[3] = {0, 0, 0};
    for (;;) {
        int f[3]; double cost = 0;
        for (int i = 0; i < nk; i++) { f[i] = K[i]->f; for (int j = 0; j < nu; j++) if (u[j] == ks[i] && pick[j]) f[i] = K[i]->af[pick[j] - 1]; }
        for (int j = 0; j < nu; j++) if (pick[j] && resting(&bd->k[u[j]])) { int gone = 0; for (int o = 0; o < nk && ks[o] != u[j]; o++) gone |= f[o] == bd->k[u[j]].f; if (!gone) cost += 1e9; }
        for (int j = 0; j < nu; j++) if (pick[j]) { const Key *k = &bd->k[u[j]]; int i = pick[j] - 1; double own = fw(k->f), base = alt * own * p->base, c = base + alt * own * reach01(k->ad[i]) * helperw(k->af[i], k->f) + (isthumb(k->af[i]) ? bd->share[k->af[i] - 4] * 100 * 2.5 * p->thumbpair / 12 : 0);
            for (int o = 0; o < nk; o++) if (ks[o] != u[j] && f[o] == k->f && K[o]->f == k->f) { if (!isthumb(k->af[i])) c = base + (c - base) * gap(k, K[o]); break; }
            cost += c;
            if (k->stack[i] != 0) { if (!direct) cost += k->stack[i] * share * own; else for (int o = 0; o < nk; o++) if (ks[o] != u[j] && f[o] == k->f && !slides(k, K[o])) { cost += k->stack[i] * share * own; break; } } }
        if (kind == TRIPLE) { cost += paircost(p, K[0], f[0], K[1], f[1]) + paircost(p, K[1], f[1], K[2], f[2]) + skipcost(p, K[0], f[0], K[2], f[2]);
            if (redirect(f[0], f[1], f[2])) { cost += 100 * p->redirect / 12; if (!isthumb(f[0]) && !isthumb(f[1]) && !isthumb(f[2]) && mir(f[0]) != 3 && mir(f[1]) != 3 && mir(f[2]) != 3) cost += 100 * p->weak / 12; }
            if (third(f[0], f[1], f[2]) && !isthumb(f[0]) && !isthumb(f[1]) && !isthumb(f[2])) cost += 100 * p->third / 12; }
        else cost += kind == PAIR ? paircost(p, K[0], f[0], K[1], f[1]) : skipcost(p, K[0], f[0], K[1], f[1]);
        if (cost < best - 1e-9) { best = cost; for (int i = 0; i < nk; i++) fing[i] = f[i]; }
        int j = nu - 1; while (j >= 0 && ++pick[j] > bd->k[u[j]].na) pick[j--] = 0; if (j < 0) break;
    }
}
void fingers(const Board *bd, const Prices *p, const int *ks, int nk, int kind, int *out) { choose(bd, p, ks, nk, kind, out); }

/* ---------------------------------------------------------------- the measures (100 = one of them, so a total is in % of presses) */
static double onekey(const Board *bd, int what, int i) {
    const Key *k = &bd->k[i]; int pk = k->f == 0 || k->f == 9, outer = k->row == 1 && (k->col == 0 || k->col == 11);
    switch (what) {
    case M_RINGDOWN: return 100 * (k->row == 2 && (k->f == 1 || k->f == 8));
    case M_PINKYDOWN: return 100 * (k->row == 2 && pk); case M_PINKYUP: return 100 * (k->row == 0 && pk); case M_PINKYSIDE: return 100 * (outer && pk);
    case M_BOTTOM: return 100 * (k->row == 2 && !k->thumb && !pk); case M_OFFPINKY: return 100 * ((k->row != 1 || outer) && pk);
    case M_LEFT: return 100 * (!k->thumb && k->f <= 4); case M_RIGHT: return 100 * (!k->thumb && k->f > 4);
    case M_THUMBREACH: { if (!k->thumb || !k->home) return 0; double dx = k->x - k->hx, dy = k->y - k->hy; return 100 * sqrt(dx * dx + dy * dy); }
    case M_REACH: { if (k->thumb) return 0; int mid = k->f >= 5 ? 7 : 2; const Key *M = 0, *H = 0; double bd2 = 0;
        for (int j = 0; j < bd->n && !M; j++) if (bd->k[j].row == 1 && bd->k[j].f == mid) M = &bd->k[j];
        for (int j = 0; j < bd->n; j++) { const Key *q = &bd->k[j]; if (q->row != 1 || q->f != k->f) continue; double dx = M ? (double)(q->x - M->x) : 0, dy = M ? (double)(q->y - M->y) : 0, d = dx * dx + dy * dy; if (!H || d < bd2) H = q, bd2 = d; }
        if (!H) return 0; double dx = (double)(k->x - k->drift[k->f] - H->x), dy = (double)(k->y - H->y); return 100 * sqrt(dx * dx + dy * dy); }
    } return 0;
}
static double twokeys(const Board *bd, const Prices *p, int what, int kind, int i, int j, int fa, int fb) {
    const Key *a = &bd->k[i], *b = &bd->k[j];
    if (what >= M_FINGER0 && what <= M_FINGER9) return 100 * (fb == what - M_FINGER0);
    switch (what) {
    case M_SAMEKEY: return 100 * (same(a, b) && fa == fb); case M_SF: return 100 * (fa == fb && !same(a, b));
    case M_SCISSOR: return scissor(p, a, fa, b, fb); case M_FULL: return 100 * fullsc(a, fa, b, fb); case M_STRETCH: return stretch(a, fa, b, fb);
    case M_ROLL: return 100 * rollpay(p, a, fa, b, fb); case M_HANDPAIR: return 100 * handpair(a, fa, b, fb);
    case M_TOTHUMB: return isthumb(fb) && !isthumb(fa) && (fa <= 4) == (fb <= 4) ? 100 * p->tothumb[mir(fa)] : 0;
    case M_FROMTHUMB: return isthumb(fa) && !isthumb(fb) && (fa <= 4) == (fb <= 4) ? 100 * p->fromthumb[b->row == 2] : 0;
    case M_WIDE: return wide(bd, a, fa, b, fb);
    case M_THUMBSF: return 100 * (a->thumb && a->f == b->f && !same(a, b)); case M_THUMBSFW: return a->thumb ? wsf(a, a->f, b, b->f) : 0;
    case M_COVER: { if (i != j && a->f == b->f && !same(a, b) && !a->thumb) return 0; double c = 0;    /* a neighbour takes a key though no same finger pair asks for it */
        for (int s = 0; s < (i == j ? 1 : 2); s++) { const Key *k = s ? b : a; int f = s ? fb : fa; if (f == k->f) continue;
            for (int q = 0; q < k->na; q++) if (k->af[q] == f) { c += 0.5 * (p->base + reach01(k->ad[q]) * helperw(f, k->f)) * fw(k->f) * 100 + (isthumb(f) ? bd->share[f - 4] * 250 * 2 : 0); break; } }
        return c; }
    }
    /* two keys of one finger. Saved only if the fingers chosen above really differ, and then at the price they were chosen by (T28) */
    if (a->f != b->f || same(a, b) || a->thumb) return 0;
    int ok = fa != fb, direct = kind == PAIR; double w = wsfn(a, a->f, b, b->f, direct ? 1 : p->skipnear), reach = 0, crowd = 0, r = direct ? 6 : 2.4, st = 0;
    if (ok) for (int s = 0; s < 2; s++) { const Key *k = s ? b : a, *o = s ? a : b; int f = s ? fb : fa; if (f == k->f) continue;
        for (int q = 0; q < k->na; q++) if (k->af[q] == f) { double own = fw(k->f), t = direct && slides(k, o) ? 0 : k->stack[q]; if (t > st) st = t;
            reach += 0.5 * own * (p->base + reach01(k->ad[q]) * (isthumb(f) ? 1 : gap(k, o)) * helperw(f, k->f)) + (isthumb(f) ? bd->share[f - 4] * 2.5 * 12 / r : 0); crowd += t * own; break; } }
    switch (what) {
    case M_SFANY: return 100; case M_SFUN: return 100 * !ok; case M_SFUNW: return ok ? 0 : w; case M_SFCOV: return ok ? (1 - st) * 100 : 0; case M_SFSTACK: return ok ? st * 100 : 0;
    case M_SFCOVW: return 100 * reach; case M_SFSTACKW: return 100 * crowd;
    } return 0;
}
static double threekeys(int what, int a, int b, int c) {
    if (what == M_THUMBSTAY) return 100 * (isthumb(b) && !isthumb(a) && !isthumb(c) && a != c && (a <= 4) == (c <= 4));   /* either thumb */
    if (what >= M_THUMBTURN) { if ((a <= 4) != (b <= 4) || (b <= 4) != (c <= 4)) return 0; int A = isthumb(a), Bt = isthumb(b), Ct = isthumb(c);
        if (what == M_THUMBTURN) return 100 * (Ct && !A && !Bt && mir(a) > mir(b));      /* a roll toward the pinky, then back to the thumb */
        if (what == M_THUMBROLL) return 100 * (A && !Bt && !Ct && b != c); return 100 * (Bt && !A && a == c); }
    if (isthumb(a) || isthumb(b) || isthumb(c)) return 0; int weak = mir(a) != 3 && mir(b) != 3 && mir(c) != 3;
    switch (what) {
    case M_ALT: return 100 * ((a <= 4) != (b <= 4) && (b <= 4) != (c <= 4)); case M_REDIRECT: return 100 * redirect(a, b, c); case M_REDWEAK: return 100 * (redirect(a, b, c) && weak);
    case M_REDSKIPWEAK: return 100 * (redirect(a, b, c) && weak && a == c); case M_THIRD: return 100 * third(a, b, c); case M_ROLLS: return 100 * roll3(a, b, c);
    } return 0;
}

/* every measure for every key, pair, skip and triple of a board, worked out once */
typedef struct { int n, c[4], id[4][ML]; double *t[4]; } Tables;
Tables *tables_new(const Board *bd, const Prices *p) {
    Tables *T = calloc(1, sizeof *T); int n = T->n = bd->n, sz[4] = {n, n * n, n * n, n * n * n};
    for (int l = 0; l < p->nl; l++) T->id[p->l[l].kind][T->c[p->l[l].kind]++] = l;
    for (int k = 0; k < 4; k++) T->t[k] = malloc(sizeof(double) * (sz[k] * T->c[k] + 1));
    for (int i = 0; i < n; i++) for (int q = 0; q < T->c[KEY]; q++) T->t[KEY][i * T->c[KEY] + q] = onekey(bd, p->l[T->id[KEY][q]].what, i);
    for (int k = PAIR; k <= SKIP; k++) for (int i = 0; i < n; i++) for (int j = 0; j < n; j++) { int ks[2] = {i, j}, f[2]; choose(bd, p, ks, 2, k, f);
        for (int q = 0; q < T->c[k]; q++) T->t[k][(i * n + j) * T->c[k] + q] = twokeys(bd, p, p->l[T->id[k][q]].what, k, i, j, f[0], f[1]); }
    for (int i = 0; i < n; i++) for (int j = 0; j < n; j++) for (int m = 0; m < n; m++) { int ks[3] = {i, j, m}, f[3]; choose(bd, p, ks, 3, TRIPLE, f);
        for (int q = 0; q < T->c[TRIPLE]; q++) T->t[TRIPLE][((i * n + j) * n + m) * T->c[TRIPLE] + q] = threekeys(p->l[T->id[TRIPLE][q]].what, f[0], f[1], f[2]); }
    return T;
}
void tables_free(Tables *T) { if (T) { for (int k = 0; k < 4; k++) free(T->t[k]); free(T); } }

/* ---------------------------------------------------------------- the text as it is typed */
typedef struct {
    B rule[NC], press[NC], sym[NC], ph[NC], ck[NC];   /* may trigger a rule; counts as a key press; symbol key; a Shift symbol's own key (0 = none); the key that types a letter's capital with Shift, if not its own */
    B m1[NC][8], m2[NC][NC][8];                /* what Magic types after one or two characters (0 at the end) */
    B ad[NC][NC], ms[NC][2], a2[NC][NC][NC];   /* swaps after one character, Magic swaps, swaps after two */
    int nw; B wa[256], wb[256], wl[256], w[256][24];   /* word pairs: first letter, second key, the rest of the word + Space */
} Rules;
/* raw: codes, + CAP for a capital. out: keys (+ WPAIR for a word pair's second key); held: 1 Shift is down, 2 a Shift symbol that needs a new press.
   Returns the number of keys; saved: characters typed without a press of their own; presses: with the new Shift presses */
long type_text(const Rules *r, const B *raw, long n, B *out, B *held, long *saved, long *presses) {
    long o = 0, sv = 0, np = 0; int prev = 0, prev2 = 0, lm = 0, down = 0, many = 0;
    #define PUT(k, h) (np += r->press[(k) & 63] + ((h) == 2), out[o] = (B)(k), held[o++] = (B)(h))
    for (long i = 0; i < n; i++) {
        int c0 = raw[i], ch = c0 & 63, cap = c0 >= CAP;
        if (r->nw && (prev2 == SPACE || prev2 == NL)) { int hit = -1;
            for (int j = 0; j < r->nw && hit < 0; j++) if (r->wa[j] == prev) { int l = r->wl[j], k = 0; if (i + l <= n) { while (k < l && raw[i + k] == r->w[j][k]) k++; if (k == l) hit = j; } }
            if (hit >= 0) { int l = r->wl[hit]; PUT(r->wb[hit] | WPAIR, 0); sv += l - 1; i += l - 1; prev2 = l > 1 ? r->w[hit][l - 2] : prev; prev = SPACE; lm = many = down = 0; continue; } }
        if (ch == NL) { PUT(ENTER, 0); prev2 = prev; prev = SPACE; lm = many = down = 0; continue; }      /* T29: after Enter a word starts, as after Space, so every word is typed the same way there */
        if (r->ph[ch]) { if (many && prev == SPACE && !down) down = 1, sv++; PUT(r->ph[ch], down ? 1 : 2); prev2 = prev; prev = 0; lm = many = 0; down = 1; continue; }
        if (cap && !down) { if (many && prev == SPACE) sv++; else PUT(SHIFT, 0); }       /* Magic still held after a phrase that ends in Space makes a capital */
        if (cap) down = 1; else if (ch != SPACE) down = 0;
        if (cap && r->ck[ch]) { PUT(r->ck[ch], 1); lm = many = 0; prev2 = prev; prev = ch; continue; }       /* T25: this capital is on Shift + a symbol key */
        int e = ch, M = 0, p = prev, act = r->rule[p] && !lm, ms = act && r->ms[p][0];
        if (act && !cap && !many && !ms) { const B *w = r->m2[prev2][p][0] ? r->m2[prev2][p] : r->m1[p];
            if (w[0] && w[1]) { int l = 0; while (w[l]) l++; if (i + l <= n) { int k = 0; while (k < l && raw[i + k] == w[k]) k++;
                if (k == l) { PUT(MAGIC, 0); sv += l - 1; i += l - 1; prev2 = w[l - 2]; prev = w[l - 1]; many = 1; continue; } } } }
        if (act && ch) {
            int a = r->ad[p][ch];
            if (ms) { int c = r->ms[p][0], x = r->ms[p][1]; if (cap && (ch == c || ch == prev || ch == x)) e = ch; else if (ch == c) M = 1; else if (ch == prev) e = x; else if (ch == x) e = c; else if (a) e = a; }
            else if (r->m1[p][0]) { if (!r->m1[p][1] && r->m1[p][0] == ch) M = 1; else if (a) e = a; }
            else if (a) e = a; else if (ch == prev) M = 1;
            const B *w = r->m2[prev2][p];
            if (w[0]) { if (!w[1] && w[0] == ch) M = 1; else if (M) M = 0, e = a ? a : ch; }
            if (M && (cap || (many && !ms))) M = 0, e = a ? a : ch;                       /* the Shift thumb can't press Magic too; no Magic right after a phrase */
            int q = r->a2[prev2][p][ch]; if (q && (q != ch || !M)) M = 0, e = q;
        }
        if (cap && !M && r->sym[e]) e = ch;
        PUT(M ? MAGIC : e, down); lm = M; many = 0; prev2 = prev; prev = ch;
    }
    *saved = sv; *presses = np; return o;
}
/* which copy of a mirrored letter is pressed (finger key or thumb key), and swaps that depend on the hand */
typedef struct { int f[NC], hand[NC]; double x[NC]; int pos[NC]; int mk[2], mt[2], mth[2], own, same, TA; int pair[NC], ph[NC]; int memory, look; } Hands;
static double st1(const Hands *k, int a, int b) { if (!k->pos[a] || !k->pos[b]) return 0; int f = k->f[a], g = k->f[b]; if (f == g || (f <= 4) != (g <= 4)) return 0; double d = fabs(k->x[a] - k->x[b]) - 0.25; d = (d > 0 ? d : 0) / abs(f - g); d = d * d - 1; return 80 * (d > 0 ? d : 0); }
void pick_copies(const Hands *k, B *o, const B *held, long n) {
    /* look: what the typist goes by. 0: the two keys before and the two after; 1: only the two before; 2: only the one before */
    /* memory 0: next to a mirrored letter's finger key the finger counts as unknown (as until T19); 1: once chosen, it is known */
    int m0 = k->mk[0], m1 = k->mk[1];
    #define CP(c) (((c) & 63) && (((c) & 63) == m0 || ((c) & 63) == m1) && !((c) & WPAIR))
    #define FG(j) ((j) < 0 || (j) >= n || (CP(o[j]) && !((j) < i && k->memory)) ? -1 : k->f[o[j] & 63])
    if (m0 || m1) for (long i = 0; i < n; i++) if (CP(o[i])) {
        int m = o[i] == m0 ? 0 : 1, key[2] = {o[i], k->mt[m]}, f[2] = {k->f[key[0]], k->f[key[1]]}, h[2] = {k->hand[key[0]], k->mth[m]}, ok[2] = {1, 1}, a, b;
        if (held[i]) { a = f[0] != k->TA; b = f[1] != k->TA; if (a || b) ok[0] = a, ok[1] = b; }
        if (ok[0] + ok[1] == 1) { o[i] = key[!ok[0]]; continue; }
        int n1 = FG(i - 1), a1 = k->look ? -1 : FG(i + 1), n2 = k->look > 1 ? -1 : FG(i - 2), a2 = k->look ? -1 : FG(i + 2);
        a = f[0] != n1 && f[0] != a1; b = f[1] != n1 && f[1] != a1; if (a || b) ok[0] = a, ok[1] = b;
        a = ok[0] && f[0] != n2 && f[0] != a2; b = ok[1] && f[1] != n2 && f[1] != a2; if (a || b) ok[0] = a, ok[1] = b;
        if (ok[0] + ok[1] == 1) { o[i] = key[!ok[0]]; continue; }
        if (k->own) { o[i] = key[0]; continue; }
        int pk = i > 0 ? o[i - 1] & 63 : 0, nk = !k->look && i + 1 < n && !CP(o[i + 1]) ? o[i + 1] & 63 : 0; double c0 = st1(k, pk, key[0]) + st1(k, key[0], nk), c1 = st1(k, pk, key[1]) + st1(k, key[1], nk);
        if (c0 != c1) { double mn = c0 < c1 ? c0 : c1; ok[0] = c0 <= mn + 1e-9; ok[1] = c1 <= mn + 1e-9; if (ok[0] + ok[1] == 1) { o[i] = key[!ok[0]]; continue; } }
        int last = i > 0 ? k->hand[o[i - 1] & 63] : -1; if (last < 0 || h[0] == h[1]) { o[i] = key[0]; continue; }
        o[i] = h[0] == (k->same ? last : 1 - last) ? key[0] : key[1];
    }
    int any = 0; for (int c = 0; c < NC; c++) any |= k->pair[c]; if (!any) return;
    int last = -1; for (long i = 0; i < n; i++) { int c = o[i] & 63; if (!(o[i] & WPAIR) && k->pair[c] && last == k->ph[c]) c = o[i] = (B)k->pair[c]; if (k->hand[c] >= 0) last = k->hand[c]; }
}
/* counts of every triple of keys, and the four costs that span three or four presses */
void count(const B *t, long n, const int *f, U *tri, long *flow) {
    memset(tri, 0, sizeof(U) * NC * NC * NC); long c0 = 0, c1 = 0, c2 = 0, c3 = 0; int r = 0; B roll[NC][NC]; int F[NC];
    for (int a = 0; a < NC; a++) { F[a] = f[a]; for (int b = 0; b < NC; b++) roll[a][b] = f[a] >= 0 && f[b] >= 0 && f[a] != f[b] && (f[a] <= 4) == (f[b] <= 4); }
    int x = 0, y = 0, z = 0;                                                             /* the three keys before (0 = none) */
    for (long i = 0; i < n; i++) { int c = t[i] & 63; if (i > 1) tri[(y << 12) | (z << 6) | c]++;
        if (i > 0) { r = roll[z][c] ? r + 1 : 0; c1 += r == 4; c2 += r > 4; if (i > 1) c3 += (r > 0) & (F[y] == F[z]) & (y != z); }
        if (i > 2) { int b = F[c]; c0 += (b >= 0) & (F[x] == b) & (x != c) & (F[z] != b) & (F[y] != b); }
        x = y; y = z; z = c; }
    flow[0] = c0; flow[1] = c1; flow[2] = c2; flow[3] = c3;
}


/* T29: which finger presses each key when the whole text is looked at: one choice for every press, so that all of it together is cheapest by the prices
   above (choose() sees two or three keys at a time). Returns how many presses, in %, are two keys in a row by one finger. The keys: out, n of them. */
#define OP 5
static int opf(const Key *k, int o) { return o ? k->af[o - 1] : k->f; }
static double wtake(const Board *bd, const Prices *pr, const Key *k, int op, const Key *o, int direct) {
    if (!op) return 0; int i = op - 1, th = isthumb(k->af[i]); double own = fw(k->f), alt = 50 * (direct ? pr->cover : pr->skipcover) / 12, base = alt * own * pr->base;
    double c = alt * own * reach01(k->ad[i]) * helperw(k->af[i], k->f) + (th ? bd->share[k->af[i] - 4] * 250 * pr->thumbpair / 12 : 0); if (o && !th) c *= gap(k, o);
    if (o && k->stack[i] != 0 && (!direct || !slides(k, o))) c += k->stack[i] * 100 * (direct ? pr->stacked : pr->skipstacked) / 12 * own; return base + c;
}
#define KEYAT(i) ((i) >= 0 && (i) < n ? at[out[i] & 63] : -1)
#define RIVAL(a, b) ((a) >= 0 && (b) >= 0 && (a) != (b) && !bd->k[a].thumb && bd->k[a].f == bd->k[b].f)
double whole(const Board *bd, const Prices *pr, const int *at, const B *out, long n) {
    if (n < 2) return 0; B *pf = malloc(n); float *pc = malloc(sizeof(float) * MK * OP * MK * OP), *sc = malloc(sizeof(float) * MK * OP * MK * OP), tc[10][10][10];
    for (int i = 0; i < bd->n; i++) for (int a = 0; a <= bd->k[i].na; a++) for (int j = 0; j < bd->n; j++) for (int b = 0; b <= bd->k[j].na; b++) { int q = (i * OP + a) * MK * OP + j * OP + b;
        pc[q] = (float)paircost(pr, &bd->k[i], opf(&bd->k[i], a), &bd->k[j], opf(&bd->k[j], b)); sc[q] = (float)skipcost(pr, &bd->k[i], opf(&bd->k[i], a), &bd->k[j], opf(&bd->k[j], b)); }
    for (int a = 0; a < 10; a++) for (int b = 0; b < 10; b++) for (int c = 0; c < 10; c++) { int th = isthumb(a) || isthumb(b) || isthumb(c); double v = 0;
        if (redirect(a, b, c)) v += 100 * pr->redirect / 12 + (!th && mir(a) != 3 && mir(b) != 3 && mir(c) != 3 ? 100 * pr->weak / 12 : 0); if (!th && third(a, b, c)) v += 100 * pr->third / 12; tc[a][b][c] = (float)v; }
    typedef struct { float v[OP][OP]; } V; V cur, nxt; B (*from)[OP][OP] = malloc((size_t)(n + 1) * OP * OP); if (!from) { free(pf); return -1; }
    for (int a = 0; a < OP; a++) for (int b = 0; b < OP; b++) cur.v[a][b] = 1e30f;
    int N0 = KEYAT(0) >= 0 ? bd->k[KEYAT(0)].na : 0; for (int b = 0; b <= N0; b++) cur.v[0][b] = 0;       /* a state: the choices for the press before and for this one */
    for (long i = 0; i < n; i++) {
        int p = KEYAT(i - 1), k = KEYAT(i), q = KEYAT(i + 1), p2 = KEYAT(i - 2), q2 = KEYAT(i + 2), np = p >= 0 ? bd->k[p].na : 0, nk = k >= 0 ? bd->k[k].na : 0, nq = q >= 0 ? bd->k[q].na : 0;
        int near = RIVAL(k, p) || RIVAL(k, q), far = near ? -1 : RIVAL(k, p2) ? p2 : RIVAL(k, q2) ? q2 : -1;
        double cost[OP][3]; if (k >= 0) for (int b = 0; b <= nk; b++) { cost[b][0] = far >= 0 ? wtake(bd, pr, &bd->k[k], b, &bd->k[far], 0) : wtake(bd, pr, &bd->k[k], b, 0, 1); cost[b][1] = RIVAL(k, p) ? wtake(bd, pr, &bd->k[k], b, &bd->k[p], 1) : 0; cost[b][2] = RIVAL(k, q) ? wtake(bd, pr, &bd->k[k], b, &bd->k[q], 1) : 0; }
        for (int b = 0; b < OP; b++) for (int c = 0; c < OP; c++) nxt.v[b][c] = 1e30f;
        for (int b = 0; b <= nk; b++) for (int c = 0; c <= nq; c++) { if (k >= 0 && k == q && b != c) continue; float best = 1e30f; int arg = 0;
            for (int a = 0; a <= np; a++) { float v = cur.v[a][b]; if (v >= 1e29f) continue; if (p >= 0 && p == q && a != c) continue;
                if (b && resting(&bd->k[k]) && !(RIVAL(k, p) && !a) && !RIVAL(k, p2)) continue;      /* its own finger still rests on it */
                if (k >= 0) v += (float)(RIVAL(k, p) && !a ? cost[b][1] : RIVAL(k, q) && !c ? cost[b][2] : cost[b][0]);
                if (k >= 0 && q >= 0) { v += pc[(k * OP + b) * MK * OP + q * OP + c]; if (p >= 0) v += sc[(p * OP + a) * MK * OP + q * OP + c] + tc[opf(&bd->k[p], a)][opf(&bd->k[k], b)][opf(&bd->k[q], c)]; }
                if (v < best) best = v, arg = a; }
            nxt.v[b][c] = best; from[i][b][c] = (B)arg; }
        float lo = 1e30f; for (int b = 0; b < OP; b++) for (int c = 0; c < OP; c++) if (nxt.v[b][c] < lo) lo = nxt.v[b][c];
        for (int b = 0; b < OP; b++) for (int c = 0; c < OP; c++) cur.v[b][c] = nxt.v[b][c] >= 1e29f ? 1e30f : nxt.v[b][c] - lo;
    }
    int b = 0, c = 0; for (int x = 1; x < OP; x++) if (cur.v[x][0] < cur.v[b][0]) b = x;
    for (long i = n - 1; i >= 0; i--) { int k = KEYAT(i), f = k >= 0 ? opf(&bd->k[k], b) : 255; pf[i] = (B)f; int a = from[i][b][c]; c = b; b = a; }
    long same1 = 0; for (long i = 1; i < n; i++) { int k = KEYAT(i), p = KEYAT(i - 1); same1 += k >= 0 && p >= 0 && k != p && pf[i] == pf[i - 1] && !bd->k[k].thumb && !bd->k[p].thumb; }
    free(from); free(pf); free(pc); free(sc); return 100.0 * same1 / n;
}
#undef OP
#undef KEYAT
#undef RIVAL

/* ---------------------------------------------------------------- the score */
typedef struct { double mono[NC], bi[NC][NC], sk[NC][NC]; int nt; U *key; double *cnt; } Grams;
static int bycount(const void *a, const void *b) { const uint64_t x = *(const uint64_t *)a, y = *(const uint64_t *)b; return x < y ? 1 : x > y ? -1 : 0; }
/* limit: only the most common triples (mana2 used 2000), 0 = all of them. t, n: the text (its ends are not in the triples) */
Grams *grams_new(const U *tri, const B *t, long n, int limit) {
    Grams *G = calloc(1, sizeof *G); uint64_t *L = malloc(sizeof(uint64_t) * NC * NC * NC); int m = 0;
    for (int i = 0; i < NC * NC * NC; i++) if (tri[i]) { int a = i >> 12, b = (i >> 6) & 63, c = i & 63; double v = tri[i]; G->mono[a] += v; G->bi[a][b] += v; G->sk[a][c] += v; if (a && b && c) L[m++] = ((uint64_t)tri[i] << 18) | (U)i; }
    if (n > 1) { int a = t[n - 2] & 63, b = t[n - 1] & 63; G->mono[a]++; G->mono[b]++; G->bi[a][b]++; }
    if (limit > 0 && m > limit) { qsort(L, m, sizeof *L, bycount); m = limit; }
    G->nt = m; G->key = malloc(sizeof(U) * (m + 1)); G->cnt = malloc(sizeof(double) * (m + 1)); for (int i = 0; i < m; i++) G->key[i] = L[i] & 0x3ffff, G->cnt[i] = (double)(L[i] >> 18);
    free(L); return G;
}
void grams_free(Grams *G) { if (G) { free(G->key); free(G->cnt); free(G); } }
double gram_count(const Grams *G, int c) { return G->mono[c]; }
double price(const Line *l, double v) { double s = 0, lo = 0; for (int i = 0; i < l->nb; i++) { double hi = i + 1 < l->nb ? l->b[i] : 1e300; if (v <= lo) break; s += l->m[i] * ((v < hi ? v : hi) - lo); lo = hi; } return s; }
static void addup(double *s, const double *t, double w, int c) { for (int q = 0; q < c; q++) s[q] += t[q] * w; }
/* at: code -> key (-1 = not on the board). val: every measure's total; returns the points per 100 presses */
double score(const Prices *p, const Tables *T, const Grams *G, const int *at, double *val) {
    double s[4][ML] = {{0}}, N[4] = {0}; int n = T->n;
    for (int a = 1; a < NC; a++) { int i = at[a]; if (i < 0) continue; N[KEY] += G->mono[a]; addup(s[KEY], T->t[KEY] + i * T->c[KEY], G->mono[a], T->c[KEY]);
        for (int b = 1; b < NC; b++) { int j = at[b]; if (j < 0) continue; double w = G->bi[a][b]; if (w) N[PAIR] += w, addup(s[PAIR], T->t[PAIR] + (i * n + j) * T->c[PAIR], w, T->c[PAIR]); w = G->sk[a][b]; if (w) N[SKIP] += w, addup(s[SKIP], T->t[SKIP] + (i * n + j) * T->c[SKIP], w, T->c[SKIP]); } }
    for (int q = 0; q < G->nt; q++) { U g = G->key[q]; int i = at[g >> 12], j = at[(g >> 6) & 63], k = at[g & 63]; if (i < 0 || j < 0 || k < 0) continue; N[TRIPLE] += G->cnt[q]; addup(s[TRIPLE], T->t[TRIPLE] + ((i * n + j) * n + k) * T->c[TRIPLE], G->cnt[q], T->c[TRIPLE]); }
    double tot = 0; for (int k = 0; k < 4; k++) for (int q = 0; q < T->c[k]; q++) { double v = N[k] ? s[k][q] / N[k] : 0; int l = T->id[k][q]; if (val) val[l] = v; tot += price(&p->l[l], v); }
    return tot;
}

/* ---------------------------------------------------------------- moving letters: the best trade of two keys, again and again */
typedef struct { int kind, nq; double *t; int l[ML]; } Pack;   /* one kind's lines: column 0 adds up every line without steps */
static Pack pack(const Prices *p, const Tables *T, int k) {
    Pack P = {k, 1, 0, {0}}; int n = T->n, sz = k == KEY ? n : k == TRIPLE ? n * n * n : n * n, c = T->c[k], step[ML], ns = 0;
    for (int q = 0; q < c; q++) if (p->l[T->id[k][q]].nb > 1) step[ns] = q, P.l[1 + ns++] = T->id[k][q];
    P.nq = 1 + ns; P.t = malloc(sizeof(double) * sz * P.nq);
    for (int i = 0; i < sz; i++) { double s = 0; for (int q = 0; q < c; q++) { const Line *L = &p->l[T->id[k][q]]; if (L->nb == 1) s += L->m[0] * T->t[k][i * c + q]; } P.t[i * P.nq] = s; for (int q = 0; q < ns; q++) P.t[i * P.nq + 1 + q] = T->t[k][i * c + step[q]]; }
    return P;
}
/* move: the codes that may move. at is changed. Returns the number of trades */
int climb(const Prices *p, const Tables *T, const Grams *G, int *at, const int *move, int nm, int maxit, double *first, double *last) {
    int n = T->n; Pack P[4]; for (int k = 0; k < 4; k++) P[k] = pack(p, T, k);
    double S[4][ML] = {{0}}, N[4] = {0}; int on[NC], no = 0; for (int a = 1; a < NC; a++) if (at[a] >= 0) on[no++] = a;
    #define TK(i) (P[KEY].t + (i) * P[KEY].nq)
    #define T2(k, i, j) (P[k].t + ((i) * n + (j)) * P[k].nq)
    #define T3(i, j, m) (P[TRIPLE].t + (((i) * n + (j)) * n + (m)) * P[TRIPLE].nq)
    for (int x = 0; x < no; x++) { int a = on[x]; N[KEY] += G->mono[a]; addup(S[KEY], TK(at[a]), G->mono[a], P[KEY].nq); for (int y = 0; y < no; y++) { int b = on[y]; double w = G->bi[a][b]; N[PAIR] += w; addup(S[PAIR], T2(PAIR, at[a], at[b]), w, P[PAIR].nq); w = G->sk[a][b]; N[SKIP] += w; addup(S[SKIP], T2(SKIP, at[a], at[b]), w, P[SKIP].nq); } }
    int *lst[NC], ln[NC] = {0}; for (int pass = 0; pass < 2; pass++) { if (pass) for (int c = 0; c < NC; c++) lst[c] = malloc(sizeof(int) * (ln[c] + 1)), ln[c] = 0;
        for (int q = 0; q < G->nt; q++) { int a = G->key[q] >> 12, b = (G->key[q] >> 6) & 63, c = G->key[q] & 63; if (at[a] < 0 || at[b] < 0 || at[c] < 0) continue;
            if (!pass) { N[TRIPLE] += G->cnt[q]; addup(S[TRIPLE], T3(at[a], at[b], at[c]), G->cnt[q], P[TRIPLE].nq); ln[a]++; if (b != a) ln[b]++; if (c != a && c != b) ln[c]++; }
            else { lst[a][ln[a]++] = q; if (b != a) lst[b][ln[b]++] = q; if (c != a && c != b) lst[c][ln[c]++] = q; } } }
    #define TOT(s) ({ double t_ = 0; for (int k = 0; k < 4; k++) if (N[k]) { t_ += s[k][0] / N[k]; for (int q = 1; q < P[k].nq; q++) t_ += price(&p->l[P[k].l[q]], s[k][q] / N[k]); } t_; })
    double cur = TOT(S), D[4][ML]; if (first) *first = cur; int it = 0;
    for (; it < maxit; it++) { double best = cur + 1e-9; int ba = 0, bb = 0; double BD[4][ML];
        for (int x = 0; x < nm; x++) for (int y = x + 1; y < nm; y++) { int a = move[x], b = move[y], i = at[a], j = at[b]; memcpy(D, S, sizeof D);
            for (int q = 0; q < P[KEY].nq; q++) D[KEY][q] += (G->mono[a] - G->mono[b]) * (TK(j)[q] - TK(i)[q]);
            for (int k = PAIR; k <= SKIP; k++) { const double (*W)[NC] = k == PAIR ? G->bi : G->sk; int nq = P[k].nq; double *d = D[k];
                for (int z = 0; z < no; z++) { int c = on[z]; if (c == a || c == b) continue; int m = at[c]; double w1 = W[a][c] - W[b][c], w2 = W[c][a] - W[c][b]; const double *u = T2(k, j, m), *v = T2(k, i, m), *s = T2(k, m, j), *t = T2(k, m, i); for (int q = 0; q < nq; q++) d[q] += w1 * (u[q] - v[q]) + w2 * (s[q] - t[q]); }
                double w1 = W[a][a] - W[b][b], w2 = W[a][b] - W[b][a]; const double *u = T2(k, j, j), *v = T2(k, i, i), *s = T2(k, j, i), *t = T2(k, i, j); for (int q = 0; q < nq; q++) d[q] += w1 * (u[q] - v[q]) + w2 * (s[q] - t[q]); }
            at[a] = j; at[b] = i; int nq = P[TRIPLE].nq; double *d = D[TRIPLE];
            for (int s = 0; s < 2; s++) { int c0 = s ? b : a; for (int e = 0; e < ln[c0]; e++) { int q = lst[c0][e], g = G->key[q], c1 = g >> 12, c2 = (g >> 6) & 63, c3 = g & 63; if (s && (c1 == a || c2 == a || c3 == a)) continue;
                #define OLD(c) ((c) == a ? i : (c) == b ? j : at[c])
                const double *u = T3(at[c1], at[c2], at[c3]), *v = T3(OLD(c1), OLD(c2), OLD(c3)); for (int z = 0; z < nq; z++) d[z] += G->cnt[q] * (u[z] - v[z]); } }
            at[a] = i; at[b] = j; double t = TOT(D); if (t > best) best = t, ba = a, bb = b, memcpy(BD, D, sizeof D); }
        if (!ba) break; int i = at[ba]; at[ba] = at[bb]; at[bb] = i; memcpy(S, BD, sizeof S); cur = best; }
    if (last) *last = cur; for (int k = 0; k < 4; k++) free(P[k].t); for (int c = 0; c < NC; c++) free(lst[c]); return it;
}
