"""Sound effects driven by the flight recordings: nitrogen jets, impacts, splashes, crowd, interface. 48 kHz stereo."""
import numpy as np, json, os, sys; from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve, resample_poly
SR = 48000; ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); FPS = 30
def bp(x, lo, hi, n=2):
    lo, hi = lo and lo / (SR / 2), hi and min(.99, hi / (SR / 2)); s = butter(n, [lo, hi] if lo and hi else (lo or hi), 'band' if lo and hi else ('high' if lo else 'low'), output='sos'); return sosfilt(s, x, axis=-1)
def noise(n, rng): return rng.standard_normal(n).astype(np.float32)
def env(n, a, d): t = np.arange(n) / SR; return np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / d)
def pan(x, p): p = np.clip(p, -1, 1); a = (p + 1) * np.pi / 4; return np.stack([x * np.cos(a), x * np.sin(a)])
_IR = {}
def verb(x, sec=1.6, mix=.25, lo=250, hi=6500, seed=3):
    k = (sec, lo, hi, seed)
    if k not in _IR: r = np.random.default_rng(seed); n = int(sec * 1.4 * SR); h = r.standard_normal((2, n)) * np.exp(-np.arange(n) / SR / (sec / 6.9)); h = bp(h, lo, hi); h[:, :int(.012 * SR)] *= .1; _IR[k] = (h / np.sqrt((h ** 2).sum(1, keepdims=True))).astype(np.float32)
    w = np.stack([fftconvolve(x[i], _IR[k][i])[:x.shape[1]] for i in (0, 1)]); return x + mix * w
def add(B, x, t, g=1.0):
    i = int(t * SR); x = x if x.ndim == 2 else np.stack([x, x]); j = max(0, -i); i = max(0, i); n = min(B.shape[1] - i, x.shape[1] - j)
    if n > 0: B[:, i:i + n] += g * x[:, j:j + n]
def impact(rng, size=1.0, metal=1.0):
    """car body hitting something hard: thump + crunch + ringing sheet metal"""
    n = int(SR * 1.5); t = np.arange(n) / SR; f = 62 * rng.uniform(.85, 1.2); y = 1.1 * np.sin(2 * np.pi * (f * t + 26 * (1 - np.exp(-t * 26)) / 26 * 1.0)) * np.exp(-t / .13); c = bp(noise(n, rng), 180, 5200) * np.exp(-t / .055) * 1.5
    for _ in range(rng.integers(4, 8)): d = int(SR * rng.exponential(.075)); q = n - d; c[d:] += bp(noise(q, rng), rng.uniform(300, 1500), rng.uniform(2500, 7500)) * np.exp(-t[:q] / rng.uniform(.012, .05)) * rng.uniform(.25, .8)
    m = np.zeros(n)
    for fr in rng.uniform(170, 2600, 14): m += np.sin(2 * np.pi * fr * t + rng.uniform(0, 6)) * np.exp(-t / rng.uniform(.04, .28)) * rng.uniform(.2, 1) * (400 / (fr + 200)) ** .5
    y = y * size + c * .75 + m * .16 * metal; return (np.tanh(y * 1.1) * np.minimum(1, t / .0015)).astype(np.float32)
def tinkle(rng, sec=1.3):
    n = int(SR * sec); y = np.zeros(n); t = np.arange(n) / SR
    for _ in range(26): d = int(SR * min(sec * .8, rng.exponential(.22))); q = n - d; f = rng.uniform(2300, 7800); y[d:] += np.sin(2 * np.pi * f * t[:q]) * np.exp(-t[:q] / rng.uniform(.01, .06)) * rng.uniform(.1, .5)
    return y.astype(np.float32) * .28
def splash(rng, size=1.0):
    n = int(SR * 2.4); t = np.arange(n) / SR; a = bp(noise(n, rng), 90, 900) * np.exp(-t / .16) * 1.6; b = bp(noise(n, rng), 900, 7500) * (1 - np.exp(-t / .05)) * np.exp(-t / .55) * .9; m = 1 + .6 * bp(noise(n, rng), 3, 22) * 12; y = a * size + b * np.clip(m, .1, 2.5)
    for _ in range(26): d = int(SR * rng.uniform(.25, 1.9)); q = min(n - d, int(.09 * SR)); f = rng.uniform(380, 1500); y[d:d + q] += .12 * np.sin(2 * np.pi * (f * t[:q] + f * 3 * t[:q] ** 2)) * np.exp(-t[:q] / .02)
    return (np.tanh(y * .8)).astype(np.float32)
def whoosh(rng, sec=.55, lo=300, hi=5200, up=True):
    n = int(SR * sec); t = np.linspace(0, 1, n); x = noise(n, rng); k = 10; out = np.zeros(n)
    for j in range(k): c = lo * (hi / lo) ** ((j + .5) / k); w = np.exp(-((t if up else 1 - t) - (j + .5) / k) ** 2 / .018); out += bp(x, c * .72, c * 1.4) * w
    return (out * np.sin(np.pi * t) ** 1.3 * .9).astype(np.float32)
