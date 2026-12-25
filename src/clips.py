"""Four recordings that flights.py cannot make with one call: picked flights and one look inside the network. clips.py [n2 fuel_net gap_jam f2mix]
Run flights.py first. gap_jam needs the dense collision build: FLYSIM=libflysim_dense.dylib clips.py gap_jam"""
import sys, numpy as np, torch
from flights import OUT, ck
from levels import level
from record import fly, load
from sim import Sim

def n2(out):
    """a hover flight that goes well for a while and then falls: its rewards pop up on screen"""
    best = None
    for g in (40, 50, 55, 60):
        r = fly('hover', ck('v5_hover', g), 256, seed=9, hz=60); rew = r['rew'] * 100; dead = r['rec'][..., 28] == 1; td = np.where(dead.any(0), dead.argmax(0) / 60, 99)
        pos = np.array([rew[:int(max(1, td[i] * 30 - 1)), i].sum() if td[i] < 20 else 0 for i in range(256)]); top = r['rec'][..., 2].max(0)
        s = sorted([i for i in range(256) if 2.2 < td[i] < 3.0], key=lambda i: -(pos[i] + top[i] * 10))[:1]
        if s and (best is None or pos[s[0]] > best[0]): best = (pos[s[0]], g, s[0], r)
    p, g, i, r = best; np.savez(out + 'n2', rec=r['rec'][:, i:i + 1], hz=60, rew=r['rew'][:, i:i + 1], car=0, gen=g)

def fuel_net(out):
    """the same flight as 'fuel', with everything the network sees, thinks and does"""
    L = level('form'); L['gates'][0][3] = 0; s = Sim(L, 1, 3); s.offsets(np.array([[0, 0, 11.]]), np.zeros((1, 3))); net = load(ck('v5_form', 0)); o = s.reset(); buf = np.zeros((1, 8, 32), np.float32); O, H1, H2, A = [], [], [], []
    for t in range(30 * 13):
        with torch.no_grad(): x = net.norm(torch.from_numpy(o)); h1 = net.pi[1](net.pi[0](x)); h2 = net.pi[3](net.pi[2](h1)); a = net.pi[4](h2).numpy()
        O.append(o[0].copy()); H1.append(h1[0].numpy()); H2.append(h2[0].numpy()); A.append(a[0]); o, r, st = s.step(a, buf, 1)
    np.savez(out + 'fuel_net', obs=np.array(O), h1=np.array(H1), h2=np.array(H2), act=np.array(A), **{f'w{k}': net.pi[2 * k].weight.detach().numpy() for k in range(3)})

def gap_jam(out):
    """cars that hit the edge of the gap while almost level, and stay stuck there"""
    best, keep, hz = [], {}, 60
    for g in (4, 5, 6, 7, 8, 10, 12):
        N = 1024; start, goal = np.zeros((N, 3)), np.zeros((N, 3)); goal[:, 1] = np.random.default_rng(g).uniform(1.0, 4.5, N); r = fly('gap', ck('v5_gap', g), N, 5, hz, off=(goal, start))['rec']
        p = r[..., :3]; v = np.gradient(p, 1 / hz, axis=0); up = 1 - 2 * (r[..., 4] ** 2 + r[..., 5] ** 2); dv = np.linalg.norm(v[4:] - v[:-4], axis=-1)
        for i in range(N):
            q = np.flatnonzero((dv[:, i] > 5) & (p[2:-2, i, 0] > -8) & (p[2:-2, i, 0] < 3))
            if not len(q): continue
            j = int(q[0]); a = p[j + 18:j + 110, i]
            if abs(p[j, i, 1]) < .3 and up[j, i] > .93 and len(a) >= 90: best.append((round(float(np.linalg.norm(a - a.mean(0), axis=1).max()), 2), g, i, a.mean(0).round(1)[2])); keep[g, i] = r[:, i].copy()
    best.sort(key=lambda b: b[:3]); high = [b for b in best if b[3] > 1.6]; np.savez(out + 'gap_jam', rec=np.stack([keep[b[1], b[2]] for b in best[:12] + high[:14]], 1), hz=60.0)

def f2mix(out):
    """nine early kickflip failures in one picture"""
    pick = [('flip_g1', [95, 85, 34, 38]), ('flip_g2', [106, 90, 8]), ('flip_g12', [114, 40])]; L = [np.load(f'{OUT}{n}.npz')['rec'] for n, _ in pick]; m = min(map(len, L)); np.savez(out + 'f2mix', rec=np.concatenate([z[:m, c] for z, (_, c) in zip(L, pick)], 1), hz=60.0)

if __name__ == '__main__':
    for n in sys.argv[1:] or ('n2', 'fuel_net', 'gap_jam', 'f2mix'): globals()[n](OUT); print(n, 'done', flush=True)
