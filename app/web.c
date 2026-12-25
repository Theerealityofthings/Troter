/* Troter's scorer for a web page: the same troter.c, with small functions that engine.js can call.
   Built by build.py. Nothing about the scoring is changed here. */
#include "../scorer/troter.c"
static Board bd; static Prices pr; static Rules ru; static Hands hd; static Tables *T; static Grams *G;
static B *raw, *out, *held; static long nraw, room; static U tri[NC * NC * NC];
double box[256];                              /* numbers in and out */
int at[NC], fin[NC], mv[NC];
double *box_(void) { return box; }  int *at_(void) { return at; }  int *fin_(void) { return fin; }  int *mv_(void) { return mv; }  B *out_(void) { return out; }  B *held_(void) { return held; }  B *rules_w(int j) { return ru.w[j]; }

void prices_new(void) { memset(&pr, 0, sizeof pr); }
void price_line(int kind, int what, int nb) { Line *l = &pr.l[pr.nl++]; l->kind = kind; l->what = what; l->nb = nb; for (int i = 0; i < 4; i++) l->m[i] = box[i], l->b[i] = box[4 + i]; }
void price_first(void) { memcpy(&pr.base, box, 18 * sizeof(double)); }                                   /* base ... skipnear, in the struct's order */
void price_tables(void) { const double *q = box; for (int i = 0; i < 6; i++) for (int j = 0; j < 3; j++) pr.roll[i][j] = *q++; for (int i = 0; i < 4; i++) pr.tothumb[i] = *q++; for (int i = 0; i < 2; i++) pr.fromthumb[i] = *q++;
    for (int i = 0; i < 4; i++) for (int j = 0; j < 4; j++) for (int k = 0; k < 2; k++) pr.scissorw[i][j][k] = *q++; }

void board_new(double rowpitch, int hassplay) { memset(&bd, 0, sizeof bd); bd.rowpitch = (float)rowpitch; bd.hassplay = hassplay; for (int i = 0; i < 4; i++) bd.splay[i] = (float)box[i]; bd.share[0] = box[4]; bd.share[1] = box[5]; }
void board_key(double x, double y, int row, int col, int f, int na) { Key *k = &bd.k[bd.n++]; k->x = (float)x; k->y = (float)y; k->row = row; k->col = col; k->f = f; k->na = na; for (int i = 0; i < na; i++) k->af[i] = (int)box[i], k->ad[i] = (float)box[4 + i]; }
void board_rest(double hx, double hy) { Key *k = &bd.k[bd.n - 1]; k->hx = (float)hx; k->hy = (float)hy; k->home = 1; }
void board_done(void) { board_init(&bd); if (T) tables_free(T); T = tables_new(&bd, &pr); }

B *text_room(long n) { if (n > room) { free(raw); free(out); free(held); raw = malloc(n + 1); out = malloc(2 * n + 2); held = malloc(2 * n + 2); room = n; } nraw = n; return raw; }

void rules_new(void) { memset(&ru, 0, sizeof ru); memset(&hd, 0, sizeof hd); hd.memory = 1; hd.TA = 20; for (int c = 0; c < NC; c++) hd.f[c] = hd.hand[c] = -1; }
void r_kind(int c, int rule, int press, int sym) { ru.rule[c] = rule; ru.press[c] = press; ru.sym[c] = sym; }
void r_shift(int c, int key, int capital) { if (capital) ru.ck[c] = key; else ru.ph[c] = key; }
void r_magic(int a, int b, int i, int c) { if (b < 0) ru.m1[a][i] = c; else ru.m2[a][b][i] = c; }          /* the i-th letter Magic types after a, or after a b */
void r_swap(int a, int b, int c) { ru.ad[a][b] = c; }
void r_swap2(int a, int b, int c, int d) { ru.a2[a][b][c] = d; }
void r_mswap(int a, int c, int x) { ru.ms[a][0] = c; ru.ms[a][1] = x; }
void r_pair(int first, int second, int len) { int j = ru.nw++; ru.wa[j] = first; ru.wb[j] = second; ru.wl[j] = len; }
void r_pairletter(int i, int c) { ru.w[ru.nw - 1][i] = c; }
void h_key(int c, int f, int hand, double x, int finger) { hd.f[c] = f; hd.hand[c] = hand; if (finger) hd.pos[c] = 1, hd.x[c] = x; }
void h_pair(int a, int b) { if (hd.pos[a] && hd.pos[b] && a != b && hd.hand[a] != hd.hand[b]) { hd.pair[a] = b; hd.pair[b] = a; hd.ph[a] = hd.ph[b] = hd.hand[a]; } }