def blip(f=880, d=.09, k=0.0): n = int(SR * (d * 5)); t = np.arange(n) / SR; return (np.sin(2 * np.pi * (f * t + k * t * t)) * np.exp(-t / d) * np.minimum(1, t / .003) * .5).astype(np.float32)
def tick(rng): n = int(SR * .03); return (bp(noise(n, rng), 1800, 7000) * np.exp(-np.arange(n) / SR / .004) * .7).astype(np.float32)
def crowd(rng, sec, mood='cheer', voices=70):
    """a crowd built from many formant-filtered voices"""
    n = int(sec * SR); t = np.arange(n) / SR; F = dict(cheer=[(760, 1180, 2600), (560, 1750, 2500), (660, 1050, 2500)], ooh=[(430, 850, 2300), (380, 800, 2200)], aww=[(640, 980, 2400)])[mood]; out = np.zeros((2, n)); 
    for v in range(voices):
        d = rng.uniform(.5, min(2.4, sec)); s = rng.uniform(-.1, max(.01, sec - d)); a, b = max(0, int(s * SR)), min(n, int((s + d) * SR)); m = b - a
        if m < 2000: continue
        u = np.linspace(0, 1, m); f0 = rng.choice([1, 1, 1.9]) * rng.uniform(130, 235); gl = dict(cheer=1 + .28 * np.sin(np.pi * u) + rng.uniform(-.1, .2) * u, ooh=1 + .30 * u, aww=1.12 - .38 * u)[mood]; ph = np.cumsum(f0 * gl * (1 + .012 * np.sin(2 * np.pi * rng.uniform(4.5, 6.5) * u * d))) / SR; x = 2 * (ph % 1) - 1 + .5 * rng.standard_normal(m); f = F[rng.integers(len(F))]; y = sum(bp(x, q * .86, q * 1.16, 1) * g for q, g in zip(f, (1, .7, .3))); y *= np.sin(np.pi * u) ** .6 * rng.uniform(.3, 1); out[:, a:b] += pan(y, rng.uniform(-.9, .9))
    if mood == 'cheer':
        for _ in range(int(sec * 95)): i = int(rng.uniform(0, n - 1500)); m = 1400; out[:, i:i + m] += pan(bp(noise(m, rng), rng.uniform(700, 1300), rng.uniform(2200, 4200), 1) * np.exp(-np.arange(m) / SR / .007) * rng.uniform(.5, 2.2), rng.uniform(-.9, .9))
    out = out / (np.sqrt((out ** 2).mean()) + 1e-6) * .16; return verb(out.astype(np.float32), 1.5, .5, 300, 5000)
def jets(tr, dur, rng, gain=1.0, ref=9.0):
    """continuous nitrogen noise from throttle, distance and time rate"""
    key = 'car' if 'car' in tr else 'sw'; S = tr[key]; S = S[:, None] if S.ndim == 2 else S; C = tr['cam_p'][:len(S)]; m = min(len(S), len(C), len(tr['time'])); S, C = S[:m], C[:m]; T = np.clip(S[..., 7:17], 0, 1) * (S[..., 7:17] > .04); live = 1 - (S[..., 28] == 1) * .0; thr = (T[..., :4].sum(-1) * 1.5 + T[..., 4:8].sum(-1) + .4 * T[..., 8:].sum(-1)) * live; d = np.linalg.norm(S[..., :3] - C[:, None], axis=-1); a = (thr / 4) * (ref / np.maximum(d, 4)); A = np.sqrt((a ** 2).sum(1)) if S.shape[1] > 1 else a[:, 0]
    if S.shape[1] > 60: A = A * .55
    rate = np.gradient(tr['time'][:m]) * FPS; n = int(dur * SR); x = np.arange(n) / SR * FPS; I = lambda y: np.interp(x, np.arange(m), y); A, br = I(np.minimum(A, 2.2)), I(np.clip(rate, .15, 1.2)); k = np.ones(400) / 400; A = np.convolve(A, k, 'same'); out = np.zeros((2, n), np.float32)
    for c in (0, 1): w = noise(n, rng); lo, mi, hi = bp(w, 45, 260), bp(w, 300, 1900), bp(w, 1900, 9500); rum = 1 + .35 * bp(noise(n, rng), 2, 16) * 14; out[c] = (lo * 1.5 * np.clip(rum, .2, 2) + mi * .75 * (.4 + .6 * br) + hi * .50 * np.clip(br, .1, 1) ** 1.6) * A * .30
    # directional panning for one car
    return np.tanh(out * gain).astype(np.float32)
def hits(tr, lim=14, thresh=3.5, gap=.05):
    """impacts from the recorded peak-contact column: [(shot time, strength 0..1, pan, wet)]"""
    key = 'car' if 'car' in tr else 'sw'; S = tr[key]; S = S[:, None] if S.ndim == 2 else S; m = min(len(S), len(tr['cam_p'])); S = S[:m]; pk = S[..., 29]; w = S[..., 30]; d = np.diff(pk, axis=0, prepend=pk[:1]); wd = np.diff(w, axis=0, prepend=w[:1]) ; E = []
    for f, i in np.argwhere(d > thresh): D = np.linalg.norm(S[f, i, :3] - tr['cam_p'][f]); q = tr['cam_q'][f]; w_, x_, y_, z_ = q; right = np.array([1 - 2 * (y_ * y_ + z_ * z_), 2 * (x_ * y_ + w_ * z_), 2 * (x_ * z_ - w_ * y_)]); p = float((S[f, i, :3] - tr['cam_p'][f]) @ right / D * 1.3); E.append((f / FPS, float(min(1, d[f, i] / 16) * min(1.2, 11 / max(D, 5))), p, S[f, i, 30] > .02))
    first = (w > .02) & (np.vstack([np.zeros_like(w[:1]), w[:-1]]) <= .02); W = [(f / FPS, float(min(1.2, 12 / np.linalg.norm(S[f, i, :3] - tr['cam_p'][f]))), 0.0) for f, i in np.argwhere(first)]
    E.sort(key=lambda e: -e[1]); K = []
    for e in E:
        if all(abs(e[0] - k[0]) > gap for k in K): K.append(e)
        if len(K) >= lim: break
    return K, W[:8]
