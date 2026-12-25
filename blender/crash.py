"""Weight for the crashes that are watched closely: a dented body, a lost wheel, rolling debris, scrape marks and the data for the dust.
Everything is triggered by the recorded motion: where and when the body really hits, and how fast."""
from common import *
from env import mesh
G = 9.81
PTS = np.array([[x, y, z] for x in (2.2, -1.95) for y in (.88, -.88) for z in (-.28, .12)] + [[.35, .5, .74], [.35, -.5, .74], [-.6, .45, .74], [-.6, -.45, .74], [-1.7, .8, .44], [-1.7, -.8, .44], [2.2, 0, -.2], [-1.95, 0, .3]], float)
def qm(q): w, x, y, z = q; return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])
def hits(R, hz, thr=4.5, gap=.16, upto=None):
    """[(time, world point, dv vector, body-frame point)] of the hard hits in one car's recording"""
    P = R[:, :3].astype(float); V = np.gradient(P, 1 / hz, axis=0); k = max(2, int(.03 * hz)); dv = np.zeros_like(V); dv[k:-k] = V[2 * k:] - V[:-2 * k]; a = np.linalg.norm(dv + [0, 0, G * 2 * k / hz], axis=1); out = []; last = -9
    for i in np.flatnonzero((a > thr) & (a >= np.roll(a, 1)) & (a >= np.roll(a, -1))):
        t = i / hz
        if t - last < gap or (upto and t > upto): continue
        M = qm(R[i, 3:7]); W = PTS @ M.T; d = dv[i] / (np.linalg.norm(dv[i]) + 1e-9); j = np.argsort(W @ -d)[-3:]; c = PTS[j].mean(0); out.append((t, P[i] + M @ c, dv[i], c, M.T @ d)); last = t
    return out
def dent(me, H, depth=.075, seed=0):
    """copies the body mesh and gives it one shape key per hit"""
    me = me.copy(); n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); rng = np.random.default_rng(seed); ob_keys = []
    def noise3(p, f): o = np.zeros(len(p)); [o.__iadd__(np.sin(p @ rng.normal(0, f, 3) + rng.uniform(0, 6.28))) for _ in range(5)]; return o / 5
    for t, _, dv, c, d in H:
        sp = min(1.6, np.linalg.norm(dv) / 14); r = .75 + .75 * sp; q = np.linalg.norm((co - c) * [.8, 1, 1.1], axis=1); w = np.clip(1 - q / r, 0, 1); w = w * w * (3 - 2 * w); amp = min(.34, depth * 2.4 * sp + .05); fold = np.stack([noise3(co, 7) for _ in range(3)], 1) * .055 * sp + np.stack([noise3(co, 19) for _ in range(3)], 1) * .018 * sp
        ob_keys.append((t, co + d * (amp * w)[:, None] + fold * w[:, None]))
    return me, co, ob_keys
