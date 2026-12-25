"""PPO with honest generations: N cars start together, everybody flies until the clock runs out, then one update."""
import argparse, json, os, sys, time, math, copy
import numpy as np, torch, torch.nn as nn
from sim import Sim, NOBS, NACT; from levels import level

class Net(nn.Module):
    def __init__(s, h=256):
        super().__init__()
        def mlp(o, g): 
            m = nn.Sequential(nn.Linear(NOBS, h), nn.ELU(), nn.Linear(h, h), nn.ELU(), nn.Linear(h, o))
            for l in m: 
                if isinstance(l, nn.Linear): nn.init.orthogonal_(l.weight, 2 ** .5); nn.init.zeros_(l.bias)
            nn.init.orthogonal_(m[-1].weight, g); return m
        s.pi, s.v = mlp(NACT, .01), mlp(1, 1.0); s.logstd = nn.Parameter(torch.full((NACT,), -0.5))
        s.register_buffer('mu', torch.zeros(NOBS)); s.register_buffer('var', torch.ones(NOBS)); s.register_buffer('cnt', torch.tensor(1e-3))
    def norm(s, o): return ((o - s.mu) / (s.var.sqrt() + 1e-2)).clamp(-8, 8)
    def upd(s, o):
        m, v, n = o.mean(0), o.var(0, unbiased=False), len(o); d = m - s.mu; t = s.cnt + n
        s.var.copy_((s.var * s.cnt + v * n + d * d * s.cnt * n / t) / t); s.mu.add_(d * n / t); s.cnt.copy_(torch.clamp(t, max=3e7))

def rollout(sim, net, seed=None, greedy=False, off=None):
    if off is not None: sim.offsets(*off)
    T, n = sim.T, sim.n; O = np.zeros((T + 1, n, NOBS), np.float32); A = np.zeros((T, n, NACT), np.float32); R = np.zeros((T, n), np.float32); M = np.zeros((T + 1, n), bool); 
    o = sim.reset(); std = net.logstd.exp().detach().numpy(); live = np.ones(n, bool); D = np.zeros((T, n), bool)
    for t in range(T):
        O[t] = o; M[t] = live
        with torch.no_grad(): a = net.pi(net.norm(torch.from_numpy(O[t]))).numpy()
        if not greedy: a = a + std * np.random.standard_normal(a.shape).astype(np.float32)
        A[t] = a; o, r, st = sim.step(a); R[t] = r * live; live = st == 0; D[t] = ~live
    O[T] = o; M[T] = live; return O, A, R, M, D

