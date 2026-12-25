"""Single source of truth for every level: used by the simulator, the trainer and the Blender scenes."""
import math
import numpy as np

PASS, HOLD, LAND = 0, 1, 2
CG_H = 0.42            # height of the centre of gravity when parked
CAR_MID_Z = 0.21       # centre of the car's height, measured from the CG
RAMP = dict(x0=0.0, R=9.0, th=math.radians(157), L=5.0, hw=2.7, tk=0.45)

# front silhouette (y, z) relative to the CG, wheels included
SIL = np.array([[-1.0, -0.42], [1.0, -0.42], [1.03, 0.12], [1.0, 0.40], [0.66, 0.76], [-0.66, 0.76], [-1.0, 0.40], [-1.03, 0.12]])


def silhouette(margin):
    """Silhouette grown outwards by `margin` metres."""
    n = len(SIL); out = []
    for i in range(n):
        a, b, c = SIL[i - 1], SIL[i], SIL[(i + 1) % n]
        e1, e2 = (b - a) / np.linalg.norm(b - a), (c - b) / np.linalg.norm(c - b)
        n1, n2 = np.array([e1[1], -e1[0]]), np.array([e2[1], -e2[0]])
        h = n1 + n2; h /= np.linalg.norm(h); out.append(b + h * margin / max(0.35, h @ n1))
    return np.array(out)


def hole(margin, y, z, roll):
    c, s = math.cos(roll), math.sin(roll); p = silhouette(margin)
    return np.stack([p[:, 0] * c - p[:, 1] * s + y, p[:, 0] * s + p[:, 1] * c + z], 1)


def gate(t, p, yaw=0, pitch=0, roll=0, tol=1.0, hold=1.0, v=0, watt=4.0):
    return [t, *p, yaw, pitch, roll, tol, hold, v, watt]


def ramp_pose(th, off=CG_H, s=0.0):
    """CG position and pitch on the ramp at arc angle th (then s metres along the straight end)."""
    R = RAMP['R']; r = R - off
    return (RAMP['x0'] + r * math.sin(th) + s * math.cos(th), 0.0, R - r * math.cos(th) + s * math.sin(th)), -th


# lineup for the kickflip: name, x, (length along y, width along x, height)
LINEUP = [('sedan_blue', -9.0, (4.7, 1.9, 1.45)), ('sedan_red', -4.7, (4.75, 1.95, 1.62)), ('semi', 0.0, (6.4, 2.5, 3.9)),
          ('pickup', 4.9, (5.7, 2.05, 1.85)), ('cab_gold', 9.2, (4.4, 1.85, 1.35))]

BUILD = dict(gap=1.72, depth=6.0, w=13.0, h=30.0)
W_T = 0.45   # wall half thickness
SHOW_WALLS = [dict(x=0.0, y=0.0, z=3.3, roll=0.0), dict(x=15.0, y=0.9, z=5.0, roll=math.pi / 2), dict(x=30.0, y=-0.6, z=4.6, roll=math.pi)]
SHOW_HW, SHOW_HH, SHOW_MARGIN = 5.5, 4.5, 0.32
SHOW_POOL = dict(x0=-9.0, x1=39.0, y0=-9.0, y1=9.0, depth=2.6, level=-0.35)
PARK_SLOT = 5.5


