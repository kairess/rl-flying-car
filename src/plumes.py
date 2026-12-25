"""Hero smoke, second method: separate turbulent columns per nozzle. plumes.py [names]. Car plumes go to data/smoke/NAME_120: every step of the simulation (120 per second of flight) is stored, so that the gas moves on in every film frame of a slow-motion shot; every 4th picture equals the old 30 per second set."""
import sys, os, shutil, subprocess, time, ctypes as C, numpy as np; from levels import level
LIB = C.CDLL(os.path.dirname(os.path.abspath(__file__)) + '/../sim/libplume.dylib'); F, I, V = C.c_float, C.c_int, C.c_void_p; LIB.pl_new.restype = V; LIB.pl_new.argtypes = [C.c_uint64]; LIB.pl_free.argtypes = [V]; LIB.pl_boxes.argtypes = [V, V, I]; LIB.pl_wind.argtypes = [V, F, F, F]; LIB.pl_count.argtypes = [V]; LIB.pl_emit.argtypes = [V, V, I, F]; LIB.pl_step.argtypes = [V, F, F, F, F, F]; LIB.pl_splat.argtypes = [V, V, V, V, F, F, V]
D = '../data/'; NP_ = np.array([[-1.90, .37, .055], [-1.90, .125, .055], [-1.90, -.125, .055], [-1.90, -.37, .055], [1.215, .80, -.37], [1.215, -.80, -.37], [-1.60, .80, -.345], [-1.60, -.80, -.345], [2.13, .945, -.075], [2.13, -.945, -.075]]); ND_ = np.array([[-1, 0, 0]] * 4 + [[0, 0, -1]] * 4 + [[0, 1, 0], [0, -1, 0]], float); STR = np.r_[np.full(4, .75), np.full(4, 1.), np.full(2, .45)]
def R_(q): w, x, y, z = q; return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])
class Plume:
    def __init__(s, origin, dims, h, boxes=(), seed=1, wind=(0, 0, 0)):
        s.h = V(LIB.pl_new(seed)); s.o = np.array(origin, np.float32); s.n = np.array([round(d / h) for d in dims], np.int32); s.d = h; s.g = np.zeros(int(np.prod(s.n)), np.float32); s.dz = 0.0; b = np.array([[*c, *e] for c, e, *_ in boxes], np.float32).reshape(-1, 6)
        if len(b): b = np.ascontiguousarray(b); LIB.pl_boxes(s.h, b.ctypes.data, len(b))
        LIB.pl_wind(s.h, *map(float, wind))
    def emit(s, q, dt): q = np.ascontiguousarray(q, np.float32); LIB.pl_emit(s.h, q.ctypes.data, len(q), dt)
    def step(s, dt, s0=.55, grow=.055, turb=1.0, rise=.5): LIB.pl_step(s.h, dt, s0, grow, turb, rise)
    def save(s, path, rmax=.55, win=None): bb = np.zeros(6, np.int32); LIB.pl_splat(s.h, s.g.ctypes.data, s.n.ctypes.data, s.o.ctypes.data, s.d, rmax, bb.ctypes.data); G = s.g.reshape(s.n) if win is None else s.g.reshape(s.n) * win; lo, hi = np.minimum(bb[:3], s.n - 4), np.maximum(bb[3:], np.minimum(bb[:3], s.n - 4) + 4); np.savez(path, d=(np.clip(G[lo[0]:hi[0], lo[1]:hi[1], lo[2]:hi[2]], 0, 8) * 31.875).astype(np.uint8), o=s.o + lo * s.d + np.array([0, 0, s.dz]), h=s.d); return LIB.pl_count(s.h)
