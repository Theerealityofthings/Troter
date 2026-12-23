/* The generator: runs beside the page so that nothing freezes. It is a small version of row-stagger/search/search.py:
   random starts, trades of two keys, shakes, and rules that must earn more than they cost. */
if (typeof importScripts !== 'undefined') importScripts('engine.js');
const EMPTY = { rows: ['skip x l d m w f y o u - skip', 'b n r t s g . h a e i ,', 'skip q j k c v \' p " z ? skip'], thumbs: [['skip', 'space', '$'], ['^', '@', 'skip']], aside: 1, x: null, rules: { shiftp: { '!': '.', ':': ',' } } };
class Generator {
  constructor(e, say) { this.e = e; this.say = say; }
  sample(t, n) { const u = this.e.codes(this.e.clean(t)); if (u.length <= n) return u; const k = 30, L = Math.floor(n / k), o = new Uint8Array(k * L); for (let i = 0; i < k; i++) o.set(u.subarray(Math.floor(i * u.length / k), Math.floor(i * u.length / k) + L), i * L); return o; }
  shuffle(L, pins, n = 0) {
    const g = L.rows.map(r => r.split(' ')), c = []; g.forEach((r, i) => r.forEach((t, j) => { if (t !== 'skip' && !pins.includes(t)) c.push([i, j]); }));
    const sw = (a, b) => { const [i, j] = c[a], [k, l] = c[b]; [g[i][j], g[k][l]] = [g[k][l], g[i][j]]; };
    if (n) for (let i = 0; i < n; i++) sw(Math.random() * c.length | 0, Math.random() * c.length | 0); else for (let i = c.length - 1; i > 0; i--) sw(i, Math.random() * (i + 1) | 0);
    return { ...L, rows: g.map(r => r.join(' ')) };
  }
  locked(o) {      /* the empty start, with the locked keys where the layout on the page has them */
    const g = EMPTY.rows.map(r => r.split(' ')), at = k => { for (let i = 0; i < 3; i++) { const j = g[i].indexOf(k); if (j >= 0) return [i, j]; } };
    (o.lockedFrom?.rows || []).forEach((r, i) => r.split(' ').forEach((k, j) => { const p = o.pins.includes(k) && at(k); if (p && g[i][j] !== 'skip') { g[p[0]][p[1]] = g[i][j]; g[i][j] = k; } }));
    return { ...EMPTY, rows: g.map(r => r.join(' ')) };
  }
  stats(raw) {
    const n = this.e.d.chars, bi = {}, tri = {}, a = Array.from(raw, c => n[c & 63]);
    for (let i = 1; i < a.length; i++) { const k = a[i - 1] + a[i]; bi[k] = (bi[k] || 0) + 1; if (i > 1) { const t = a[i - 2] + k; tri[t] = (tri[t] || 0) + 1; } }
    const s = a.join('').toLowerCase(), ph = {}; for (const [x, y] of [[1, 2], [1, 3], [2, 2], [2, 3], [2, 4], [1, 4]]) { const c = {}; for (let i = 0; i + x + y <= s.length; i++) { const g = s.substr(i, x + y); if (/^[ a-z][a-z]*[a-z ]$/.test(g) && (x === 1 ? /^[a-z]/ : /^[a-z ][a-z]/).test(g) && !g.slice(x, -1).includes(' ')) c[g] = (c[g] || 0) + 1; } for (const g in c) if (c[g] * (y - 1) > s.length / 4000) ph[g.slice(0, x) + '|' + g.slice(x)] = c[g] * (y - 1); }
    this.S = { bi, tri, ph, tris: Object.entries(tri).sort((p, q) => q[1] - p[1]).slice(0, 5000) };
  }
  free(R, k) {      /* can this rule be added next to the others? */
    if (k.t === 'adapt') return !R.adapt?.[k.a + k.i] && !R.adapt?.[k.a + k.j] && R.magic?.[k.a] !== k.i && R.magic?.[k.a] !== k.j;
    if (k.t === 'adapt2') return !R.adapt2?.[k.a + k.i] && !R.adapt2?.[k.a + k.j];
    return !(R[k.t]?.[k.a]) && !(k.t === 'magic' && (R.adapt?.[k.a + k.w] || R.mswap?.[k.a]));
  }
  add(L, k) { const R = { ...L.rules, [k.t]: { ...(L.rules[k.t] || {}) } }; if (k.w) R[k.t][k.a] = k.w; else { R[k.t][k.a + k.i] = k.j; R[k.t][k.a + k.j] = k.i; } return { ...L, rules: R }; }
  candidates(L, kinds) {
    const { bi, tris, ph } = this.S, K = this.e.keys, on = Object.keys(K).filter(k => /[a-z.,'-]/.test(k)), out = [], left = f => f <= 4;
    const cost = (a, k) => { const A = K[a], Q = K[k]; let c = .8 * Math.abs(Q.r - 1) + (Q.f === 0 || Q.f === 9 ? .5 : 0); if (!A || a === k || left(A.f) !== left(Q.f)) return c; if (A.f === Q.f) return c + 5; const dr = Math.abs(A.r - Q.r); return c + (dr === 2 ? 2.2 : dr ? .5 : 0); };
    const swaps = (t, a, y, F, x) => { for (let i = 0; i < on.length; i++) for (let j = i + 1; j < on.length; j++) { const p = on[i], q = on[j]; if (p === y || q === y) continue; const e = k => cost(y, k) + (x && K[x] && x !== k && K[x].f === K[k].f ? 3.5 : 0), g = ((F[p] || 0) - (F[q] || 0)) * (e(p) - e(q)); if (g > 0) out.push([g, { t, a, i: p, j: q }]); } };
    if (kinds.adapt) for (const a of [...on, ' ']) { const F = {}; for (const k of on) F[k] = bi[a + k] || 0; swaps('adapt', a, a, F); }
    let o = out.splice(0).sort((p, q) => q[0] - p[0]).slice(0, 260);
    if (kinds.adapt2) { const ctx = {}; for (const [g, n] of tris) (ctx[g.slice(0, 2)] ??= {})[g[2]] = n; for (const xy in ctx) if (/[a-z ]/.test(xy[0]) && /[a-z]/.test(xy[1])) swaps('adapt2', xy, xy[1], ctx[xy], xy[0]); o = [...o, ...out.splice(0).sort((p, q) => q[0] - p[0]).slice(0, 170)]; }
    if (kinds.magic) for (const a of 'abcdefghijklmnopqrstuvwxyz ') { const m = on.filter(k => k !== a && /[a-z,]/.test(k)).map(k => [bi[a + k] || 0, { t: 'magic', a, w: k }]).filter(q => q[0] > (bi[a + a] || 0) * .8).sort((p, q) => q[0] - p[0]).slice(0, 5); o.push(...m); }
    if (kinds.words) o.push(...Object.entries(ph).sort((p, q) => q[1] - p[1]).slice(0, 110).map(([g, n]) => { const [a, w] = g.split('|'); return [n, { t: a.length === 1 ? 'magic' : 'magic2', a, w }]; }));
    return o.map(q => q[1]).filter(k => this.free(L.rules, k));
  }
  score(L) { return this.e.evaluate(L, this.raw).score; }
  prune(L, s) {      /* take out rules that no longer pay, worst first */
    for (;;) { let b = null; for (const k of this.removals(L.rules)) { const q = this.score({ ...L, rules: k.rules }); if (q > s + 1e-9 && (!b || q > b[0])) b = [q, k.rules]; } if (!b) return [L, s]; L = { ...L, rules: b[1] }; s = b[0]; }
  }
  removals(R) {
    const out = [], cut = (t, ks) => { const m = { ...R[t] }; for (const k of ks) delete m[k]; return { ...R, [t]: m }; };
    for (const t of ['magic', 'magic2', 'mswap', 'cswap', 'wpair']) for (const k in R[t] || {}) out.push({ t, k: [k], rules: cut(t, [k]) });
    for (const [t, n] of [['adapt', 1], ['adapt2', 2]]) for (const [cx, cy] of this.e.cycles(R[t] || {}, n)) { const ks = cy.map(x => cx + x); out.push({ t, k: ks, a: cx, cy, rules: cut(t, ks) }); }
    return out;
  }
  count(R) { return this.e.ruleCost(R)[1]; }
  rules(L, s, o) {
    for (let round = 0; round < 4 && this.count(L.rules) < o.max; round++) {
      this.e.setup(L); const c = this.candidates(L, o.kinds), got = []; let base = s, i = 0;
      for (const k of c) { if (this.over()) break; const q = this.score(this.add(L, k)); if (q > base + .02) got.push([q, k]); if (++i % 40 === 0) this.tell(L, s, `trying rules, ${i} of ${c.length}`); }
      if (!got.length) break; got.sort((p, q) => q[0] - p[0]); let n = 0;
      for (const [, k] of got.slice(0, 50)) { if (this.count(L.rules) >= o.max) break; if (!this.free(L.rules, k)) continue; const N = this.add(L, k), q = this.score(N); if (q > s + .02) { L = N; s = q; n++; this.tell(L, s, 'adding rules'); } }
      if (!n) break; [L, s] = this.prune(L, s);
      const M = this.e.climb(L, o.pins, 60, this.raw), q = this.score(M); if (q > s) { L = M; s = q; [L, s] = this.prune(L, s); }
      if (this.over()) break;
    }
    return [L, s];
  }
  over() { return performance.now() > this.end; }
  tell(L, s, what) { if (!this.best || s > this.best[1]) { this.best = [L, s]; } const t = performance.now(); if (t - (this.told || 0) > 120) { this.told = t; this.say({ part: 1 - Math.max(0, this.end - t) / this.span, what, L: this.best[0], s: this.best[1] }); } }
  run(o) {
    this.e.prices(o.tune, o.rest); this.raw = this.sample(o.text, 130000); this.stats(this.raw); this.span = o.seconds * 1000; this.end = performance.now() + this.span; this.best = null; const pool = [];
    const mine = o.from && { rows: o.from.rows, thumbs: o.from.thumbs, aside: o.from.aside, x: o.from.x, rules: o.from.rules }; const base = mine || this.locked(o), full = this.end;
    const put = (L, s) => { if (!pool.some(p => p[0].rows.join() === L.rows.join())) { pool.push([L, s]); pool.sort((p, q) => q[1] - p[1]); pool.length = Math.min(pool.length, 6); } };
    this.end = performance.now() + (o.max ? Math.min(this.span * .4, 5000 + this.span * .12) : this.span * .97); let n = 0;
    if (mine) { const L = this.e.climb(mine, o.pins, 200, this.raw); put(L, this.score(L)); const s0 = this.score(mine); put(mine, s0); this.tell(...pool[0], 'your layout'); }
    while (!this.over() || !n) {
      const S = !mine && (n < 6 || Math.random() < .25) ? this.shuffle(base, o.pins) : this.shuffle(pool[Math.random() * Math.min(pool.length, 4) | 0][0], o.pins, 2 + (Math.random() * 4 | 0));
      const L = this.e.climb(S, o.pins, 300, this.raw), s = this.score(L); put(L, s); n++; this.tell(...pool[0], `${n} layouts tried`);
    }
    this.end = full;
    if (o.max) { let i = 0; while (!this.over() && i < pool.length) { const [L, s] = this.rules(...pool[i], o); pool[i] = [L, s]; this.tell(L, s, 'adding rules'); i++; }
      pool.sort((p, q) => q[1] - p[1]);
      while (!this.over()) { const [L] = pool[Math.random() * 2 | 0] || pool[0]; let M = this.e.climb(this.shuffle(L, o.pins, 1 + (Math.random() * 3 | 0)), o.pins, 80, this.raw), s = this.score(M); [M, s] = this.prune(M, s); if (s > pool[0][1] - 4) [M, s] = this.rules(M, s, o); put(M, s); this.tell(M, s, 'polishing'); } }
    pool.sort((p, q) => q[1] - p[1]); return { L: pool[0][0], n };
  }
}
if (typeof module !== 'undefined') module.exports = { Generator, EMPTY };
else onmessage = async ({ data: m }) => {
  try { self.G ??= new Generator(await TroterEngine.load(m.wasm, m.data), q => postMessage({ id: self.id, ...q })); self.id = m.id; const r = self.G.run(m.o); postMessage({ id: m.id, done: true, ...r }); }
  catch (e) { postMessage({ id: m.id, error: String(e.message || e) }); }
};
