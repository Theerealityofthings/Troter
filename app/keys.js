/* A layout as a working keyboard: give it key presses and it gives back text, by the layout's rules alone.
   test.mjs feeds it every press the scorer makes for the whole built-in text, and the same text has to come out. */
(function (root) {
'use strict';
const RULE = /^[a-z.,' -]$/, SYM = ".,'-", REP = 'Magic repeats';
class Keys {
  constructor(L, board, Engine = root.TroterEngine) {
    const R = this.R = L.rules || {}, help = Engine.prototype; this.L = L; this.keys = {}; this.x = L.x && L.x !== '@' ? L.x : null;
    L.rows.forEach((r, i) => r.split(' ').forEach((k, c) => { if (k !== 'skip') this.keys[k] = { f: +board.fingermap[i].split(' ')[c], r: i, c, x: board.physical[i][c][0], y: board.physical[i][c][1] }; }));
    this.thumbs = {}; L.thumbs.forEach((r, h) => r.forEach((k, c) => { if (k !== 'skip') this.thumbs[k === 'space' ? ' ' : k] = { f: 4 + h, r: 3, c, x: board.thumbPhysical[h][c][0], y: board.thumbPhysical[h][c][1] }; }));
    const as = L.aside; this.hand = { '^': as, '@': as, $: 1 - as, ' ': 1 - as }; for (const k in this.keys) this.hand[k] = +(this.keys[k].f > 4);
    this.ad = {}; for (const [a, k] of Object.entries(R.adapt || {})) this.ad[a[0] + k] = a[1];                       /* after a[0], key k types a[1] */
    this.a2 = {}; for (const [a, k] of Object.entries(help.swaps2.call(Object.create(help), R))) this.a2[a.slice(0, 2) + k] = a[2];
    this.sym = {}; for (const [s, k] of Object.entries(R.shiftp || {})) if (this.keys[k] && !this.keys[s]) this.sym[k] = s;
    this.pair = {}; for (const [a, b] of Object.entries(R.cswap || {})) if (this.keys[a] && this.keys[b] && this.hand[a] !== this.hand[b]) { this.pair[a] = [b, this.hand[a]]; this.pair[b] = [a, this.hand[a]]; }
    this.all = [...Object.keys(this.keys), ...Object.keys(this.thumbs).filter(k => k !== '^' && k !== '$')];
  }
  start() { return { p1: ' ', p2: '', mg: false, last: null }; }      /* the last two letters, whether Magic typed the last one, and the hand that pressed last */
  /* one press: [what it types, the state after it, the rule that did it] */
  press(s, k, shift = false) {
    const R = this.R, { p1, p2, mg } = s; let last = s.last, rule = null; const kh = this.hand[k];
    if (k === '^') return ['', { ...s, last: kh }, null];
    if (k === '$') return ['\n', { p1: ' ', p2: p1, mg: false, last: kh }, null];
    if (this.pair[k] && last === this.pair[k][1]) { k = this.pair[k][0]; rule = 'hand ' + [k, this.pair[k][0]].sort().join(' '); }
    if (kh !== undefined) last = kh;
    const go = (c, out = c, m = false) => [out, { p1: c.length > 1 ? c.at(-1) : c, p2: c.length > 1 ? c.at(-2) : p1, mg: m, last }, rule];
    if (shift && this.sym[k]) { const c = this.sym[k], cap = c !== c.toLowerCase(); if (cap) rule = 'shift ' + c; return go(cap ? c.toLowerCase() : '\x01', c); }
    const act = RULE.test(p1) && !mg, ms = act && R.mswap?.[p1], both = c => shift && (SYM.includes(k) || SYM.includes(c)); let c = k, m = false, t;
    if (k === '@') {
      m = true;
      if (act && R.magic2?.[p2 + p1]) { c = R.magic2[p2 + p1]; rule = 'magic2 ' + p2 + p1; }
      else if (ms) { c = ms[0]; rule = 'mswap ' + p1; }
      else if (act && R.magic?.[p1]) { c = R.magic[p1]; rule = 'magic ' + p1; }
      else { c = p1; rule = REP; }
    }
    else if (act && (t = this.a2[p2 + p1 + k]) !== undefined) { if (!both(t) && t !== k) { c = t; rule = 'adapt2 ' + p2 + p1 + ' ' + [k, t].sort().join(''); } }
    else if (ms && !shift && k === ms[1]) { c = p1; rule = 'mswap ' + p1; }
    else if (ms && !shift && k === ms[0]) { c = ms[1]; rule = 'mswap ' + p1; }
    else if (act && (t = this.ad[p1 + k]) !== undefined && !both(t)) { c = t; rule = 'adapt ' + p1 + ' ' + this.cycle(p1, k); }
    if (c.length > 1) return go(c);
    const [o, n, r] = go(c, shift && /[a-z]/.test(c) ? c.toUpperCase() : c); n.mg = m; return [o, n, r];
  }
  cycle(p, k) { const s = [k]; let t = k; while ((t = this.ad[p + t]) !== undefined && !s.includes(t)) s.push(t); return s.sort().join(''); }
  /* the press that types the start of this text: {k, shift, out, next, rule}, or null if the layout has no key for it */
  find(s, text) {
    const up = this.press(s, '^')[1]; let plain = null;
    for (const shift of [false, true]) for (const k of ['@', ...this.all]) {
      if (k === '@' && (shift || !this.thumbs['@'])) continue;
      const [out, next, rule] = this.press(shift ? up : s, k, shift); if (!out || !text.startsWith(out)) continue;
      const q = { k, shift, out, next, rule }; if (k === '@') return q; plain ??= q;
    }
    return plain;
  }
  /* every rule in words, by the name press() gives it */
  names() {
    const R = this.R, N = c => ({ ' ': 'Space', ',': 'comma', '.': 'period', "'": 'apostrophe', '-': 'hyphen' })[c] || c.toUpperCase(), join = a => a.length > 2 ? a.slice(0, -1).join(', ') + ' and ' + a.at(-1) : a.join(' and '), after = p => 'After ' + [...p].map(N).join(' '), o = { [REP]: 'Magic repeats the last letter' };
    for (const [a, w] of Object.entries(R.magic || {})) o['magic ' + a] = `${after(a)}, Magic types ${[...w].map(N).join('')}`;
    for (const [a, w] of Object.entries(R.magic2 || {})) o['magic2 ' + a] = `${after(a)}, Magic types ${[...w].map(N).join('')}`;
    for (const a in this.ad) { const c = this.cycle(a[0], a[1]); o[`adapt ${a[0]} ${c}`] = after(a[0]) + ', ' + (c.length > 2 ? [...c].map(k => `key ${N(k)} types ${N(this.ad[a[0] + k])}`).join(', ') : join([...c].map(N)) + ' trade'); }
    for (const a in this.a2) { const t = this.a2[a]; if (t !== a[2]) o[`adapt2 ${a.slice(0, 2)} ${[a[2], t].sort().join('')}`] = `${after(a.slice(0, 2))}, ${join([a[2], t].sort().map(N))} trade`; }
    for (const [a, [m, x]] of Object.entries(R.mswap || {})) o['mswap ' + a] = `${after(a)}, Magic types ${N(m)} and ${N(x)} repeats`;
    for (const [a, b] of Object.entries(R.cswap || {})) o['hand ' + [a, b].sort().join(' ')] = `${join([a, b].map(N))} trade, by the hand that pressed last`;
    for (const c in R.shiftp || {}) if (c !== c.toLowerCase()) o['shift ' + c] = `Shift and ${N(R.shiftp[c])} type capital ${c}`;
    return o;
  }
}
root.TroterKeys = Keys; if (typeof module !== 'undefined') module.exports = Keys;
})(typeof globalThis !== 'undefined' ? globalThis : self);