def car_sources(r, v, rate=9000, speed=52, spread=.030, r0=.045, mass=1.0, life=.8):
    M = R_(r[3:7]); T = np.clip(r[7:17], 0, 1) * (r[7:17] > .04); q = np.zeros((10, 15), np.float32); q[:, :3] = r[:3] + NP_ @ M.T; q[:, 3:6] = ND_ @ M.T; q[:, 6:9] = v; q[:, 9] = rate * STR * T; q[:, 10] = speed * (.45 + .55 * T); q[:, 11] = spread; q[:, 12] = r0; q[:, 13] = mass * 1e-3; q[:, 14] = life * np.r_[np.full(4, .75), np.ones(4), np.full(2, .40)]; return q
def vdb(out, n=6):
    ps = [subprocess.Popen(['../.venv/bin/python', '../blender/to_vdb.py', out, str(i), str(n)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for i in range(n)]; [p.wait() for p in ps]; [os.remove(f'{out}/{f}') for f in os.listdir(out) if f.endswith('.npz')]; fs = [f for f in os.listdir(out) if f.endswith('.vdb')]; print('  vdb', len(fs), 'files', sum(os.path.getsize(f'{out}/{f}') for f in os.listdir(out)) // 2 ** 20, 'MB', flush=True)
def job(name, fl, origin, dims, h, t0=0, t1=None, fps=120, lev=None, wind=(.35, .25, 0), car=0, **k):
    z = np.load(f'{D}fl/{fl}.npz'); H = int(z['hz']); A = z['rec'][:, car]; dt = 1 / 120; n1 = int((t1 or (len(A) - 1) / H) * 120); st = H / 120; out = f'{D}smoke/{name}_{fps}'; shutil.rmtree(out, ignore_errors=True); os.makedirs(out); S = Plume(origin, dims, h, level(lev)['boxes'] if lev else (), wind=wind); tm = time.time(); c = m = 0
    sk = {a: k.pop(a) for a in ('s0', 'grow', 'turb', 'rise') if a in k}
    for i in range(int(max(0, t0 - 2.5) * 120), n1):
        r = A[min(len(A) - 1, int(i * st))]; r2 = A[min(len(A) - 1, int((i + 1) * st))]; v = (r2[:3] - r[:3]) / dt
        if r[28] != 1: S.emit(car_sources(r, v, **k), dt)
        S.step(dt, **sk)
        if i >= t0 * 120 and (i - int(t0 * 120)) % (120 // fps) == 0: m = max(m, S.save(f'{out}/s_{c:04d}.npz')); c += 1
    print(name, c, 'frames', S.n, 'puffs', m, round(time.time() - tm, 1), 's', flush=True); vdb(out)
def bank(name, src, origin, dims, h, sec=5.0, pre=9.0, fps=30, wind=(.5, .1, 0), life=4.0, rate=700, speed=3.2, **sk):
    """fog machines behind a set: slow, tall, billowing"""
    out = f'{D}smoke/{name}'; shutil.rmtree(out, ignore_errors=True); os.makedirs(out); S = Plume(origin, dims, h, wind=wind, seed=5); dt = 1 / 30; q = np.array([[*p, *d, 0, 0, 0, rate, speed, .30, .30, 3.2e-2, life] for p, d in src], np.float32); c = 0
    e = [np.clip(np.minimum(np.arange(k) + .5, k - np.arange(k) - .5) / (k * w), 0, 1) for k, w in zip(S.n, (.16, .16, .30))]; e[2][:S.n[2] // 2] = 1; e = [x * x * (3 - 2 * x) for x in e]; win = (e[0][:, None, None] * e[1][None, :, None] * e[2][None, None]).astype(np.float32)      # thins out before the edge of the grid
    for i in range(int((pre + sec) / dt)):
        S.emit(q, dt); S.step(dt, 2.2, .10, 1.25, .55)
        if i >= pre / dt: S.save(f'{out}/s_{c:04d}.npz', 1.5, win); c += 1
    print(name, c, 'frames', S.n, flush=True); vdb(out)
def dust(name, fl, car, t0, t1, box=(9, 7, 4.5), h=.09, wind=(.4, .3, 0), after=0, thr=4.5, floor=0.0, k=1.0, center=None):
    """grit thrown up by the recorded hits (a ring that races outwards) and by bodywork sliding over the ground"""
    sys.path.insert(0, '../blender'); import types; [sys.modules.setdefault(m, types.ModuleType(m)) for m in ('bpy',)]; src = open('../blender/crash.py').read(); ns = {'np': np, 'G': 9.81}; import re; exec(src[src.index('PTS = '):src.index('def dent(')], ns); hits, qm, PTS = ns['hits'], ns['qm'], ns['PTS']
    z = np.load(f'{D}fl/{fl}.npz'); hz = float(z['hz']); R = z['rec'][:, car].astype(float); H = [q for q in hits(R, hz, thr) if q[0] >= after and q[0] < t1]; out = f'{D}smoke/{name}'; shutil.rmtree(out, ignore_errors=True); os.makedirs(out); c = np.array(center if center is not None else H[0][1]); o = (c[0] - box[0], c[1] - box[1], floor); S = Plume(o, (2 * box[0], 2 * box[1], box[2]), h, wind=wind, seed=9); dt = 1 / 120; rng = np.random.default_rng(1); n = 0; V = np.gradient(R[:, :3], 1 / hz, axis=0)
    for i in range(int(t0 * 120), int(t1 * 120)):
        t = i / 120; j = min(len(R) - 1, int(t * hz)); q = []; M = qm(R[j, 3:7]); W = PTS @ M.T + R[j, :3]
        for th, p, dv, *_ in H:
            a = t - th
            if 0 <= a < .10:
                E = np.linalg.norm(dv); nz = dv / E
                for u in rng.uniform(0, 6.283, 10):
                    d = np.array([np.cos(u), np.sin(u), rng.uniform(.12, .65)]); d /= np.linalg.norm(d); q.append([*(p + d * .5 + [0, 0, .1]), *d, *(V[max(0, j - 2)] * .12), 1500 * k, min(15, 2.5 + E * .55) * rng.uniform(.5, 1), .22, .25, 1.1e-2, 1.3])
        sp = np.linalg.norm(V[j, :2])
        if t > (H[0][0] if H else 0) and sp > 2:
            for w in W[W[:, 2] < floor + .14]: q.append([*w[:2], floor + .08, -V[j, 0] / sp * .5, -V[j, 1] / sp * .5, .7, *(V[j] * .25), 260 * k * min(1, sp / 8), 1.8, .35, .12, 8e-3, 1.0])
        if q: S.emit(np.array(q, np.float32), dt)
        S.step(dt, .9, .12, 1.1, .35)
        if (i - int(t0 * 120)) % 4 == 0: S.save(f'{out}/s_{n:04d}.npz', .9); n += 1
    print(name, n, 'frames', [round(float(q[0]), 2) for q in H], flush=True); vdb(out)
def dustwall():
    """everything the 512 falling cars of the finale throw up"""
    from scatter import scatter; z = np.load(f'{D}fl/form.npz'); hz = float(z['hz']); R, land = scatter(z['rec'].astype(np.float32), hz); out = f'{D}smoke/d_z4'; shutil.rmtree(out, ignore_errors=True); os.makedirs(out); S = Plume((-24, -54, 0), (52, 108, 15), .32, wind=(.6, .4, 0), seed=11); dt = 1 / 60; rng = np.random.default_rng(1); n = 0; V = np.gradient(R[..., :3], 1 / hz, axis=0)
    for i in range(int(8.6 * 60), int(13.0 * 60)):
        t = i / 60; j = min(len(R) - 1, int(t * hz)); q = []
        for c in np.flatnonzero((t >= land) & (t < land + .13)):
            v = max(2.0, -float(V[max(0, int(land[c] * hz) - 6), c, 2]))
            for u in rng.uniform(0, 6.283, 4): d = np.array([np.cos(u), np.sin(u), rng.uniform(.10, .75)]); d /= np.linalg.norm(d); q.append([*(R[j, c, :2]), .5, *d, 0, 0, 0, 420, min(13, 1.5 + v * .48) * rng.uniform(.5, 1), .30, .55, 5.5e-2, 2.2])
        if q: S.emit(np.array(q, np.float32), dt)
        S.step(dt, 1.8, .13, 1.2, .5)
        if (i - int(8.6 * 60)) % 2 == 0: S.save(f'{out}/s_{n:04d}.npz', 2.0); n += 1
    print('d_z4', n, 'frames', flush=True); vdb(out)
def spray(name, water, t0, t1, h=.055, seed=4):
    """white water: the mist hangs on the very droplets that the pool simulation throws, so jets, crown and rain fall as one"""
    from scipy.ndimage import gaussian_filter
    import glob; fs = sorted(glob.glob(f'{D}water/{water}/*.npz')); out = f'{D}smoke/{name}'; shutil.rmtree(out, ignore_errors=True); os.makedirs(out); m = 0; n = int((t1 - t0) * 30) + 1
    for k in range(n):
        z = np.load(fs[max(0, min(len(fs) - 1, int(round((t0 + k / 30) * 60))))]); P, V, R = z['P'].astype(float), z['V'].astype(float), z['R'].astype(float); rng = np.random.default_rng(seed)
        if len(P) < 4: P, V, R = np.tile([[0, 0, -9.]], (4, 1)), np.zeros((4, 3)), np.full(4, .001)
        G = rng.standard_normal((len(P), 9, 3)); u = np.linspace(-.5, .5, 9)[None, :, None]; W = np.minimum(1, (R / np.median(R)) ** 1.2)      # each droplet drags a short streak of finer drops
        Q = (P[:, None] + V[:, None] * u * .075 + G * .035).reshape(-1, 3); w = np.repeat(W, 9) / 9; o = np.percentile(Q, .3, axis=0) - 6 * h; e = np.percentile(Q, 99.7, axis=0) + 6 * h; N = np.clip(((e - o) / h).astype(int), 6, 420); I = np.floor((Q - o) / h).astype(int); ok = ((I >= 0) & (I < N)).all(1); I, w = I[ok], w[ok]; g = np.bincount(np.ravel_multi_index(I.T, N), w, int(np.prod(N))).reshape(N).astype(np.float32)
        d = gaussian_filter(g, .9) * 1.0 + gaussian_filter(g, 2.0) * .7; d = d ** 1.35; d = d / (1 + d * .30) * 2.4; m = max(m, float(d.max())); np.savez(f'{out}/s_{k:04d}.npz', d=(np.clip(d, 0, 8) * 31.875).astype(np.uint8), o=o.astype(np.float32), h=h)
    print(name, n, 'frames, peak', round(m, 2), flush=True); vdb(out)
J = dict(w_s3=lambda: spray('w_s3', 's3', 4.4, 8.0), w_s2a=lambda: spray('w_s2a', 's2a', 1.4, 4.6), w_s2b=lambda: spray('w_s2b', 's2b', 1.3, 3.6), w_o3c=lambda: spray('w_o3c', 'o3c', 1.3, 3.6), d_f3=lambda: dust('d_f3', 'flip_ram', 2, 2.5, 5.2, (16, 8, 5), .11), d_c6=lambda: dust('d_c6', 'fuel', 0, 10.2, 12.9, (8, 8, 4), .09), d_r3=lambda: dust('d_r3', 'ramp_g12', 23, 6.3, 8.9, (10, 8, 5), .09, after=4), d_c7=lambda: dust('d_c7', 'one_lift', 0, 2.0, 6.9, (11, 9, 3.5), .09, thr=3.5), d_o3b=lambda: dust('d_o3b', 'flip_g1', 95, 1.7, 4.2, (9, 12, 5), .10, center=(1, -6, 0)), d_g3=lambda: dust('d_g3', 'gap_jam', 0, 1.4, 5.0, (6, 6, 5), .08), d_o4a=lambda: dust('d_o4a', 'flipa_g3d', 60, 2.8, 4.0, (12, 7, 4), .10), d_o4b_=lambda: dust('d_o4b_', 'flipa_g12d', 17, 2.6, 4.0, (12, 7, 4), .10), d_z4=lambda: dustwall(), d_o4c=lambda: dust('d_o4c', 'flipa_g25d', 83, 2.7, 4.2, (12, 7, 4), .10), hov=lambda: job('hov', 'hov_hero', (-10, -10, 0), (20, 20, 8), .07, t1=5, life=1.5), fuel=lambda: job('fuel', 'fuel', (-9, -9, 0), (18, 18, 13), .075, t0=1.2, t1=12.5), lift=lambda: job('lift', 'one_lift', (-9, -9, 0), (18, 18, 7), .07, t1=6),
         ramp=lambda: job('ramp', 'ramp_hero', (-34, -8, 0), (46, 16, 24), .10, t1=6.8), flip=lambda: job('flip', 'flip_hero', (-29, -8, 0), (74, 16, 12), .09, t1=4.8, lev='flip'), gap=lambda: job('gap', 'gap_hero', (-38, -8, 0), (66, 16, 10), .085, t1=4.2, lev='gap', life=.7), park=lambda: job('park', 'park_hero', (-19, -8, 0), (28, 16, 9), .075, t1=4.7, lev='park', life=.55),
         ram=lambda: job('ram', 'flip_ram', (-29, -8, 0), (74, 16, 12), .09, t1=4.8, lev='flip', car=2), n1=lambda: job('n1', 'fuel', (-9, -9, 0), (18, 18, 16), .08, t0=0, t1=10.5), n2=lambda: job('n2', 'n2', (-12, -12, 0), (24, 24, 11), .085, t1=6.5), show=lambda: job('show', 'show_hero', (-36, -9, -1.2), (100, 18, 11), .10, t1=5.0, lev='show'),
         s2a=lambda: job('s2a', 'show_g6', (-30, -9, -1.2), (44, 18, 11), .09, t1=3.6, car=23, lev='show'), s2c=lambda: job('s2c', 'show_g45d', (-30, -9, -1.2), (58, 18, 11), .09, t1=6.9, car=55, lev='show'), r3=lambda: job('r3', 'ramp_g12', (-34, -9, 0), (46, 18, 24), .11, t1=6.8, car=23), o3a=lambda: job('o3a', 'gap_g20d', (-34, -9, 0), (44, 18, 11), .09, t1=3.4, car=3, lev='gap', life=.7), o3b=lambda: job('o3b', 'flip_g1', (-30, -15, 0), (50, 24, 12), .10, t1=3.4, car=95),
         o4a=lambda: job('o4a', 'flipa_g3d', (-30, -9, 0), (74, 18, 12), .10, t1=3.6, car=60), o4b_=lambda: job('o4b_', 'flipa_g12d', (-30, -9, 0), (74, 18, 12), .10, t1=3.6, car=17), o4c=lambda: job('o4c', 'flipa_g25d', (-30, -9, 0), (74, 18, 12), .10, t1=4.0, car=83), o4b=lambda: job('o4b', 'flip_g20', (-28, -16, 0), (62, 22, 20), .12, t1=3.0, car=75), g3=lambda: job('g3', 'gap_jam', (-34, -8, 0), (44, 16, 9), .085, t1=5.0, car=0, lev='gap', life=.7),
         bank=lambda: bank('bank', [((x, 11.5, .5), (.1, -.05, 1)) for x in (6, 10, 14)], (-40, 2, 0), (92, 24, 16), .22, sec=5.0), bank2=lambda: bank('bank2', [((x, 13, .4), (.2, -.1, .8)) for x in (-26, -14, 0, 12, 24)], (-52, 3, 0), (104, 24, 12), .24, sec=5.0, speed=2.2))
if __name__ == '__main__': [J[n]() for n in sys.argv[1:] or J]
