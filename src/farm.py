"""farm.py QUALITY [workers=3] [chunk=120] [step=1] [only=a,b] [spp=] [out=]: renders every frame of the film, resumable (existing frames are kept)"""
import sys, json, os, subprocess, time, threading, queue
R = os.path.abspath(os.path.dirname(__file__) + '/..'); q = sys.argv[1]; o = dict(a.split('=') for a in sys.argv[2:]); D = json.load(open(R + '/edit/durs.json')); only = o['only'].split(',') if 'only' in o else list(D); only = [n for n in only if n not in ('c3c', 'c3w')]; ch = int(o.get('chunk', 120)); st = int(o.get('step', 1)); OUT = o.get('out', f'{R}/out/{q}')
extra = {'c3': ['c3', 'c3c', 'c3w']}; Q = queue.Queue(); tot = 0
for n in only:
    for m in extra.get(n, [n]):
        N = max(1, round(D[n] * 30)); os.makedirs(f'{OUT}/{m}', exist_ok=True); have = {f for f in os.listdir(f'{OUT}/{m}') if f.endswith('.png')}
        for a in range(0, N, ch):
            b = min(N, a + ch); miss = sum(f'{f:04d}.png' not in have for f in range(a, b, st))
            if miss: Q.put((m, a, b)); tot += miss
t0 = time.time(); done = [0]; print('to render', tot, 'frames in', Q.qsize(), 'jobs', flush=True)
def work(k):
    while True:
        try: n, a, b = Q.get_nowait()
        except queue.Empty: return
        for attempt in range(2):
            t = time.time(); r = subprocess.run([R + '/.venv/bin/python', R + '/blender/shots.py', q, n, f'a={a}', f'b={b}', f'step={st}', f'out={OUT}'] + ([f'spp={o["spp"]}'] if 'spp' in o else []), capture_output=True, text=True); L = [l for l in r.stdout.split('\n') if l.startswith(('DONE', 'ERROR'))]; miss = sum(not os.path.exists(f'{OUT}/{n}/{f:04d}.png') for f in range(a, b, st))
            if not miss: break
            print('RETRY', n, a, b, 'missing', miss, (r.stdout + r.stderr)[-500:], flush=True)
        done[0] += len(range(a, b, st)); el = time.time() - t0; print(f'{el/60:6.1f}m {done[0]}/{tot} eta {el / done[0] * (tot - done[0]) / 60:.0f}m  {n} {a}-{b} {time.time() - t:.0f}s {L[-1][-20:] if L else ""}', flush=True)
W = [threading.Thread(target=work, args=(k,)) for k in range(int(o.get('workers', 3)))]; [w.start() for w in W]; [w.join() for w in W]; print('ALL DONE', f'{(time.time() - t0) / 60:.1f}m', flush=True)
