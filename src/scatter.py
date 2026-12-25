"""The letters fall as a flat sheet because all 512 flights lie in one plane. While they tumble, each car drifts a little towards or away from the camera, so that the wrecks end up as a field."""
import numpy as np
T0 = 8.35
def scatter(rec, hz, seed=4, depth=12.0, side=2.5):
    R = rec.copy(); T, n = R.shape[:2]; t = np.arange(T) / hz; rng = np.random.default_rng(seed); land = np.empty(n)
    for i in range(n): k = np.flatnonzero((t > T0) & (R[:, i, 2] < 1.3)); land[i] = t[k[0]] if len(k) else t[-1]
    z0 = R[int(T0 * hz), :, 2]; f = np.sqrt(np.clip(z0 / 32, .02, 1)); dx, dy = rng.uniform(-1, 1, n) * depth * f, rng.normal(0, 1, n) * side * f
    u = np.clip((t[:, None] - T0) / np.maximum(land[None] - T0, .25), 0, 1); s = np.where(u < 1, u * u * (1.6 - .6 * u), 1); R[:, :, 0] += dx * s; R[:, :, 1] += dy * s; return R, land
