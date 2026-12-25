"""Smoke solver on the GPU (MLX): stable-fluids with MacCormack advection, vorticity confinement and an exact
FFT pressure solve (mirrored in z so the ground is solid). Jets are driven by the recorded nozzle throttles."""
import mlx.core as mx, numpy as np, os, sys, time
NOZ_P = np.array([[-1.90, .37, .055], [-1.90, .125, .055], [-1.90, -.125, .055], [-1.90, -.37, .055], [1.215, .80, -.37], [1.215, -.80, -.37], [-1.60, .80, -.345], [-1.60, -.80, -.345], [2.13, .945, -.075], [2.13, -.945, -.075]], np.float32)
NOZ_D = np.array([[-1, 0, 0]] * 4 + [[0, 0, -1]] * 4 + [[0, 1, 0], [0, -1, 0]], np.float32)   # gas direction (opposite to the push)
NOZ_S = np.array([1.0] * 4 + [1.0] * 4 + [.55] * 2, np.float32)

def rotm(q):
    w, x, y, z = q[..., 0], q[..., 1], q[..., 2], q[..., 3]
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], -1), np.stack([2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], -1), np.stack([2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], -1)], -2)

class Smoke:
    def __init__(s, origin, dims, h, seed=0, buoy=-1.2, diss=.55, conf=.42, solids=(), wind=(0, 0, 0), mix=2.5):
        s.mix = mix
        s.o = np.array(origin, np.float32); s.h = h; s.n = tuple(int(np.ceil(d / h / 16) * 16) for d in dims); nx, ny, nz = s.n; s.u = mx.zeros((nx, ny, nz, 3)); s.d = mx.zeros((nx, ny, nz)); s.buoy, s.diss, s.conf = buoy, diss, conf; s.rng = np.random.default_rng(seed)
        k = [mx.array(2 - 2 * np.cos(2 * np.pi * np.fft.fftfreq(m)), mx.float32) for m in (nx, ny)] + [mx.array(2 - 2 * np.cos(2 * np.pi * np.fft.rfftfreq(2 * nz)), mx.float32)]
        lam = k[0][:, None, None] + k[1][None, :, None] + k[2][None, None, :]; s.ilam = mx.where(lam > 1e-9, 1 / mx.maximum(lam, 1e-9), 0)
        s.g = mx.stack(mx.meshgrid(mx.arange(nx), mx.arange(ny), mx.arange(nz), indexing='ij'), -1).astype(mx.float32)
        e = lambda m, w: np.clip(np.minimum(np.arange(m), np.arange(m)[::-1]) / w, 0, 1); sp = e(nx, 8)[:, None, None] * e(ny, 8)[None, :, None] * np.clip(np.arange(nz)[::-1] / 8, 0, 1)[None, None, :]; s.sponge = mx.array(sp.astype(np.float32)) ** .15
        sol = np.ones(s.n, np.float32)
        if solids:
            X = (np.array(s.g) + .5) * h + s.o
            for c, hs in solids: sol[np.all(np.abs(X - np.array(c)) < np.array(hs), -1)] = 0
        s.sol = mx.array(sol); s.wind = mx.array(wind, mx.float32); s.step_ = mx.compile(s._step)
    def _samp(s, f, p):
        nx, ny, nz = s.n; hi = mx.array([nx - 1.001, ny - 1.001, nz - 1.001]); p = mx.clip(p, 0, hi); i = mx.floor(p); w = p - i; i = i.astype(mx.int32); F = f.reshape(nx * ny * nz, -1); b = i[..., 0] * (ny * nz) + i[..., 1] * nz + i[..., 2]; r = 0
        for a in (0, 1):
            for c in (0, 1):
                for e in (0, 1): r = r + F[b + a * ny * nz + c * nz + e] * ((w[..., 0:1] if a else 1 - w[..., 0:1]) * (w[..., 1:2] if c else 1 - w[..., 1:2]) * (w[..., 2:3] if e else 1 - w[..., 2:3]))
        return r
    def _adv(s, f, u, dt):
        k = dt / s.h; bk = s.g - u * k; m = s._samp(u, s.g - u * (k * .5)); bk = s.g - m * k; a = s._samp(f, bk); b = s._samp(a, s.g + m * k); c = a + .5 * (f.reshape(a.shape) - b); lim = mx.abs(a) * .30 + 1e-3; return mx.clip(c, a - lim, a + lim)
    def _step(s, u, d, sw, sv, sd, dt):
        r_ = lambda f, ax, k: mx.roll(f, k, ax)
        a = 1 - mx.exp(-sw * dt * 60); u = u * (1 - a[..., None]) + sv * a[..., None]; d = d * (1 - a) + mx.maximum(d, sd) * a
        U = s._adv(u, u, dt); D = mx.clip(s._adv(d[..., None], u, dt)[..., 0], 0, 8); lap = sum(r_(D, k, 1) + r_(D, k, -1) for k in (0, 1, 2)) - 6 * D; D = D + lap * (s.mix * dt); u, d = U, mx.maximum(D * mx.exp(mx.array(-s.diss * dt)) - .05 * dt, 0)
        r = lambda f, ax, k: mx.roll(f, k, ax)
        dx = lambda f, ax: (r(f, ax, -1) - r(f, ax, 1)) * .5
        w = mx.stack([dx(u[..., 2], 1) - dx(u[..., 1], 2), dx(u[..., 0], 2) - dx(u[..., 2], 0), dx(u[..., 1], 0) - dx(u[..., 0], 1)], -1); m = mx.sqrt((w * w).sum(-1) + 1e-8); N = mx.stack([dx(m, 0), dx(m, 1), dx(m, 2)], -1); N = N / (mx.sqrt((N * N).sum(-1, keepdims=True)) + 1e-4)
        u = u + s.conf * mx.stack([N[..., 1] * w[..., 2] - N[..., 2] * w[..., 1], N[..., 2] * w[..., 0] - N[..., 0] * w[..., 2], N[..., 0] * w[..., 1] - N[..., 1] * w[..., 0]], -1) * dt * 60 * .5
        fz = mx.clip(d, 0, 2) * s.buoy * dt; u = mx.concatenate([u[..., :2], u[..., 2:] + fz[..., None]], -1); u = u + (s.wind - u) * (.12 * dt)
        u = u * (s.sponge * s.sol)[..., None]; d = d * s.sponge * s.sol
        # projection (staggered-like divergence with backward/forward pairs, exact for the 7-point Laplacian)
        zf = mx.concatenate([mx.zeros((s.n[0], s.n[1], 1)), (u[..., 2][..., :-1] + u[..., 2][..., 1:]) * .5, mx.zeros((s.n[0], s.n[1], 1))], 2); xf = (u[..., 0] + r(u[..., 0], 0, 1)) * .5; yf = (u[..., 1] + r(u[..., 1], 1, 1)) * .5
        dv = r(xf, 0, -1) - xf + r(yf, 1, -1) - yf + zf[..., 1:] - zf[..., :-1]; mir = mx.concatenate([dv, dv[..., ::-1]], 2); p = -mx.fft.irfftn(mx.fft.rfftn(mir) * s.ilam, s=mir.shape, axes=(0, 1, 2))[..., :s.n[2]]
        gz = mx.concatenate([mx.zeros((s.n[0], s.n[1], 1)), p[..., 1:] - p[..., :-1], mx.zeros((s.n[0], s.n[1], 1))], 2); gx = p - r(p, 0, 1); gy = p - r(p, 1, 1)
        u = u - mx.stack([(gx + r(gx, 0, -1)) * .5, (gy + r(gy, 1, -1)) * .5, (gz[..., 1:] + gz[..., :-1]) * .5], -1)
        return mx.clip(u, -70, 70), d
    def step(s, pos, dirs, thr, vel, dt, speed=42., length=1.3, rad=.10, dens=6., K=56):
        """one source per active nozzle: a short turbulent cylinder of fast cold gas"""
        on = thr > .03; n = int(on.sum()); nx, ny, nz = s.n; N = nx * ny * nz
        if n:
            P, Dn, T, V = pos[on], dirs[on], thr[on], vel[on]; t = s.rng.random((n, K, 1)) ** .8 * length; jit = s.rng.standard_normal((n, K, 3)) * (rad * .6 + .09 * t); q = ((P[:, None] + Dn[:, None] * t + jit) - s.o) / s.h - .5; i = np.round(q).astype(np.int64); i[..., 2] = np.where(i[..., 2] < 0, 0, i[..., 2]); ok = np.all((i >= 1) & (i < np.array(s.n) - 1), -1) | ((i[..., 2] == 0) & np.all((i[..., :2] >= 1) & (i[..., :2] < np.array(s.n[:2]) - 1), -1))
            f = (i[..., 0] * ny * nz + i[..., 1] * nz + i[..., 2])[ok]; w = np.broadcast_to(T[:, None] ** .8, ok.shape)[ok].astype(np.float32); vj = (Dn[:, None] * speed * (.35 + .65 * T[:, None, None]) + V[:, None] * .8 + s.rng.standard_normal((n, K, 3)) * 5.0) ; vj = np.broadcast_to(vj, (n, K, 3))[ok].astype(np.float32)
            cell = (.1 / s.h) ** 3 * (56 / K); W = mx.zeros((N,)).at[mx.array(f)].add(mx.array(w)); M = mx.zeros((N, 3)).at[mx.array(f)].add(mx.array(vj * w[:, None])); sv = (M / mx.maximum(W, 1e-6)[:, None]).reshape(nx, ny, nz, 3); sw = (W * min(1.0, 1.2 * cell ** .33)).reshape(s.n); sd = (mx.minimum(W * cell, 1.0) * dens).reshape(s.n)
        else: sv = mx.zeros((*s.n, 3)); sw = mx.zeros(s.n); sd = mx.zeros(s.n)
        s.u, s.d = s.step_(s.u, s.d, sw, sv, sd, mx.array(dt)); mx.eval(s.u, s.d)