def level(name):
    L = dict(name=name, boxes=[], walls=[], ramp=None, pool=None, gates=[], start=(0, 0, 0), jit=(0, 0, 0), yaw=0, yawjit=0,
             bounds=(-60, 60, 30, 30), fan=0, drive=1, T=7.0, rc={})
    if name == 'hover':
        L.update(jit=(.25, .25, 0), yawjit=.15, bounds=(-40, 40, 40, 30), T=7.0, drive=0)
        L['gates'] = [gate(HOLD, (0, 0, 4.0), tol=.7, hold=2.0), gate(LAND, (0, 0, CG_H), tol=1.6)]
    elif name == 'form':   # hover with a personal target up to ~35 m away
        L.update(jit=(.2, .2, 0), yawjit=.1, bounds=(-90, 90, 90, 70), T=7.5, drive=0)
        L['gates'] = [gate(HOLD, (0, 0, 0), tol=.8, hold=30.0, watt=8)]
    elif name == 'ramp':
        R = RAMP; L['ramp'] = R
        L.update(start=(-26, 0, 0), jit=(1.5, .5, 0), yawjit=.02, bounds=(-60, 14, 16, 34), fan=1, T=9.0)
        p1, a1 = ramp_pose(math.radians(8)); p2, a2 = ramp_pose(math.radians(80)); p3, a3 = ramp_pose(R['th'], s=R['L'] - 1.2)
        L['gates'] = [gate(PASS, p1, pitch=a1, tol=1.2, v=17), gate(PASS, p2, pitch=a2, tol=1.2, v=14), gate(PASS, p3, pitch=a3, tol=1.2, v=9),
                      gate(LAND, (-24, 0, CG_H), yaw=math.pi, tol=8.0, watt=12)]; L['rc'] = {5: .8, 12: .11}
    elif name in ('flip', 'flipram'):      # flipram: the scoring mistake shown in the film - points for getting closer to the landing target
        for _, x, (l, w, h) in LINEUP: L['boxes'].append(((x, 0, h / 2), (w / 2, l / 2, h / 2), 0))
        L.update(start=(-25, 0, 0), jit=(1.0, .5, 0), yawjit=.03, bounds=(-60, 110, 16, 26), T=8.0)
        # five gates, 81 degrees apart: with only three the shortest way to the next attitude was to roll back
        L['gates'] = [gate(PASS, (x, 0, z), roll=r * math.pi, tol=1.6, watt=4, v=16) for x, z, r in ((-10, 5.7, .20), (-5, 7.5, .65), (0, 8.2, 1.10), (5, 7.7, 1.55), (10, 6.2, 1.95))] + [gate(LAND, (38, 0, CG_H), tol=40.0, watt=9)]; L['rc'] = {6: 18, 11: 12, 12: .11, 13: .05, 14: 1.2}
        if name == 'flipram': L['gates'][-1] = gate(LAND, (27, 0, CG_H), tol=3.0, watt=.3); L['rc'].update({15: 8.0, 9: 0.0, 11: 1})
    elif name == 'gap':
        B = BUILD; g2, d2 = B['gap'] / 2, B['depth'] / 2
        for s in (-1, 1): L['boxes'].append(((0, s * (g2 + B['w'] / 2), B['h'] / 2), (d2, B['w'] / 2, B['h'] / 2), 0))
        L.update(start=(-34, 0, 0), jit=(1.0, .5, 0), yawjit=.03, bounds=(-60, 110, 20, 26), T=8.0)
        y = CAR_MID_Z   # car on its side: shift so the body, not the CG, is centred
        L['gates'] = [gate(PASS, (-d2 - 2.6, y, 5.0), roll=math.pi / 2, tol=.35, v=17, watt=7), gate(PASS, (0, y, 5.2), roll=math.pi / 2, tol=.3, v=17, watt=7),
                      gate(PASS, (d2 + 2.2, y, 5.0), roll=math.pi / 2, tol=.35, v=17, watt=7), gate(LAND, (40, 0, CG_H), tol=40.0, watt=9)]; L['rc'] = {11: 12, 12: .11}
    elif name == 'show':
        for w in SHOW_WALLS:
            pz = hole(SHOW_MARGIN, w['y'], w['z'], w['roll']) - np.array([0, SHOW_HH])
            L['walls'].append(((w['x'], 0, SHOW_HH), 0, W_T, SHOW_HW, SHOW_HH, pz))
            L['gates'].append(gate(PASS, (w['x'] - .3, w['y'], w['z']), roll=w['roll'], tol=.35, v=20, watt=6))
        L['pool'] = SHOW_POOL
        L.update(start=(-22, 0, 0), jit=(1.0, .5, 0), yawjit=.03, bounds=(-60, 130, 14, 22), T=8.5)
        L['gates'].append(gate(LAND, (62, 0, CG_H), tol=40.0, watt=9)); L['rc'] = {11: 12, 12: .11}
    elif name == 'park':
        off = PARK_SLOT / 2 + 4.7 / 2
        for k in (-2, -1, 1, 2): L['boxes'].append(((off * k if abs(k) == 1 else k / 2 * (off + 5.6), 0, .72), (2.35, .93, .72), 0))
        L['boxes'].append(((0, 3.35, .08), (30, 2.0, .08), 0))   # kerb and pavement
        L.update(start=(-15, -4.2, 0), jit=(1.2, .4, 0), yawjit=.05, bounds=(-40, 30, 16, 16), T=8.0)
        L['gates'] = [gate(HOLD, (-.33, 0, 3.4), tol=.70, hold=.3, watt=5), gate(LAND, (-.33, 0, CG_H), tol=.55, watt=3)]; L['rc'] = {11: 12, 12: .11}
    else:
        raise KeyError(name)
    return L


LEVELS = ['hover', 'ramp', 'flip', 'gap', 'show', 'park', 'form']