class Debris:
    """rigid scraps with bounces, spin and friction; keyframed"""
    def __init__(s, shot, fl, H, i=0, n=46, seed=1, wheel=None, k=1.0, floor=0.0):
        rng = np.random.default_rng(seed); s.rng = rng; dt = 1 / 240; t0 = H[0][0]; T1 = shot.time(shot.n + 1); steps = int(max(.2, T1 - t0) / dt) + 2; paint = bpy.data.materials.get('paint') or mat('dpaint', (.62, .62, .64), .35, .2, .5); blk = mat('dblack', (.015, .015, .017), .5); gls = mat('dglass', (.03, .04, .045), .08, 0, 1); alu = mat('dalu', (.45, .45, .47), .35, 1)
        for m in range(n):
            h = H[0] if (m < n * .6 or len(H) < 2) else H[int(rng.integers(1, min(len(H), 4)))]; th, p, dv, c, d = h; v0 = fl.vel(max(0, th - .05))[i].astype(float); sp = np.linalg.norm(v0); kind = rng.choice(4, p=[.42, .30, .20, .08]); size = float(np.clip(rng.lognormal(-2.1, .65), .04, .34)) * (1 if m > 2 else 2.2)
            V, F, mt = s.piece(kind, size, m, (paint, blk, gls, alu)); o = mesh(f'deb{m}', V, F, mt); o.rotation_mode = 'QUATERNION'; pos = p + rng.normal(0, .25, 3); pos[2] = max(pos[2], floor + .05); nrm = dv / (np.linalg.norm(dv) + 1e-9); u = rng.normal(0, 1, 3); u /= np.linalg.norm(u); u += nrm * 1.1; vel = v0 * rng.uniform(.25, .85) * [1, 1, .1] + u * rng.uniform(1.0, 2 + sp * .30) * k; vel[2] = abs(vel[2]) * .8
            s.fly(shot, o, th + rng.uniform(0, .02), pos, vel, rng.normal(0, 14, 3), size * .22, dt, floor)
        if wheel is not None:
            th, p, dv, c, d = H[0]; me, wi, W = wheel; v0 = fl.vel(max(0, th - .05))[i].astype(float); R = fl.at(th)[i]; M = qm(R[3:7]); pos = R[:3] + M @ np.array([*WHEELS[wi][:2], WHEEL_Z]); o = bpy.data.objects.new('loose', me); shot.sc.collection.objects.link(o); o.rotation_mode = 'QUATERNION'; hv = v0 * [.62, .62, 0] + np.array([0, np.sign(WHEELS[wi][1]) * 2.6, 0]); hv[2] = 4.8; s.roll(shot, o, th, pos, hv, .345, dt, floor)
            f = np.array([shot.time(x) for x in shot.x]); W[wi].animation_data_clear() if False else None; w = W[wi]; fc = w.animation_data.action.layers[0].strips[0].channelbags[0].fcurves; c_ = fc.new('hide_render'); c_.keyframe_points.add(2); c_.keyframe_points.foreach_set('co', np.array([-10, 0, float(np.interp(th, f, shot.x)), 1], np.float32)); c_.keyframe_points.foreach_set('interpolation', np.zeros(2, np.int32)); c_.update()
    def piece(s, kind, z, seed, M):
        r = np.random.default_rng(seed + 50); n = int(r.integers(4, 7)); a = np.sort(r.uniform(0, 6.28, n)); asp = r.uniform(.35, 1) if kind != 1 else r.uniform(.10, .3); P = np.c_[np.cos(a) * z * 1.6, np.sin(a) * z * 1.6 * asp, r.normal(0, z * .16, n)]; th = .004 + .01 * (kind == 1); V = [*map(tuple, P), *map(tuple, P + [0, 0, th])]; F = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)]; return V, F, M[kind]
    def store(s, shot, o, th, P, Q, dt):
        from stage import fcurves, keys
        T = np.array([shot.time(x) for x in shot.x]); k = np.clip((T - th) / dt, 0, len(P) - 1.001); i = k.astype(int); f = (k - i)[:, None]; p = P[i] * (1 - f) + P[i + 1] * f; q = Q[i]; fc = fcurves(o); [keys(fc, 'location', a, shot.x, p[:, a]) for a in range(3)]; [keys(fc, 'rotation_quaternion', a, shot.x, q[:, a]) for a in range(4)]
        if T[0] < th: c = fc.new('hide_render'); c.keyframe_points.add(2); c.keyframe_points.foreach_set('co', np.array([-10, 1, float(np.interp(th, T, shot.x)) + .01, 0], np.float32)); c.keyframe_points.foreach_set('interpolation', np.zeros(2, np.int32)); c.update()
    def fly(s, shot, o, th, p, v, w, r, dt, floor):
        n = max(3, int((shot.time(shot.n + 1) - th) / dt) + 3); P = np.empty((n, 3)); Q = np.empty((n, 4)); q = Quaternion(s.rng.normal(0, 1, 4)).normalized()
        for k in range(n):
            P[k] = p; Q[k] = q; v[2] -= G * dt; p = p + v * dt
            if p[2] < floor + r and v[2] < 0:
                p[2] = floor + r; v = np.array([v[0] * .82, v[1] * .82, -v[2] * .34]); w = w * .7 + np.cross([0, 0, 1], v) * .8
                if abs(v[2]) < .35:
                    v[2] = 0; sp = np.linalg.norm(v[:2]); v[:2] *= max(0, 1 - 6.0 * dt / max(sp, 1e-6)); w *= .90; nz = np.array(q @ Vector((0, 0, 1))); nz = nz if nz[2] >= 0 else -nz; w = w + np.cross(nz, [0, 0, 1]) * 2.2
            a = np.linalg.norm(w) * dt
            if a > 1e-6: q = (Quaternion(Vector(w), a) @ q).normalized()
        if (Q[0] is None): return
        for k in range(1, n):
            if Q[k] @ Q[k - 1] < 0: Q[k] *= -1
        s.store(shot, o, th, P, Q, dt)
    def roll(s, shot, o, th, p, v, r, dt, floor):
        n = max(3, int((shot.time(shot.n + 1) - th) / dt) + 3); P = np.empty((n, 3)); Q = np.empty((n, 4)); ph = 0; lean = .5; spin = np.linalg.norm(v[:2]) / r
        for k in range(n):
            P[k] = p; h = math.atan2(v[1], v[0]); Q[k] = Quaternion((0, 0, 1), h) @ Quaternion((1, 0, 0), lean * math.sin(k * dt * 5.2)) @ Quaternion((0, 1, 0), ph); v[2] -= G * dt; p = p + v * dt; ph += spin * dt
            if p[2] < floor + r and v[2] < 0: p[2] = floor + r; v = np.array([v[0] * .97, v[1] * .97, -v[2] * .52]); spin = np.linalg.norm(v[:2]) / r; lean *= .75
            elif p[2] <= floor + r + 1e-3: v[:2] *= 1 - .25 * dt
        for k in range(1, n):
            if Q[k] @ Q[k - 1] < 0: Q[k] *= -1
        s.store(shot, o, th, P, Q, dt)