def main():
    p = argparse.ArgumentParser(); p.add_argument('--level', required=True); p.add_argument('--gens', type=int, default=1000); p.add_argument('--n', type=int, default=512)
    p.add_argument('--init'); p.add_argument('--out'); p.add_argument('--seed', type=int, default=1); p.add_argument('--lr', type=float, default=5e-4); p.add_argument('--threads', type=int, default=3); p.add_argument('--ent', type=float, default=.002)
    p.add_argument('--std', type=float, default=None); p.add_argument('--gamma', type=float, default=.99); p.add_argument('--minutes', type=float, default=1e9); p.add_argument('--dev', default='mps'); p.add_argument('--until', type=float, default=2, help='stop after ten generations in a row with this success rate'); p.add_argument('--rc', nargs='*', default=[], help='override reward constants, e.g. 12=0 (see rc in levels.py)')
    a = p.parse_args(); torch.set_num_threads(a.threads); torch.manual_seed(a.seed); np.random.seed(a.seed); rng = np.random.default_rng(a.seed)
    out = a.out or f'../data/{a.level}'; os.makedirs(out + '/ck', exist_ok=True); L = level(a.level); L['rc'].update({int(k): float(v) for k, v in (q.split('=') for q in a.rc)}); sim = Sim(L, a.n, a.seed); cpu = Net(); net = Net()
    if a.init: net.load_state_dict(torch.load(a.init)); net.cnt.fill_(2e6)
    if a.std is not None: net.logstd.data.fill_(math.log(a.std))
    dev = torch.device(a.dev); net.to(dev)
    opt = torch.optim.Adam(net.parameters(), lr=a.lr, eps=1e-5); lr = a.lr; log = open(out + '/log.jsonl', 'w'); t0 = time.time(); won = 0
    ngate = len(sim.L['gates'])
    for g in range(1, a.gens + 1):
        if g <= 60 or g % 5 == 0: torch.save({k: v.cpu().half() if v.dtype == torch.float32 and k not in ('cnt', 'mu', 'var') else v.cpu() for k, v in net.state_dict().items()}, f'{out}/ck/{g:05d}.pt')
        off = None
        if a.level == 'form':
            go = np.stack([rng.uniform(-22, 22, a.n), rng.uniform(-22, 22, a.n), rng.uniform(3, 40, a.n)], 1); off = (go, np.zeros((a.n, 3)))
        cpu.load_state_dict(net.state_dict()); O, A, R, M, D = rollout(sim, cpu, off=off); T, n = R.shape; inf = sim.info(); st = sim.st.copy()
        ot = torch.from_numpy(O.reshape(-1, NOBS)); cpu.upd(ot[torch.from_numpy(M.reshape(-1))]); ot = ot.to(dev); [getattr(net, b).copy_(getattr(cpu, b)) for b in ('mu', 'var', 'cnt')]
        with torch.no_grad(): V = net.v(net.norm(ot)).view(T + 1, n).cpu().numpy()
        adv = np.zeros((T, n), np.float32); gae = np.zeros(n, np.float32)
        for t in range(T - 1, -1, -1):
            nt = (~D[t]).astype(np.float32); d = R[t] + a.gamma * V[t + 1] * nt - V[t]; gae = d + a.gamma * .95 * nt * gae; adv[t] = gae
        m = torch.from_numpy(M[:T].reshape(-1)); obs = net.norm(ot[:T * n][m.to(dev)]); act = torch.from_numpy(A.reshape(-1, NACT))[m].to(dev); ad = torch.from_numpy(adv.reshape(-1))[m].to(dev); ret = ad + torch.from_numpy(V[:T].reshape(-1).copy())[m].to(dev)
        ad = (ad - ad.mean()) / (ad.std() + 1e-6); N = len(ad)
        with torch.no_grad(): mu0 = net.pi(obs); ls0 = net.logstd.clone(); lp0 = (-.5 * ((act - mu0) / ls0.exp()) ** 2 - ls0).sum(1)
        mb = max(1024, min(8192, N // 6)); kls = []; stop = False
        for ep in range(5):
            pm = torch.randperm(N, device=dev); rv = ret.var() + 1e-3
            for i in range(0, N - mb // 2, mb):
                j = pm[i:i + mb]; mu = net.pi(obs[j]); ls = net.logstd; lp = (-.5 * ((act[j] - mu) / ls.exp()) ** 2 - ls).sum(1); r = (lp - lp0[j]).clamp(-10, 10).exp()
                pl = -torch.min(r * ad[j], r.clamp(.8, 1.2) * ad[j]).mean(); vl = (net.v(obs[j]).squeeze(1) - ret[j]).pow(2).mean()
                loss = pl + .5 * vl / rv - a.ent * ls.sum() + 1e-3 * (mu.abs() - 1.5).clamp(min=0).pow(2).sum(1).mean()
                opt.zero_grad(); loss.backward(); gn = nn.utils.clip_grad_norm_(net.parameters(), 1.0); good = torch.isfinite(gn).float(); [q.grad.nan_to_num_(0, 0, 0).mul_(good) for q in net.parameters() if q.grad is not None]; opt.step(); net.logstd.data.clamp_(-1.9, 0.0)
                with torch.no_grad(): kl = (ls0 * -1 + ls + (ls0.exp() ** 2 + (mu0[j] - mu) ** 2) / (2 * ls.exp() ** 2) - .5).sum(1).mean(); kls.append(kl)
            kc = torch.stack(kls[-6:]).mean().item()
            if kc > .04: break
        k = torch.stack(kls).mean().item(); lr = max(5e-5, lr / 1.3) if k > .025 else min(1.2e-3, lr * 1.15) if k < .010 else lr
        for q in opt.param_groups: q['lr'] = lr
        gates = np.where(st == 2, ngate, inf[:, 3]); rec = dict(gen=g, ret=float(R.sum(0).mean()), success=float((st == 2).mean()), crash=float((st == 1).mean()), gate=float(gates.mean()), gmax=int(gates.max()), life=float(M[:T].sum(0).mean() / 30), z=float(inf[:, 2].mean()), std=float(net.logstd.detach().exp().mean()), hist=np.bincount(gates.astype(int), minlength=ngate + 1).tolist(), t=round(time.time() - t0, 1))
        log.write(json.dumps(rec) + '\n'); log.flush()
        if g % 25 == 0 or g < 4: print(a.level, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in rec.items()}, flush=True)
        if g % 100 == 0 or g == a.gens: torch.save({k: v.cpu() for k, v in net.state_dict().items()}, f'{out}/last.pt')
        won = won + 1 if rec['success'] >= a.until else 0
        if won >= 10: torch.save({k: v.cpu() for k, v in net.state_dict().items()}, f'{out}/last.pt'); print('done at generation', g); break
        if (time.time() - t0) / 60 > a.minutes: torch.save({k: v.cpu() for k, v in net.state_dict().items()}, f'{out}/last.pt'); print('time limit'); break
if __name__ == '__main__': main()
