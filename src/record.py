"""Fly a saved brain and store everything Blender needs. rec per frame: pos3 quat4 thr10 comp4 spin4 fuel fan gate status peak wet speed"""
import numpy as np, torch, os, sys, argparse
from sim import Sim, NACT
from train import Net

def load(path):
    net = Net(); sd = torch.load(path); net.load_state_dict({k: v.float() for k, v in sd.items()}); return net

def fly(level, ck, n, seed=0, hz=60, greedy=False, T=None, off=None, std=None, extra=0):
    torch.set_num_threads(4); sim = Sim(level, n, seed); net = load(ck); rng = np.random.default_rng(seed); sd = net.logstd.exp().detach().numpy() if std is None else std
    if off is not None: sim.offsets(*off)
    T = (T or sim.T) + extra; every = 240 // hz; per = 8 // every; out = np.zeros((T * per, n, 32), np.float32); buf = np.zeros((n, per, 32), np.float32); o = sim.reset(); acts = np.zeros((T, n, NACT), np.float32); ob = np.zeros((T, n, o.shape[1]), np.float32); R = np.zeros((T, n), np.float32)
    for t in range(T):
        ob[t] = o
        with torch.no_grad(): a = net.pi(net.norm(torch.from_numpy(o))).numpy()
        if not greedy: a = a + sd * rng.standard_normal(a.shape).astype(np.float32)
        acts[t] = a; o, r, st = sim.step(a, buf, every); R[t] = r; out[t * per:(t + 1) * per] = buf.transpose(1, 0, 2)
    return dict(rec=out, act=acts, obs=ob, rew=R, st=st.copy(), info=sim.info(), hz=hz)

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('level'); p.add_argument('ck'); p.add_argument('--n', type=int, default=512); p.add_argument('--seed', type=int, default=5); p.add_argument('--greedy', action='store_true'); a = p.parse_args()
    r = fly(a.level, a.ck, a.n, a.seed, greedy=a.greedy); print(a.level, os.path.basename(a.ck), 'dead/ok', np.bincount(r['st'], minlength=3), 'gates', np.bincount(r['info'][:, 3].astype(int)), 'fuel', r['rec'][-1, :, 25].mean().round(1), 'peak', np.median(r['info'][:, 5]).round(2))