def scrapes(shot, R, hz, floor=.0, w0=.05):
    """bright scratches that appear while bodywork slides over the ground"""
    P = R[:, :3].astype(float); M = np.array([qm(q) for q in R[:, 3:7]]); W = np.einsum('tij,kj->tki', M, PTS) + P[:, None]; V = np.gradient(W, 1 / hz, axis=0); st = max(1, int(hz / 60)); VV, F, B, A = [], [], [], []; rng = np.random.default_rng(4)
    for k in range(len(PTS)):
        for off in rng.normal(0, .12, 4):
            on = False; wd = w0 * rng.uniform(.3, 1.4)
            for i in range(0, len(R) - st, st):
                ok = W[i, k, 2] < floor + .11 and np.linalg.norm(V[i, k, :2]) > 1.2
                if ok:
                    d = V[i, k, :2] / np.linalg.norm(V[i, k, :2]); n = np.array([-d[1], d[0]]); c = W[i, k, :2] + n * off; b = len(VV); VV += [(*(c + n * wd), floor + .006), (*(c - n * wd), floor + .006)]; B += [i / hz] * 2; A += [min(1, np.linalg.norm(V[i, k, :2]) / 6) * rng.uniform(.5, 1)] * 2
                    if on: F.append((b - 2, b - 1, b + 1, b))
                on = ok
    if not F: return None
    m = bpy.data.materials.new('scrape'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); o = N.new('ShaderNodeOutputMaterial'); mx = N.new('ShaderNodeMixShader'); t = N.new('ShaderNodeBsdfTransparent'); d = N.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value = (.42, .42, .43, 1); a = N.new('ShaderNodeAttribute'); a.attribute_name = 'birth'; al = N.new('ShaderNodeAttribute'); al.attribute_name = 'amt'; now = N.new('ShaderNodeValue'); lt = N.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; L.new(a.outputs['Fac'], lt.inputs[0]); L.new(now.outputs[0], lt.inputs[1]); g = N.new('ShaderNodeNewGeometry'); tx = N.new('ShaderNodeTexNoise'); tx.inputs['Scale'].default_value = 26; tx.inputs['Detail'].default_value = 4; L.new(g.outputs['Position'], tx.inputs['Vector']); r = N.new('ShaderNodeMapRange'); r.inputs[1].default_value = .42; r.inputs[2].default_value = .62; L.new(tx.outputs['Fac'], r.inputs[0]); k1 = N.new('ShaderNodeMath'); k1.operation = 'MULTIPLY'; k2 = N.new('ShaderNodeMath'); k2.operation = 'MULTIPLY'; L.new(lt.outputs[0], k1.inputs[0]); L.new(al.outputs['Fac'], k1.inputs[1]); L.new(k1.outputs[0], k2.inputs[0]); L.new(r.outputs[0], k2.inputs[1]); L.new(k2.outputs[0], mx.inputs[0]); L.new(t.outputs[0], mx.inputs[1]); L.new(d.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs[0])
    ob = mesh('scrape', VV, F, m); [(ob.data.attributes.new(k, 'FLOAT', 'POINT'), ob.data.attributes[k].data.foreach_set('value', np.array(v, np.float32))) for k, v in (('birth', B), ('amt', A))]; ob.visible_shadow = False; shot.hooks.append(lambda f: setattr(now.outputs[0], 'default_value', shot.time(f))); return ob