/* type the text: box = keys, saved, presses, new Shift presses */
long run_type(int hands) { long sv, np; long n = type_text(&ru, raw, nraw, out, held, &sv, &np); double ns = 0; for (long i = 0; i < n; i++) ns += held[i] == 2; if (hands) pick_copies(&hd, out, held, n); box[0] = n; box[1] = sv; box[2] = np; box[3] = ns; return n; }
/* and count it: box[4..7] the long-range costs */
void run_count(long n) { long fl[4]; count(out, n, fin, tri, fl); if (G) grams_free(G); G = grams_new(tri, out, n, 0); for (int i = 0; i < 4; i++) box[4 + i] = 100.0 * fl[i] / (n > 1 ? n : 1); }
double run_mono(int c) { return G->mono[c]; }
double run_score(void) { return score(&pr, T, G, at, box + 16); }
int run_climb(int nm, int maxit) { return climb(&pr, T, G, at, mv, nm, maxit, &box[0], &box[1]); }

/* Which finger presses each key: one choice for every press of the typed text, so that the whole text is cheapest by the same prices that choose
   the fingers in troter.c (there for two and three keys at a time). who[key][finger] = presses; pf[i] = the finger of press i. */
#undef OP
#define OP 5
int who[NC * 10]; int *who_(void) { return who; }
static B *pf; static long pfroom;
B *pf_(void) { return pf; }
static float pc[MK * OP][MK * OP], sc[MK * OP][MK * OP], tc[10][10][10];
static void who_tables(void) {
    for (int i = 0; i < bd.n; i++) for (int a = 0; a <= bd.k[i].na; a++) for (int j = 0; j < bd.n; j++) for (int b = 0; b <= bd.k[j].na; b++) {
        pc[i * OP + a][j * OP + b] = (float)paircost(&pr, &bd.k[i], opf(&bd.k[i], a), &bd.k[j], opf(&bd.k[j], b)); sc[i * OP + a][j * OP + b] = (float)skipcost(&pr, &bd.k[i], opf(&bd.k[i], a), &bd.k[j], opf(&bd.k[j], b)); }
    for (int a = 0; a < 10; a++) for (int b = 0; b < 10; b++) for (int c = 0; c < 10; c++) { int th = isthumb(a) || isthumb(b) || isthumb(c); double v = 0;
        if (redirect(a, b, c)) v += 100 * pr.redirect / 12 + (!th && mir(a) != 3 && mir(b) != 3 && mir(c) != 3 ? 100 * pr.weak / 12 : 0); if (!th && third(a, b, c)) v += 100 * pr.third / 12; tc[a][b][c] = (float)v; }
}
/* what it costs that another finger than its own takes key k. o: the key of its own finger next to it (or two away), if there is one */
static double takeover(const Key *k, int op, const Key *o, int direct) {
    if (!op) return 0; int i = op - 1, th = isthumb(k->af[i]); double own = fw(k->f), alt = 50 * (direct ? pr.cover : pr.skipcover) / 12, base = alt * own * pr.base;
    double c = alt * own * reach01(k->ad[i]) * helperw(k->af[i], k->f) + (th ? bd.share[k->af[i] - 4] * 250 * pr.thumbpair / 12 : 0); if (o && !th) c *= gap(k, o);
    if (o && k->stack[i] != 0 && (!direct || !slides(k, o))) c += k->stack[i] * 100 * (direct ? pr.stacked : pr.skipstacked) / 12 * own; return base + c;
}
#undef KEYAT
#undef RIVAL
#define KEYAT(i) ((i) >= 0 && (i) < n ? at[out[i] & 63] : -1)
#define RIVAL(a, b) ((a) >= 0 && (b) >= 0 && (a) != (b) && !bd.k[a].thumb && bd.k[a].f == bd.k[b].f)
double run_fingers(long n) {
    memset(who, 0, sizeof who); if (n + 1 > pfroom) { free(pf); pf = malloc(n + 1); pfroom = n + 1; } if (n < 1) return 0; who_tables();
    typedef struct { float v[OP][OP]; } V; V cur, nxt; B (*from)[OP][OP] = malloc((size_t)(n + 1) * OP * OP); if (!from) return -1;
    for (int a = 0; a < OP; a++) for (int b = 0; b < OP; b++) cur.v[a][b] = 1e30f;
    int N0 = KEYAT(0) >= 0 ? bd.k[KEYAT(0)].na : 0; for (int b = 0; b <= N0; b++) cur.v[0][b] = 0;       /* a state: the choices for the press before and for this one */
    for (long i = 0; i < n; i++) {
        int p = KEYAT(i - 1), k = KEYAT(i), q = KEYAT(i + 1), p2 = KEYAT(i - 2), q2 = KEYAT(i + 2), np = p >= 0 ? bd.k[p].na : 0, nk = k >= 0 ? bd.k[k].na : 0, nq = q >= 0 ? bd.k[q].na : 0;
        int near = RIVAL(k, p) || RIVAL(k, q), far = near ? -1 : RIVAL(k, p2) ? p2 : RIVAL(k, q2) ? q2 : -1;
        double cost[OP][3]; if (k >= 0) for (int b = 0; b <= nk; b++) { cost[b][0] = far >= 0 ? takeover(&bd.k[k], b, &bd.k[far], 0) : takeover(&bd.k[k], b, 0, 1); cost[b][1] = RIVAL(k, p) ? takeover(&bd.k[k], b, &bd.k[p], 1) : 0; cost[b][2] = RIVAL(k, q) ? takeover(&bd.k[k], b, &bd.k[q], 1) : 0; }
        for (int b = 0; b < OP; b++) for (int c = 0; c < OP; c++) nxt.v[b][c] = 1e30f;
        for (int b = 0; b <= nk; b++) for (int c = 0; c <= nq; c++) { if (k >= 0 && k == q && b != c) continue; float best = 1e30f; int arg = 0;
            for (int a = 0; a <= np; a++) { float v = cur.v[a][b]; if (v >= 1e29f) continue; if (p >= 0 && p == q && a != c) continue;
                if (b && k >= 0 && resting(&bd.k[k]) && !(RIVAL(k, p) && !a) && !RIVAL(k, p2)) continue;      /* its own finger still rests on it, as in troter.c */
                if (k >= 0) v += (float)(RIVAL(k, p) && !a ? cost[b][1] : RIVAL(k, q) && !c ? cost[b][2] : cost[b][0]);
                if (k >= 0 && q >= 0) { v += pc[k * OP + b][q * OP + c]; if (p >= 0) v += sc[p * OP + a][q * OP + c] + tc[opf(&bd.k[p], a)][opf(&bd.k[k], b)][opf(&bd.k[q], c)]; }
                if (v < best) best = v, arg = a; }
            nxt.v[b][c] = best; from[i][b][c] = (B)arg; }
        float lo = 1e30f; for (int b = 0; b < OP; b++) for (int c = 0; c < OP; c++) if (nxt.v[b][c] < lo) lo = nxt.v[b][c];
        box[60] = (i ? box[60] : 0) + lo; for (int b = 0; b < OP; b++) for (int c = 0; c < OP; c++) cur.v[b][c] = nxt.v[b][c] >= 1e29f ? 1e30f : nxt.v[b][c] - lo;
    }
    int b = 0, c = 0; for (int x = 1; x < OP; x++) if (cur.v[x][0] < cur.v[b][0]) b = x;
    for (long i = n - 1; i >= 0; i--) { int k = KEYAT(i), f = k >= 0 ? opf(&bd.k[k], b) : 255; pf[i] = (B)f; if (k >= 0) who[(out[i] & 63) * 10 + f]++; int a = from[i][b][c]; c = b; b = a; }
    free(from); return box[60];
}
