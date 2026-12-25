"""Physics sanity checks: each one compares the simulator with a number worked out by hand."""
import numpy as np, time, math
from sim import Sim, NACT
from levels import level, ramp_pose, RAMP
ok = lambda n, c, m='': print(('PASS ' if c else 'FAIL ') + n, m)
idle = np.full((1, NACT), -1.5, np.float32); idle[:, 10] = 0
def roll(s, a, n, every=8):
    out = []
    for _ in range(n): r = np.zeros((s.n, 8 // every, 32), np.float32); s.step(a, r, every); out.append(r[0])
    return np.concatenate(out)
s = Sim('hover', 1); s.reset(); r = roll(s, idle, 60); ok('parked car rests at CG height', abs(r[-1, 2] - .42) < .02, f'{r[-1,2]:.3f} m'); ok('parked car does not creep', abs(r[-1, 0] - r[20, 0]) < .01)
s.reset(); s.setstate(0, [0, 0, 20, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 300]); r = roll(s, idle, 30); ok('free fall 1 s', abs(20 - r[-1, 2] - 4.9) < .15, f'{20-r[-1,2]:.2f} m')
h = (2000 * 9.81 / 48000 - .4) / .6; a = idle.copy(); a[:, 4:8] = h; s.reset(); s.setstate(0, [0, 0, 10, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 300]); r = roll(s, a, 150); used = 300 - r[29, 25]; ok('hover burns F/(Isp g)', abs(used - 36.4) < 2.5, f'{used:.1f} kg in 1 s; hover time {300/36.4:.1f} s')
a = idle.copy(); a[:, :4] = 1.5; s.reset(); s.setstate(0, [0, 0, 20, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 300]); r = roll(s, a, 15); acc = (r[-1, 31] ** 2 - (.5 * 9.81) ** 2) ** .5 / .5; ok('rear nozzles give about 4 g', 30 < acc < 45, f'{acc/9.81:.2f} g')
s.reset(); s.setstate(0, [0, 0, 15, 1, 0, 0, 0, 0, 0, 0, 2, 1, .5, 300]); E = []
r = roll(s, idle, 20); ok('quaternion stays unit', abs(np.linalg.norm(r[-1, 3:7]) - 1) < 1e-4)
s = Sim('ramp', 1); s.reset(); p, a0 = ramp_pose(RAMP['th'], s=2.0); f = idle.copy(); f[:, 11] = 1.5; f[:, 10] = -1; q = [math.cos(a0 / 2), 0, math.sin(a0 / 2), 0]
s.setstate(0, [*p, *q] + [0] * 6 + [300]); r = roll(s, f, 60); ok('fans hold the car upside down', r[-1, 2] > 17, f'z={r[-1,2]:.2f}')
s.reset(); s.setstate(0, [*p, *q] + [0] * 6 + [300]); off = f.copy(); off[:, 11] = -1.5; r = roll(s, off, 90); ok('without fans it falls', r[-1, 2] < 2, f'z={r[-1,2]:.2f}')
s = Sim('gap', 1); w = s.sdf([[0, 0, 5], [0, .86, 5], [0, 3, 5], [-5, 5, 5]]); ok('gap distance field', abs(w[0] - .86) < 1e-6 and abs(w[1]) < 1e-6 and w[2] < 0 and abs(w[3] - 2) < 1e-6, w.round(3))
s = Sim('show', 1); w = s.sdf([[0, 0, 3.3], [0, 4, 3.3], [0, 0, 8]]); ok('hole is empty, wall is solid', w[0] > .5 and w[1] < 0 and w[2] < 0, w.round(3))
s = Sim('show', 512); s.reset(); t = time.time(); rng = np.random.default_rng(0)
for _ in range(240): s.step(rng.normal(0, .6, (512, NACT)))
dt = time.time() - t; ok('finite', np.isfinite(s.obs).all()); print(f'512 cars x 240 steps in {dt:.2f} s = {512*240*8/dt/1e6:.1f} M physics steps/s'); print('status', np.bincount(s.st, minlength=3))
