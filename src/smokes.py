"""Bake the hero smoke: smokes.py [names]. 30 Hz of flight time unless stated."""
import sys, numpy as np, os, shutil, subprocess; from fluid import bake
D = '../data/'; fl = lambda n: np.load(f'{D}fl/{n}.npz')
def job(name, rec, origin, dims, h, hz=60, t0=0, t1=None, cars=(0,), **k):
    z = fl(rec); H = int(z['hz']); st = H // hz; R = z['rec'][::st][int(t0 * hz):int(t1 * hz) if t1 else None][:, list(cars)]; out = f'{D}smoke/{name}'; shutil.rmtree(out, ignore_errors=True); os.makedirs(out); S, t = bake(R, hz, origin, dims, h, out, stride=k.pop('stride', 2), **k); print(name, S.n, len(R), 'frames', round(t, 1), 's max', float(S.d.max()), flush=True)
    n = 6; ps = [subprocess.Popen(['../.venv/bin/python', '../blender/to_vdb.py', out, str(i), str(n)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for i in range(n)]; [p.wait() for p in ps]; [os.remove(f'{out}/{f}') for f in os.listdir(out) if f.endswith('.npz')]; print('  vdb', len([f for f in os.listdir(out) if f.endswith('.vdb')]), 'files', sum(os.path.getsize(f'{out}/{f}') for f in os.listdir(out)) // 2 ** 20, 'MB', flush=True)
J = dict(hov=lambda: job('hov', 'hov_hero', (-10, -10, 0), (20, 20, 9.6), .10, t1=5),
         ramp=lambda: job('ramp', 'ramp_hero', (-34, -8, 0), (46, 16, 24), .16, t0=0, t1=5.6),
         flip=lambda: job('flip', 'flip_hero', (-29, -8, 0), (58, 16, 12.8), .14, t1=4.5),
         gap=lambda: job('gap', 'gap_hero', (-38, -7, 0), (66, 14, 10), .14, t1=4.2),
         park=lambda: job('park', 'park_hero', (-19, -9, 0), (28, 16, 10), .11, t1=4.2),
         fuel=lambda: job('fuel', 'fuel', (-9, -9, 0), (18, 18, 14.4), .12, t0=5.6, t1=12.5),
         lift=lambda: job('lift', 'one_lift', (-9, -9, 0), (18, 18, 7), .11, t1=6))
for n in sys.argv[1:] or J: J[n]()
