#!/usr/bin/env python3
"""Builds the page's parts from the rest of the repository:   python3 app/build.py
  troter.wasm    troter.c for browsers (needs zig: pip install ziglang)
  data.json      the price list, the board and the layouts the page starts with
  english.txt    only if you give it a text:  python3 app/build.py my_text.txt
Run it again after changing scorer/prices.toml, scorer/troter.c or layouts/."""
import json, os, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, '..'); sys.path.insert(0, os.path.join(R, 'scorer'))
import troter
E = [l.split('(')[0].split()[-1].lstrip('*') for l in open(os.path.join(H, 'web.c')).read().split('static B *raw')[1].replace('; }  ', '; }\n').split('\n') if '(' in l and l[:1] in 'vdiBl' and not l.startswith('static')]
subprocess.run([sys.executable, '-m', 'ziglang', 'cc', '-target', 'wasm32-wasi', '-mexec-model=reactor', '-O3', '-msimd128', '-s', '-o', os.path.join(H, 'troter.wasm'), os.path.join(H, 'web.c'), '-Wl,--stack,1048576', *[f'-Wl,--export={e}' for e in E]], check=True)
p = troter.PriceList(); c = p.c; first = 'base pair cover stacked skip skipcover skipstacked scissor skipscissor stretch skipstretch full skipfull thumbpair redirect weak third skipnear'.split()
prices = dict(version=p.version, text=p.text, rules=p.rules, first=[getattr(c, k) for k in first], roll=[list(r) for r in c.roll], tothumb=list(c.tothumb), fromthumb=list(c.fromthumb), scissorw=[[list(x) for x in y] for y in c.scissorw],
              lines=[dict(id=q['id'], kind=l.kind, what=l.what, points=q['points'], steps=q.get('steps', []), group=q.get('group')) for q, l in zip(p.lines, c.l)])
L = json.load(open(os.path.join(H, 'layouts.json')))
json.dump(dict(chars=troter.CH, share=troter.SHARE, prices=prices, board=json.load(open(os.path.join(R, 'scorer', 'boards', 'tetra.json'))), layouts=L), open(os.path.join(H, 'data.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
if len(sys.argv) > 1: open(os.path.join(H, 'english.txt'), 'w').write(troter.clean(open(sys.argv[1], encoding='utf8', errors='ignore').read()))
print('built', {f: os.path.getsize(os.path.join(H, f)) for f in ('troter.wasm', 'data.json', 'english.txt') if os.path.exists(os.path.join(H, f))})
