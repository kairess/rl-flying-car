"""512 cars take their places as pixels of a word, hold it, then run out of nitrogen. formation.py [text]"""
import sys, numpy as np, skia, torch; from scipy.optimize import linear_sum_assignment; from scipy.spatial import cKDTree; from sim import Sim; from levels import level; from record import load
T = sys.argv[1] if len(sys.argv) > 1 else '구독'; N = 512; fm = skia.FontMgr(); f = skia.Font(fm.matchFamilyStyle('Apple SD Gothic Neo', skia.FontStyle(800, 5, skia.FontStyle.kUpright_Slant)), 1000); w = f.measureText(T); s = skia.Surface(int(w) + 80, 1200); c = s.getCanvas(); c.clear(0xFF000000); c.drawString(T, 40, 950, f, skia.Paint(AntiAlias=True, Color=0xFFFFFFFF)); m = s.makeImageSnapshot().toarray()[..., 0] > 128; yy, xx = np.nonzero(m); m = m[yy.min():yy.max() + 1, xx.min():xx.max() + 1]; h_, w_ = m.shape; HT = 42.0; sc = HT / h_
def pts(dy, dz, rng=None):
    P = []
    for r, z in enumerate(np.arange(dz / 2, HT, dz)):
        for y in np.arange(dy / 2 + (r % 2) * dy / 2, w_ * sc, dy):
            i, j = int((HT - z) / sc), int(y / sc)
            if 0 <= i < h_ and 0 <= j < w_ and m[i, j]: P.append((y, z))
    return np.array(P)
k = 1.0; lo, hi = .5, 3.0
for _ in range(40): k = (lo + hi) / 2; n = len(pts(2.35 * k, 1.75 * k)); lo, hi = (k, hi) if n > N else (lo, k)
P = pts(2.35 * hi, 1.75 * hi); print('spacing', 2.35 * hi, 1.75 * hi, 'points', len(P), 'word', w_ * sc, 'x', HT)
while len(P) < N: P = np.concatenate([P, P[np.random.default_rng(0).choice(len(P), N - len(P), replace=False)] + .4])
P = P[:N]; goal = np.stack([np.zeros(N), P[:, 0] - w_ * sc / 2, P[:, 1] + 7.0], 1); ny = 32; gx = (np.arange(16) - 7.5) * 6.2; gy = (np.arange(32) - 15.5) * (w_ * sc * 1.02 / 32); S = np.stack(np.meshgrid(gx, gy, indexing='ij'), -1).reshape(-1, 2); cost = (S[:, None, 1] - goal[None, :, 1]) ** 2 + .02 * (S[:, None, 0]) ** 2; a, b = linear_sum_assignment(cost); goal = goal[b]; start = np.stack([S[:, 0], S[:, 1], np.zeros(N)], 1)
L = level('form'); L['bounds'] = (-400, 400, 400, 200); L['jit'] = (.05, .05, 0); L['yawjit'] = .01; sim = Sim(L, N, 4); sim.offsets(goal, start); net = load('../data/v5_form/last.pt'); o = sim.reset(); buf = np.zeros((N, 4, 32), np.float32); R = []
for t in range(30 * 13):
    with torch.no_grad(): act = net.pi(net.norm(torch.from_numpy(o))).numpy()
    o, r, st = sim.step(act, buf, 2); R.append(buf.transpose(1, 0, 2).copy())
R = np.concatenate(R); np.savez('../data/fl/form.npz', rec=R, hz=120, goal=goal, start=start); e = np.linalg.norm(R[..., :3] - goal, axis=-1)
for t in range(0, 13): print(t, 'err med %.2f p95 %.2f' % (np.median(e[t * 120]), np.percentile(e[t * 120], 95)), 'fuel %.0f' % R[t * 120, :, 25].mean(), 'z %.1f' % R[t * 120, :, 2].mean())
