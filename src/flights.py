"""Record every flight used in the video. flights.py [names...]"""
import sys, os, numpy as np, glob, time
from record import fly, load; from sim import Sim, NACT; from levels import level, CG_H; import levels
D = '../data/'; OUT = D + 'fl/'
def grid(nx=32, ny=16, dx=7.0, dy=6.6, z=0): i, j = np.meshgrid(np.arange(nx), np.arange(ny), indexing='ij'); p = np.stack([(i.ravel() - (nx - 1) / 2) * dx, (j.ravel() - (ny - 1) / 2) * dy, np.full(nx * ny, z)], 1).astype(float); return p
G = grid()
def ck(run, g):   # network of generation g; the last one if g is 0 or the run stopped before g
    p = f'{D}{run}/ck/{g:05d}.pt'; return p if g and os.path.exists(p) else f'{D}{run}/last.pt'
F = {}
WIDE = level('hover'); WIDE['bounds'] = (-400, 400, 400, 60)
for g in (1, 10, 25, 40, 50, 60, 75, 90): F[f'hov_g{g}'] = dict(level=WIDE, ck=ck('v5_hover', g), n=512, off=(G, G), hz=60)
F['lazy'] = dict(level=WIDE, ck=ck('blooper_lazy', 0), n=512, off=(G, G), hz=60); F['wheelie'] = dict(level=WIDE, ck=ck('blooper_wheelie', 100), n=512, off=(G, G), hz=60)
F['hov_hero'] = dict(level='hover', ck=ck('v5_hover', 0), n=4, hz=240, greedy=True)
for g in (1, 6, 12, 20, 30, 45, 60): F[f'ramp_g{g}'] = dict(level='ramp', ck=ck('v5_ramp', g), n=128, hz=60); F[f'flip_g{g}'] = dict(level='flip', ck=ck('v5_flip', g), n=128, hz=60); F[f'gap_g{g}'] = dict(level='gap', ck=ck('v5_gap', g), n=128, hz=60); F[f'show_g{g}'] = dict(level='show', ck=ck('v5_show', g), n=128, hz=60, extra=60); F[f'park_g{g}'] = dict(level='park', ck=ck('v6_park', g), n=128, hz=60)
for g in (2, 3, 4, 8, 15): F[f'flip_g{g}'] = dict(level='flip', ck=ck('v5_flip', g), n=128, hz=60)
for g in (80, 110, 150, 200): F[f'ramp_g{g}'] = dict(level='ramp', ck=ck('v5_ramp', g), n=128, hz=60, extra=30)
# close-ups of collisions: same brains, but the whole skin of the car collides (FLYSIM=libflysim_dense.dylib flights.py gap_g20d show_g45d)
F['gap_g20d'] = dict(level='gap', ck=ck('v5_gap', 20), n=128, hz=60); F['show_g45d'] = dict(level='show', ck=ck('v5_show', 45), n=128, hz=60, extra=60)
F['ramp_dive'] = dict(level='ramp', ck=ck('blooper_dive/v1_ramp', 0), n=128, hz=60, extra=30)
F['flip_barrel'] = dict(level='flip', ck=ck('blooper_dive/v1_flip', 0), n=64, hz=60)
F['flip_ram'] = dict(level='flipram', ck=ck('ramb55', 180), n=128, hz=240, greedy=False)      # paid for closeness: full roll, then straight into the target
for g in (3, 12, 25): F[f'flipa_g{g}d'] = dict(level='flip', ck=ck('v14a_flip', g), n=128, hz=60, extra=60)
for k, run in (('ramp', 'v5_ramp'), ('flip', 'v14a_flip'), ('gap', 'v9_gap'), ('show', 'v10_show'), ('park', 'v6_park')):
    F[f'{k}_hero'] = dict(level=k, ck=ck(run, 200 if k == 'ramp' else 0), n=24, hz=240, greedy=True); F[f'{k}_all'] = dict(level=k, ck=ck(run, 0), n=512, hz=60)
def custom(name):
    if name in ('one_lift', 'one_rear', 'one_side'):   # one nozzle, fully open
        s = Sim('hover', 1, 1); buf = np.zeros((1, 8, 32), np.float32); R = []; s.reset(); a = np.full((1, NACT), -1.5, np.float32); a[0, 10:] = 0; k = dict(one_lift=4, one_rear=0, one_side=8)[name]
        for t in range(30 * 7): a[0, k] = -1.5 if t < 12 else 1.5; s.step(a, buf, 1); R.append(buf.transpose(1, 0, 2).copy())
        return np.concatenate(R), 240
    if name == 'fuel':   # hold station until the tank is empty
        import torch; L = level('form'); L['gates'][0][3] = 0; s = Sim(L, 1, 3); s.offsets(np.array([[0, 0, 11.]]), np.zeros((1, 3))); net = load(ck('v5_form', 0)); o = s.reset(); buf = np.zeros((1, 8, 32), np.float32); R = []
        for t in range(30 * 13):
            with torch.no_grad(): a = net.pi(net.norm(torch.from_numpy(o))).numpy()
            o, r, st = s.step(a, buf, 1); R.append(buf.transpose(1, 0, 2).copy())
        return np.concatenate(R), 240
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for n in sys.argv[1:] or [k for k in F if not k.endswith('d')] + ['one_lift', 'one_rear', 'one_side', 'fuel']:
        if n in F:
            f = F[n]; r = fly(f['level'], f['ck'], f['n'], f.get('seed', 5), f['hz'], f.get('greedy', False), off=f.get('off'), extra=f.get('extra', 0)); R = r['rec']; np.savez(OUT + n, rec=R, hz=f['hz'], st=r['st'], gate=r['info'][:, 3], **(dict(act=r['act'], obs=r['obs'], rew=r['rew']) if f['n'] <= 24 or n in ('hov_g25', 'hov_g1') else {})); print(f"{n:10s} dead/ok {np.bincount(r['st'], minlength=3)} gates {np.bincount(r['info'][:, 3].astype(int))} peak {np.median(r['info'][:, 5]):.1f} vmax {R[..., 31].max(0).mean():.1f}", flush=True)
        else: R, hz = custom(n); np.savez(OUT + n, rec=R, hz=hz); print(n, R.shape, 'z', R[::240, 0, 2].round(1), 'fuel', R[::240, 0, 25].round(0))
