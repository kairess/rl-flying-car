import ctypes as C, os
import numpy as np
from levels import level
_l = C.CDLL(os.path.join(os.path.dirname(__file__), '..', 'sim', os.environ.get('FLYSIM', 'libflysim.dylib')))
_l.fs_create.restype = C.c_void_p
dp = lambda a: np.ascontiguousarray(a, np.float64).ctypes.data_as(C.POINTER(C.c_double))
fp = lambda a: a.ctypes.data_as(C.POINTER(C.c_float))
P = C.c_void_p; F = C.c_double; I = C.c_int
NOBS, NACT, NREC = _l.fs_nobs(), _l.fs_nact(), 32


class Sim:
    def __init__(s, name, n, seed=0):
        s.L = L = level(name) if isinstance(name, str) else name; s.n = n; s.h = P(_l.fs_create(n, seed)); h = s.h
        _l.fs_start(h, dp(L['start']), dp(L['jit']), F(L['yaw']), F(L['yawjit']))
        b = L['bounds']; _l.fs_bounds(h, F(b[0]), F(b[1]), F(b[2]), F(b[3]), I(L['fan']), I(L['drive']))
        for c, hs, yaw in L['boxes']: _l.fs_box(h, dp(c), dp(hs), F(yaw))
        for c, yaw, ht, hw, hh, poly in L['walls']: _l.fs_wall(h, dp(c), F(yaw), F(ht), F(hw), F(hh), dp(poly[:, 0]), dp(poly[:, 1]), I(len(poly)))
        if L['ramp']: r = L['ramp']; _l.fs_ramp(h, F(r['x0']), F(r['R']), F(r['th']), F(r['L']), F(r['hw']), F(r['tk']))
        if L['pool']: p = L['pool']; _l.fs_pool(h, *[F(p[k]) for k in ('x0', 'x1', 'y0', 'y1', 'depth', 'level')])
        for g in L['gates']: _l.fs_gate(h, dp(g))
        for k, v in L['rc'].items(): _l.fs_rc(h, I(k), F(v))
        s.obs = np.zeros((n, NOBS), np.float32); s.rew = np.zeros(n, np.float32); s.st = np.zeros(n, np.int32); s.T = int(round(L['T'] * 30))

    def offsets(s, goal, start):
        for i in range(s.n): _l.fs_offsets(s.h, I(i), dp(goal[i]), dp(start[i]))

    def reset(s): _l.fs_reset(s.h, fp(s.obs)); s.st[:] = 0; return s.obs

    def step(s, act, rec=None, every=4):
        act = np.ascontiguousarray(act, np.float32)
        _l.fs_step(s.h, fp(act), fp(s.obs), fp(s.rew), s.st.ctypes.data_as(C.POINTER(C.c_int32)), fp(rec) if rec is not None else None, I(every))
        return s.obs, s.rew, s.st

    def info(s): o = np.zeros((s.n, 8), np.float32); _l.fs_info(s.h, fp(o)); return o

    def setstate(s, i, st): _l.fs_setstate(s.h, I(i), dp(st))

    def sdf(s, p): p = np.asarray(p, np.float64).reshape(-1, 3); o = np.zeros(len(p)); _l.fs_sdf(s.h, dp(p), I(len(p)), o.ctypes.data_as(C.POINTER(C.c_double))); return o
