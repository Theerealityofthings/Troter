/* Troter's scorer in a browser. The work is done by troter.wasm (the same C code as scorer/troter.c); this file gets things ready for it,
   as troter.py does in Python. test.mjs checks that both give the same scores. */
(function (root) {
'use strict';
const CTX = { magic: 1, magic2: 2, adapt: 2, adapt2: 3 };
class Engine {
  static async load(bytes, data) {
    const mod = await WebAssembly.compile(bytes), stub = {};
    for (const i of WebAssembly.Module.imports(mod)) (stub[i.module] ??= {})[i.name] = () => 0;
    const inst = await WebAssembly.instantiate(mod, stub); inst.exports._initialize?.();
    return new Engine(inst.exports, data);
  }
  constructor(w, data) {
    this.w = w; this.d = data; this.code = Object.fromEntries(data.chars.map((c, i) => [c, i])); this.code['\0'] = 0;
    this.K = { SHIFT: this.code['^'], ENTER: this.code['$'], MAGIC: this.code['@'], SPACE: this.code[' '], XA: this.code['`'], XB: this.code['_'] };
    this.prices(); this.boardKey = '';
  }
  box(at = 0, n = 200) { return new Float64Array(this.w.memory.buffer, this.w.box_() + 8 * at, n); }
  put(a) { this.box().set(a); }
  /* tune: {group: multiplier}; rest: fingers that should do less (0-9) */
  prices(tune = {}, rest = []) {
    const P = this.P = structuredClone(this.d.prices), w = this.w; this.boardKey = '';
    const m = g => tune[g] ?? 1, rolls = m('Rolls');
    for (const l of P.lines) {
      const k = l.group === 'Rolls' && l.id === 'rollpay' ? 1 : m(l.group); l.points *= k; l.steps = l.steps.map((v, i) => i % 2 ? v * k : v);
      const f = l.id.startsWith('afu-') ? { LP: 0, LR: 1, LM: 2, LI: 3, RI: 6, RM: 7, RR: 8, RP: 9 }[l.id.slice(4)] : -1;
      if (rest.includes(f)) { l.points = -2.5; l.steps = l.steps.map((v, i) => i % 2 ? v - 2.5 : v); }
    }
    P.roll = P.roll.map(r => r.map(v => v > 0 ? v * rolls : v)); P.rules.each *= m('Rules'); P.rules.again *= m('Rules'); P.rules.two_ways = (P.rules.two_ways || 0) * m('Rules');
    w.prices_new();
    for (const l of P.lines) { const nb = 1 + l.steps.length / 2, a = Array(8).fill(0); a[0] = l.points; l.steps.forEach((v, i) => { a[i % 2 ? 1 + (i >> 1) : 4 + (i >> 1)] = v; }); this.put(a); w.price_line(l.kind, l.what, nb); }
    this.put(P.first); w.price_first(); this.put([...P.roll.flat(), ...P.tothumb, ...P.fromthumb, ...P.scissorw.flat(2)]); w.price_tables();
  }
  clean(t) {
    for (const p of ['<a?:\\w+:\\d*>?', '(?:https?://|www\\.)\\S+', '(?<!\\w)[:;]-?[()DPp/\\\\|](?!\\w)']) t = t.replace(new RegExp(' ?(?:' + p + ') ?', 'g'), ' ');
    return t.replace(/[@#<>|&{}[\]]/g, ' ').replace(/[\^$`_%]/g, '').replace(/[’‘´«»]/g, "'").replace(/[“”]/g, '"').replace(/[‐–—]/g, '-').replace(/…/g, '...').replace(/÷/g, '/').replace(/\r/g, '').replace(/  +/g, ' ');
  }
  codes(t) { const c = this.code, u = new Uint8Array(t.length); for (let i = 0; i < t.length; i++) { const x = t[i]; u[i] = x >= 'A' && x <= 'Z' ? c[x.toLowerCase()] | 128 : c[x] ?? 0; } return u; }
  text(t) { this.T = this.now = this.codes(this.clean(t)); }      /* now: the text being scored, for what a rule costs */
  use(u) { const p = this.w.text_room(u.length); new Uint8Array(this.w.memory.buffer, p, u.length).set(u); }
  /* ---- the board and the rules */
  setup(L) {
    const { w, d, code } = this, b = d.board, toks = L.rows.map(r => r.split(' ')), th = L.thumbs, one = k => k === 'space' ? ' ' : k, S = t => d.share[t] ?? .03;
    const slots = [], keys = {}; toks.forEach((r, i) => r.forEach((t, c) => { if (t !== 'skip') { slots.push(t); keys[t] = { f: +b.fingermap[i].split(' ')[c], x: b.physical[i][c][0], y: b.physical[i][c][1], r: i, c }; } }));
    th.forEach(r => r.forEach(t => { if (t !== 'skip') slots.push(one(t)); }));
    if (new Set(slots).size !== slots.length) throw Error('the same character is on two keys');
    const key = JSON.stringify([toks.map(r => r.map(t => t === 'skip')), th.map(r => r.map(t => t === 'skip' ? null : S(t)))]);
    if (key !== this.boardKey) {
      const sum = h => th[h].reduce((s, t) => s + (t === 'skip' ? 0 : S(t)), 0); this.put([...b.fingerDriftMM, sum(0), sum(1)]); w.board_new(b.scissorRowPitch || 0, b.fingerDriftMM?.length === 4 ? 1 : 0);
      toks.forEach((r, i) => { const am = b.altFingermap[i].split(' '), fm = b.fingermap[i].split(' '); r.forEach((t, c) => { if (t === 'skip') return; const a = am[c] === '-' ? [] : am[c].split('+').map(q => q.split('@').map(Number)); const v = Array(8).fill(0); a.forEach(([f, mm], q) => { v[q] = f; v[4 + q] = mm; }); this.put(v); w.board_key(...b.physical[i][c], i, c, +fm[c], a.length); }); });
      th.forEach((r, h) => { const ph = b.thumbPhysical[h]; r.forEach((t, c) => { if (t === 'skip') return; w.board_key(...ph[c], 3, c + h * th[0].length, 4 + h, 0); w.board_rest(...ph[ph.length >> 1]); }); });
      w.board_done(); this.boardKey = key;
    }
    const M = this.w.memory.buffer, at = new Int32Array(M, w.at_(), 64).fill(-1), fin = new Int32Array(M, w.fin_(), 64).fill(-1); slots.forEach((c, i) => { at[code[c]] = i; }); for (const k in keys) fin[code[k]] = keys[k].f;
    /* rules */
    const R = L.rules || {}, c = code, K = this.K; w.rules_new();
    for (const x of "abcdefghijklmnopqrstuvwxyz .,\"-?'^$@") w.r_kind(c[x], /[a-z.,' -]/.test(x) ? 1 : 0, 1, ".,'-".includes(x) ? 1 : 0);
    for (const [s, k] of Object.entries(R.shiftp || {})) if (keys[k] && !keys[s]) { const cap = s >= 'A' && s <= 'Z'; w.r_shift(c[cap ? s.toLowerCase() : s], c[k], cap ? 1 : 0); }
    for (const [a, q] of Object.entries(R.magic || {})) [...q].forEach((x, i) => w.r_magic(c[a], -1, i, c[x]));
    for (const [a, q] of Object.entries(R.magic2 || {})) [...q].forEach((x, i) => w.r_magic(c[a[0]], c[a[1]], i, c[x]));
    for (const [a, k] of Object.entries(R.adapt || {})) w.r_swap(c[a[0]], c[a[1]], c[k]);
    for (const [a, k] of Object.entries(this.swaps2(R))) w.r_swap2(c[a[0]], c[a[1]], c[a[2]], c[k]);
    for (const [a, [m, x]] of Object.entries(R.mswap || {})) w.r_mswap(c[a], c[m], c[x]);
    for (const [q, k] of Object.entries(R.wpair || {})) { const t = q.slice(1) + ' '; w.r_pair(c[q[0]], c[k], t.length); [...t].forEach((x, i) => w.r_pairletter(i, c[x])); }
    const cs = Object.entries(R.cswap || {}), as = L.aside; for (const k in keys) w.h_key(c[k], keys[k].f, +(keys[k].f > 4), keys[k].x, 1);
    for (const [k, f, h] of [[K.SHIFT, 20, as], [K.MAGIC, 20, as], [K.XA, 20, as], [K.ENTER, 21, 1 - as], [K.SPACE, 21, 1 - as], [K.XB, 21, 1 - as]]) w.h_key(k, f, h, 0, 0);
    for (const [a, q] of cs) w.h_pair(c[a], c[q]);
    this.hands = cs.length ? 1 : 0; this.keys = keys; this.L = L; return slots;
  }
  cycles(m, n) {
    const out = [], seen = new Set();
    for (const k of Object.keys(m)) { if (seen.has(k)) continue; const cx = k.slice(0, n), cy = [k[n]]; seen.add(k); let t; while ((t = m[cx + cy.at(-1)]) !== undefined && !cy.includes(t)) { cy.push(t); seen.add(cx + t); } const i = cy.indexOf([...cy].sort()[0]); out.push([cx, [...cy.slice(i), ...cy.slice(0, i)]]); }
    return out;
  }
  swaps2(R) {      /* a swap after two letters turns off the one-letter swaps that move the same keys */
    const a2 = { ...R.adapt2 }, by = {}, ctx = {}; for (const [y, cy] of this.cycles(R.adapt || {}, 1)) (by[y] ??= []).push(cy);
    for (const k of Object.keys(a2)) (ctx[k.slice(0, 2)] ??= new Set()).add(k[2]);
    for (const xy in ctx) for (const cy of by[xy[1]] || []) if (cy.some(t => ctx[xy].has(t))) for (const t of cy) if (!ctx[xy].has(t)) a2[xy + t] = t;
    return a2;
  }
  /* how often a run of letters comes up in 10,000 characters of the text, capitals counted as small letters */
  per10k(q) {
    if (this.Fof !== this.now) { this.Fof = this.now; this.F = Array.from(this.now, i => String.fromCharCode(i & 128 && (i & 63) >= 1 && (i & 63) <= 26 ? i & 63 : i)).join(''); this.seen = {}; }
    if (this.seen[q] === undefined) { const b = [...q].map(c => String.fromCharCode(this.code[c])).join(''); let n = 0, i = this.F.indexOf(b); while (i >= 0) { n++; i = this.F.indexOf(b, i + b.length); } this.seen[q] = 1e4 * n / Math.max(this.F.length, 1); }
    return this.seen[q];
  }
  /* every rule with how hard it is to live with, as rule_weights in troter.py: [the keys that trade, or null, times the price] */
  ruleWeights(R) {
    const P = this.P.rules, o = [], one = Object.entries;
    const times = (sides, rot, two) => {
      const f = sides.map(q => this.per10k(q)), hi = Math.max(...f), lo = f.length > 1 ? Math.min(...f) : null; let m = 1;
      if (hi < (P.seldom_below ?? 0)) m *= P.seldom_times ?? 1;
      if (lo !== null && (P.trap_from ?? 1) <= lo && lo <= (P.trap_to ?? 0)) m *= P.trap_times ?? 1;
      return m * (rot ? P.rotation_times ?? 1 : 1) * (two ? P.two_letters_times ?? 1 : 1);
    };
    for (const [x, c] of this.cycles(R.adapt || {}, 1)) o.push([[...c].sort().join(''), times(c.map(t => x + t), c.length > 2)]);
    for (const [x, c] of this.cycles(R.adapt2 || {}, 2)) o.push([[...c].sort().join(''), times(c.map(t => x + t), c.length > 2, true)]);
    for (const [a, b] of one(R.magic || {})) o.push([null, times(a === ' ' ? [a + b] : [a + b, a + a])]);
    for (const [a, b] of one(R.magic2 || {})) o.push([null, times([a + b], false, true)]);
    for (const [a, v] of one(R.mswap || {})) o.push([null, times([a + v[0], a + a])]);
    for (const [a, b] of one(R.cswap || {})) o.push([null, times([a, b])]);
    for (const w in R.wpair || {}) o.push([null, 1]);
    for (const c in R.shiftp || {}) if (c >= 'A' && c <= 'Z') o.push([null, 1]);
    return o;
  }
  /* of the same swap after several letters, the easiest one is the full rule and the others cost less */
  ruleCost(R) {
    const W = this.ruleWeights(R).map((w, i) => [...w, i]).sort((a, b) => a[1] - b[1] || a[2] - b[2]), had = new Set(); let s = 0;
    for (const [k, m] of W) { s += (k && had.has(k) ? this.P.rules.again : this.P.rules.each) * m; if (k) had.add(k); }
    return [s, W.length];
  }
  /* the words that come with and without a capital, for twoWays */
  words() {
    if (this.Wof === this.now) return this.W; this.Wof = this.now; const n = new Map(), T = this.now, sp = this.K.SPACE, nl = this.code['\n'], low = c => c >= 1 && c <= 26;
    for (let i = 1; i < T.length; i++) { if (T[i - 1] !== sp && T[i - 1] !== nl || !low(T[i] & 127)) continue; let j = i + 1; while (j < T.length && low(T[j])) j++; if (j - i > 1) { const w = String.fromCharCode(...T.subarray(i, j)); n.set(w, (n.get(w) || 0) + 1); } }
    let all = 0; const F = []; for (const [w, c] of n) { all += c; const f = w.charCodeAt(0); if (f >= 128) { const q = String.fromCharCode(f & 63) + w.slice(1); if (n.has(q)) F.push([Math.min(c, n.get(q)), q, w]); } }
    F.sort((a, b) => b[0] - a[0] || (a[1] < b[1] ? 1 : a[1] > b[1] ? -1 : 0) || (a[2] < b[2] ? 1 : -1)); F.length = Math.min(F.length, 400);
    const S = String.fromCharCode(sp), join = k => Uint8Array.from(S + F.map(q => q[k]).join(S) + S, c => c.charCodeAt(0)); return this.W = [join(1), join(2), [0, ...F.map(q => q[0]), 0], F.length ? all : 0];
  }
  /* how many words, in %, are typed in another way with a capital than without one (after setup) */
  twoWays() {
    const W = this.words(); if (!W[3]) return 0;
    const [a, b] = W.slice(0, 2).map(u => { this.use(u); const n = this.w.run_type(this.hands), S = String.fromCharCode(this.K.SHIFT); return String.fromCharCode(...new Uint8Array(this.w.memory.buffer, this.w.out_(), n)).replaceAll(S, '').split(String.fromCharCode(this.K.SPACE)); });
    return a.length === b.length ? 100 * W[2].reduce((s, c, i) => s + (a[i] !== b[i] ? c : 0), 0) / W[3] : 0;
  }
  /* ---- the score */
  evaluate(L, text = this.T) {
    const w = this.w, P = this.P, t = P.text, R = L.rules || {}, K = this.K; this.now = text; this.setup(L); const tw = P.rules.two_ways ? this.twoWays() : 0; this.use(text); const n = w.run_type(this.hands); w.run_count(n);
    const [, sv, presses, ns, f0, f1, f2, f3] = this.box(0, 8), per = w.run_score(), val = this.box(16, P.lines.length).slice(), mono = (...k) => k.reduce((s, x) => s + w.run_mono(x), 0), xt = L.x && L.x !== '@' ? [this.code[L.x]] : [];
    const tot = Math.max(presses + sv, 1), a = 100 * (mono(K.SHIFT, K.MAGIC, K.XA, ...xt) + ns) / tot, b = 100 * mono(K.SPACE, K.ENTER, K.XB) / tot, saved = 100 * (1 - presses / tot), [rc, nr] = this.ruleCost(R);
    const ex = { 'Rolls': t.fourth_step_of_a_run * f1 + t.later_steps_of_a_run * f2 + t.roll_after_same_finger * f3, 'One key between': t.same_finger_two_between * f0, 'Saved presses': t.saved_press * saved,
      'Thumbs': t.thumb_overwork * (Math.max(0, a - t.magic_thumb_free) + Math.max(0, a + b - t.both_thumbs_free)) + t.shift_symbol * 100 * ns / Math.max(presses, 1),
      'Rules': rc + (P.rules.two_ways || 0) * tw + P.rules.word_pair_on_one_finger * Object.entries(R.wpair || {}).filter(([q, k]) => this.keys[k] && this.keys[q[0]] && this.keys[k].f === this.keys[q[0]].f).length };
    const by = {}, me = {}; P.lines.forEach((l, i) => { me[l.id] = val[i]; if (l.group) by[l.group] = (by[l.group] || 0) + price(l, val[i]); }); let s = per; for (const k in ex) { by[k] = (by[k] || 0) + ex[k]; s += ex[k]; }
    return { score: s, groups: by, measures: me, saved, rules: nr, twoways: tw, presses, chars: tot };
  }
  /* how often each key is pressed, % of all presses (after evaluate) */
  usage() { const u = {}, all = this.d.chars.reduce((s, c, i) => s + this.w.run_mono(i), 0) || 1; this.d.chars.forEach((c, i) => { const v = this.w.run_mono(i); if (v) u[c] = 100 * v / all; }); return u; }
  /* which finger presses each key: {key: {finger: share of its presses, 0 to 1}}. Now and then a neighbouring finger or a thumb takes a key, to avoid
     the same finger twice; web.c picks the fingers for the whole text at once */
  fingers(L, text = this.T) {
    const w = this.w; this.setup(L); this.use(text); w.run_fingers(w.run_type(this.hands)); const a = new Int32Array(w.memory.buffer, w.who_(), 640), o = {};
    for (const k in this.keys) { const s = a.subarray(10 * this.code[k], 10 * this.code[k] + 10), n = s.reduce((x, y) => x + y, 0); if (n) { o[k] = {}; s.forEach((v, f) => { if (v) o[k][f] = v / n; }); } }
    return o;
  }
  /* the keys pressed for a short text: [{key, shift, finger}] */
  type(L, t) { this.setup(L); const u = this.codes(this.clean(t)); this.use(u); const n = this.w.run_type(this.hands); this.w.run_fingers(n); const M = this.w.memory.buffer, o = new Uint8Array(M, this.w.out_(), n), p = new Uint8Array(M, this.w.pf_(), n), h = new Uint8Array(M, this.w.held_(), n); return Array.from(o, (c, i) => ({ key: this.d.chars[c & 63], pair: !!(c & 64), shift: h[i], finger: p[i] })); }
  /* trade keys until no trade helps. pins: characters that stay */
  climb(L, pins = '', maxit = 400, text = this.T) {
    const w = this.w; const slots = this.setup(L); this.use(text); w.run_count(w.run_type(this.hands)); const mv = Object.keys(this.keys).filter(k => !pins.includes(k) && w.run_mono(this.code[k])).map(k => this.code[k]);
    new Int32Array(w.memory.buffer, w.mv_(), 64).set(mv); const it = w.run_climb(mv.length, maxit), at = new Int32Array(w.memory.buffer, w.at_(), 64), to = {}; for (const k in this.keys) to[at[this.code[k]]] = k;
    let i = 0; return { ...L, rows: L.rows.map(r => r.split(' ').map(t => t === 'skip' ? t : to[i++]).join(' ')), trades: it };
  }
}
function price(l, v) { let s = 0, lo = 0; const m = [l.points, ...l.steps.filter((_, i) => i % 2)], b = [...l.steps.filter((_, i) => !(i % 2)), Infinity]; for (let i = 0; i < m.length; i++) { if (v <= lo) break; s += m[i] * (Math.min(v, b[i]) - lo); lo = b[i]; } return s; }
root.TroterEngine = Engine; if (typeof module !== 'undefined') module.exports = Engine;
})(typeof globalThis !== 'undefined' ? globalThis : self);
