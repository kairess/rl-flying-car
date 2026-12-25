"""Real training numbers for the overlays -> edit/stats.json"""
import json, glob, os, hashlib, sys; import numpy as np; D = os.path.abspath(os.path.dirname(__file__) + '/../data') + '/'; seen = {}; sys.path.insert(0, D + '../src')
for f in sorted(glob.glob(D + '**/log.jsonl', recursive=True)):
    b = open(f).read(); h = hashlib.md5(b[:4000].encode()).hexdigest()
    if h not in seen: seen[h] = (os.path.basename(os.path.dirname(f)), [json.loads(x) for x in b.splitlines()])
R = dict(seen.values()); lev = lambda n: 'flip' if n.startswith('ram') and not n.endswith('ramp') else {'hover': 'hover', 'lazy': 'hover', 'wheelie': 'hover', 'noflip': 'flip'}.get(n.split('_')[-1], n.split('_')[-1]); order = ['hover', 'ramp', 'flip', 'gap', 'show', 'park', 'form']; C = {l: sum(x['crash'] for n, L in R.items() if lev(n) == l for x in L) * 512 for l in order}; G = {l: sum(len(L) for n, L in R.items() if lev(n) == l) for l in order}; before = {}; a = 0
for l in order: before['v5_' + l] = a; a += C[l]
G.update(lazy=len(R['blooper_lazy']), wheelie=len(R['blooper_wheelie'])); main = [n for n in R if n.startswith('v5_')]; import levels as LV
S = dict(before=before, cum={n: np.cumsum([x['crash'] for x in R[n]]).round(3).tolist() for n in main}, succ={n: [x['success'] for x in R[n]] for n in main}, gens=G, ram=before['v5_flip'] + (sum(x['crash'] for x in R['v5_flip'][:55]) + sum(x['crash'] for x in R['ramb55'][:180])) * 512, total=dict(crashes=round(a), flights=sum(len(L) for L in R.values()) * 512, gens=sum(len(L) for L in R.values()), days=sum(x['life'] for L in R.values() for x in L) * 512 / 86400), slot=dict(cx=-.328, x0=-2.75, x1=2.75), hole=0)
json.dump(S, open(D + '../edit/stats.json', 'w')); print(S['total'], G, before)
