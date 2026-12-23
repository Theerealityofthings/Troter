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
void price_first(void) { memcpy(&pr.base, box, 17 * sizeof(double)); }                                   /* base ... third, in the struct's order */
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
