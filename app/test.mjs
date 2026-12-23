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
process.exit(bad ? 1 : 0);
