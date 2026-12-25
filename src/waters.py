"""Pool water for the show shots: waters.py name flight car,car,... t1"""
import sys, os, numpy as np, shutil; sys.path.insert(0, '../blender'); from water import Pool; from fluid import rotm; import levels as LV
P = LV.SHOW_POOL; rng = np.random.default_rng(1); B = np.concatenate([np.stack([rng.uniform(-2.0, 2.45, 90), rng.uniform(-.98, .98, 90), rng.uniform(-.34, .15, 90)], 1), np.stack([rng.uniform(-1.6, 1.0, 40), rng.uniform(-.6, .6, 40), rng.uniform(.15, .74, 40)], 1)])
def job(name, fl, cars, t1, hz=60):
    z = np.load(f'../data/fl/{fl}.npz'); H = int(z['hz']); R = z['rec'][::H // hz][:int(t1 * hz) + 1][:, cars]; M = rotm(R[..., 3:7]); X = np.einsum('tnij,kj->tnki', M, B) + R[..., None, :3]; V = np.gradient(X, 1 / hz, axis=0); W = Pool(P['x0'], P['x1'], P['y0'], P['y1'], P['level']); out = f'../data/water/{name}'; shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
    for _ in range(90): W.step(1 / hz)
    m = 0
    for t in range(len(R)): W.step(1 / hz, X[t].reshape(-1, 3), V[t].reshape(-1, 3)); f = W.frame(); m = max(m, len(f['P'])); np.savez(f'{out}/{t:04d}.npz', **f)
    print(name, len(R), 'frames, max drops', m, 'max wave', float(np.abs(W.z).max()))
if __name__ == '__main__':
    J = {'s2a': ('show_g6', [23], 6), 's2b': ('show_g1', list(range(3, 27, 2)), 6), 's3': ('show_g6', [2], 9), 'calm': ('show_hero', [0], .3), 'o3c': ('show_g1', [40, 52, 61], 5)}
    for n in sys.argv[1:] or J: job(n, *J[n])