def nozzles(rec, dt):
    """rec [T, n, 32] -> pos, dir, thr, vel per frame"""
    R = rotm(rec[..., 3:7]); P = rec[..., None, :3] + np.einsum('tnij,kj->tnki', R, NOZ_P); D = np.einsum('tnij,kj->tnki', R, NOZ_D); v = np.gradient(rec[..., :3], dt, axis=0); return P, D, rec[..., 7:17] * NOZ_S, np.repeat(v[:, :, None], 10, 2)

def bake(rec, hz, origin, dims, h, out, frames=None, sub=2, stride=2, dens=6., cars=None, pre=0, name='s', **kw):
    """write one VDB per `stride` samples of the recording"""
    os.makedirs(out, exist_ok=True); rec = rec if cars is None else rec[:, cars]; P, D, T, V = nozzles(rec, 1 / hz); S = Smoke(origin, dims, h, **{k: v for k, v in kw.items() if k in ('buoy', 'diss', 'conf', 'solids', 'seed', 'wind', 'mix')}); t0 = time.time(); src = {k: v for k, v in kw.items() if k in ('speed', 'length', 'rad', 'K')}
    for f in range(len(rec)):
        g = min(f + 1, len(rec) - 1)
        for k in range(sub): a = k / sub; S.step((P[f] * (1 - a) + P[g] * a).reshape(-1, 3), D[f].reshape(-1, 3), T[f].reshape(-1), V[f].reshape(-1, 3), 1 / hz / sub, dens=dens, **src)
        if f % stride == 0:
            d = np.array(S.d); np.savez(f'{out}/{name}_{f // stride:04d}.npz', d=(np.clip(d, 0, 8) * 31.875).astype(np.uint8), o=S.o, h=h)
    return S, time.time() - t0
