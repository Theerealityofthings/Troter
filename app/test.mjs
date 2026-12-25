/* Checks that the page scores layouts exactly as scorer/troter.py does:   node app/test.mjs */
import { readFileSync } from 'fs'; import { execFileSync } from 'child_process'; import { fileURLToPath } from 'url'; import { createRequire } from 'module';
const H = fileURLToPath(new URL('.', import.meta.url)), E = createRequire(import.meta.url)('./engine.js'), data = JSON.parse(readFileSync(H + 'data.json')), e = await E.load(readFileSync(H + 'troter.wasm'), data); e.text(readFileSync(H + 'english.txt', 'utf8'));
const py = JSON.parse(execFileSync('python3', ['-c', `
import json,sys; sys.path.insert(0,'${H}../scorer'); import troter
d=json.load(open('${H}data.json')); s=troter.Scorer('${H}english.txt'); o=[]
for L in d['layouts']:
    th=dict(aside=L['aside'],m=['',''],mode='own',x=L['x']); ru=troter.from_json(L['rules']); r=s.evaluate(d['board'],L['rows'],ru,L['thumbs'],th); o.append([r['score'],r['measures'],s.climb(d['board'],L['rows'],ru,L['thumbs'],th)])
print(json.dumps(o))`], { maxBuffer: 1e8 })); let bad = 0;
data.layouts.forEach((L, i) => { const t = performance.now(), r = e.evaluate(L), ms = performance.now() - t, c = e.climb(L), worst = Math.max(...Object.keys(r.measures).map(k => Math.abs(r.measures[k] - py[i][1][k]))), ok = Math.abs(r.score - py[i][0]) < 1e-6 && worst < 1e-6 && c.rows.join('|') === py[i][2].map(q => q).join('|'); bad += !ok;
  console.log(ok ? 'ok  ' : 'BAD ', L.name.padEnd(18), r.score.toFixed(3), py[i][0].toFixed(3), 'largest difference in a measure', worst.toExponential(1), ms.toFixed(0) + ' ms', c.rows.join('|') === py[i][2].join('|') ? '' : 'climb differs'); });
/* keys.js: feed it every press the scorer makes for the whole text, and the text has to come out again; then type the text by its own hints */
globalThis.TroterEngine = E; const K = createRequire(import.meta.url)('./keys.js'), T = e.clean(readFileSync(H + 'english.txt', 'utf8'));
for (const L0 of data.layouts) {
  if (!L0.thumbs.flat().includes('@')) continue; const L = { ...L0, rules: { ...L0.rules, wpair: {} } }, k = new K(L, data.board); let s = { ...k.start(), p1: '' }, o = '', wrong = 0;
  for (const p of e.type(L, T)) { const [out, next] = k.press(s, p.key === '\n' ? '$' : p.key, !!p.shift && p.key !== '^'); o += out; s = next; }
  for (let i = 0; i < T.length; i++) wrong += T[i] !== o[i] && T[i].toLowerCase() in e.code; wrong += Math.abs(T.length - o.length);
  s = k.start(); const t = T.slice(0, 40000).replace(/\s+/g, ' ').replace(/[;()]/g, ''); for (let i = 0; i < t.length;) { const q = k.find(s, t.slice(i, i + 12)); if (!q) { wrong++; i++; continue; } i += q.out.length; s = q.next; }
  bad += !!wrong; console.log(wrong ? 'BAD ' : 'ok  ', L.name.padEnd(18), 'typed the book back, wrong characters:', wrong);
}
process.exit(bad ? 1 : 0);