def crack(shot, pts, th, seed=2, size=.9, axis='x', ok=None):
    """cracks that jump across a wall face at time th; pts = [(x, y, z)] centres on the face with normal along axis"""
    rng = np.random.default_rng(seed); V, F = [], []
    for c in pts:
        for a in np.linspace(0, 6.28, 9)[:-1] + rng.normal(0, .25, 8):
            p = np.zeros(2); L_ = size * rng.uniform(.4, 1.2); n = 9; w = .016
            for k in range(n):
                a += rng.normal(0, .42); q = p + np.array([math.cos(a), math.sin(a)]) * L_ / n; d = (q - p) / np.linalg.norm(q - p); m = np.array([-d[1], d[0]]); w1 = w * (1 - (k + 1) / n) + .002; b = len(V); Q = [p + m * w, p - m * w, q - m * w1, q + m * w1]; V += [(c[0], c[1] + e[0], c[2] + e[1]) if axis == 'x' else (c[0] + e[0], c[1], c[2] + e[1]) for e in Q]; F.append((b, b + 1, b + 2, b + 3)); p, w = q, w1
                if ok and not all(ok(*e) for e in V[-4:]): F.pop(); break      # the wall ends here
    o = mesh('crack', V, F, mat('crack', (.004, .004, .004), 1)); shot.hooks.append(lambda f: setattr(o, 'hide_render', shot.time(f) < th)); return o
def wreck(shot, fl, body, W, i=0, n=46, lose=True, after=0, upto=None, k=1.0, floor=0.0, depth=.075, thr=4.5, seed=1):
    """the whole package for one hero car. returns the list of hits"""
    st = 1; R = fl.r[:, i]; H = [h for h in hits(R, fl.hz, thr, upto=upto) if h[0] >= after]
    if not H: print('no hits'); return []
    me, co, K = dent(body.data, H[:5], depth, seed); body.data = me; body.shape_key_add(name='Basis'); T = np.array([shot.time(x) for x in shot.x])
    for j, (t, c) in enumerate(K):
        s_ = body.shape_key_add(name=f'd{j}'); s_.data.foreach_set('co', c.astype(np.float32).ravel()); s_.value = 0
        for f, v in ((float(np.interp(t - .012, T, shot.x)), 0.0), (float(np.interp(t + .022, T, shot.x)), 1.0)): s_.value = v; s_.keyframe_insert('value', frame=f)
    wi = int(np.argmin([np.linalg.norm(np.array([*w[:2], 0]) - H[0][3] * [1, 1, 0]) for w in WHEELS])) if lose else None
    Debris(shot, fl, H, i, n, seed, (shot.me[1], wi, W) if lose else None, k, floor); scrapes(shot, R, fl.hz, floor); return H
