"""Pool water: 2-D wave equation for the surface, ballistic droplets for the splash. Driven by recorded car motion."""
import numpy as np
class Pool:
    def __init__(s, x0, x1, y0, y1, level, h=.12, seed=0):
        s.x0, s.y0, s.h, s.lv = x0, y0, h, level; s.nx, s.ny = int(round((x1 - x0) / h)) + 1, int(round((y1 - y0) / h)) + 1; s.x1, s.y1 = x1, y1; s.z = np.zeros((s.nx, s.ny), np.float32); s.v = np.zeros_like(s.z); s.rng = np.random.default_rng(seed); s.t = 0
        s.P = np.zeros((0, 3), np.float32); s.V = np.zeros((0, 3), np.float32); s.R = np.zeros(0, np.float32); s.foam = np.zeros_like(s.z); s.X, s.Y = np.meshgrid(x0 + np.arange(s.nx) * h, y0 + np.arange(s.ny) * h, indexing='ij')
        s.k = [(a, b, w, p, am) for a, b, w, p, am in zip(s.rng.normal(0, 1.6, 14), s.rng.normal(0, 1.6, 14), s.rng.uniform(1.2, 2.6, 14), s.rng.uniform(0, 6.28, 14), s.rng.uniform(.002, .007, 14))]
    def ambient(s): return sum(am * np.sin(a * s.X + b * s.Y + w * s.t * np.sqrt(np.hypot(a, b)) + p) for a, b, w, p, am in s.k).astype(np.float32)
    def step(s, dt, pts=None, vel=None, area=.10):
        """pts/vel: body sample points in world space (any number of cars)"""
        c = 4.2; n = max(1, int(np.ceil(c * dt / (s.h * .5)))); d = dt / n
        if pts is not None and len(pts):
            lv = s.lv; near = (pts[:, 0] > s.x0 + .1) & (pts[:, 0] < s.x1 - .1) & (pts[:, 1] > s.y0 + .1) & (pts[:, 1] < s.y1 - .1) & (pts[:, 2] < lv + .10) & (pts[:, 2] > lv - .9); p, v = pts[near], vel[near]
            if len(p):
                i = ((p[:, 0] - s.x0) / s.h).round().astype(int); j = ((p[:, 1] - s.y0) / s.h).round().astype(int); imp = np.clip(v[:, 2], -14, 6) * .55
                for a in range(-2, 3):
                    for b in range(-2, 3): w = np.exp(-(a * a + b * b) / 2.5) * .35; np.add.at(s.v, (np.clip(i + a, 0, s.nx - 1), np.clip(j + b, 0, s.ny - 1)), imp * w * dt * 14); np.add.at(s.foam, (np.clip(i + a, 0, s.nx - 1), np.clip(j + b, 0, s.ny - 1)), np.minimum(np.linalg.norm(v, axis=1) * dt * .5 * w, .4))
                dry = (pts[:, 2] > lv - .03) & (pts[:, 2] < lv + .9) & (pts[:, 0] > s.x0 + .1) & (pts[:, 0] < s.x1 - .1) & (pts[:, 1] > s.y0 + .1) & (pts[:, 1] < s.y1 - .1)
                if dry.any():      # froth collects in a line round whatever still sticks out, never on top of it
                    from scipy.ndimage import binary_dilation as BD, binary_erosion as BE; k = np.zeros(s.z.shape, bool); k[((pts[dry, 0] - s.x0) / s.h).round().astype(int), ((pts[dry, 1] - s.y0) / s.h).round().astype(int)] = 1; k = BE(BD(k, iterations=4), iterations=3); s.foam += (BD(k, iterations=1) & ~k) * dt * 1.1; s.foam[BE(k, iterations=1)] *= np.exp(-6 * dt)
                sink = (v[:, 2] < -.05) & (np.linalg.norm(v, axis=1) < 1.2) & (p[:, 2] < lv - .05); q = np.flatnonzero(sink)
                if len(q):      # air escaping from the cabin
                    q = q[s.rng.random(len(q)) < dt * 2.2]; q = np.repeat(q, 3); k = len(q); P = p[q] + s.rng.normal(0, .10, (k, 3)); P[:, 2] = lv; s.P = np.concatenate([s.P, P]).astype(np.float32); s.V = np.concatenate([s.V, np.c_[s.rng.normal(0, .25, (k, 2)), s.rng.uniform(.5, 1.6, k)]]).astype(np.float32); s.R = np.concatenate([s.R, s.rng.uniform(.008, .028, k)]).astype(np.float32)
                    np.add.at(s.foam, (i[q], j[q]), .05); np.add.at(s.v, (i[q], j[q]), .08)
                sp = np.linalg.norm(v, axis=1); hit = (sp > 1.6) & (p[:, 2] > lv - .55); p, v, sp = p[hit], v[hit], sp[hit]; m = s.rng.poisson(np.clip(sp * dt * 460, 0, 320)); q = np.repeat(np.arange(len(p)), m)
                if len(q):
                    # water leaves in fingers: everything thrown from one patch within a tenth of a second shares a direction, the tip runs ahead of the foot
                    D2 = ((p[:, None, :2] - p[None, :, :2]) ** 2).sum(-1) < 6.0; cen = (D2 @ p[:, :2]) / D2.sum(1, keepdims=True); o = p[:, :2] - cen; base = np.arctan2(o[:, 1], o[:, 0])[q]
                    key = [np.floor(p[q, 0] / .45), np.floor(p[q, 1] / .45), np.full(len(q), np.floor(s.t / .09)), s.rng.integers(0, 2, len(q)).astype(float)]; H = lambda n: np.modf(np.abs(np.sin(key[0] * 12.9898 + key[1] * 78.233 + key[2] * 37.719 + key[3] * 9.131 + n * 4.177)) * 43758.5453)[0]
                    a = base + (H(1) - .5) * 1.9 + s.rng.normal(0, .07, len(q)); k = sp[q] * .60 * np.exp((H(2) - .5) * 1.7); el = .55 + 1.5 * H(3) ** .8; f = s.rng.uniform(.12, 1, len(q)) ** .75; up = k * el * f + s.rng.normal(0, .12, len(q)); V = np.stack([v[q, 0] * .28 + np.cos(a) * k * .62 * f, v[q, 1] * .28 + np.sin(a) * k * .62 * f, up], 1); P = p[q] + s.rng.normal(0, .06, (len(q), 3)); P[:, 2] = lv + s.rng.uniform(0, .06, len(q)); s.P = np.concatenate([s.P, P]).astype(np.float32); s.V = np.concatenate([s.V, V]).astype(np.float32); s.R = np.concatenate([s.R, np.clip(s.rng.lognormal(-5.25, .62, len(q)), .0025, .030)]).astype(np.float32)
        for _ in range(n):
            z = np.pad(s.z, 1, mode='edge'); lap = z[:-2, 1:-1] + z[2:, 1:-1] + z[1:-1, :-2] + z[1:-1, 2:] - 4 * s.z; s.v += c * c / s.h ** 2 * lap * d; vv = np.pad(s.v, 1, mode='edge'); s.v += (vv[:-2, 1:-1] + vv[2:, 1:-1] + vv[1:-1, :-2] + vv[1:-1, 2:] - 4 * s.v) * .018; s.v *= np.exp(-.38 * d); s.z += s.v * d
        s.z = np.clip(s.z - s.z.mean(), -.9, .9); s.foam *= np.exp(-.55 * dt); f = np.pad(s.foam, 1, mode='edge'); s.foam += (f[:-2, 1:-1] + f[2:, 1:-1] + f[1:-1, :-2] + f[1:-1, 2:] - 4 * s.foam) * .05; s.foam = np.clip(s.foam, 0, 1); s.t += dt
        if len(s.P):
            sp = np.linalg.norm(s.V, axis=1, keepdims=True); s.V[:, 2] -= 9.81 * dt; s.V -= s.V * np.minimum(sp * .0035 / np.maximum(s.R[:, None], .004) * dt, .5); s.P += s.V * dt; pool = (s.P[:, 0] > s.x0) & (s.P[:, 0] < s.x1) & (s.P[:, 1] > s.y0) & (s.P[:, 1] < s.y1); ok = np.where(pool, s.P[:, 2] > s.lv - .03, s.P[:, 2] > .01); s.P, s.V, s.R = s.P[ok], s.V[ok], s.R[ok]
    def frame(s): return dict(z=(s.z + s.ambient()).astype(np.float32), foam=s.foam.copy(), P=s.P.copy(), V=s.V.copy(), R=s.R.copy())
