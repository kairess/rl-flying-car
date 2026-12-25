"""Turns recorded flights into animated shots: keyframed cars (real motion blur), swarms, jets, smoke volumes, water, camera,
and writes the tracking data that the overlay pass needs."""
from sets import *; from smoke import *; import glob, json, time; from scipy.ndimage import gaussian_filter1d
FPS = 30
Q = dict(tiny=((640, 360), 10), low=((960, 540), 20), mid=((1280, 720), 32), high=((1920, 1080), 40), qhd=((2560, 1440), 24), fin=((1920, 1080), 24), fin4=((3840, 2160), 24))      # fin4: for crowds. Lines thinner than a 1080p pixel turn into stairs that walk along the outlines from frame to frame; drawn in 4K and reduced in edit/comp.py they stand still

def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
def lerp(a, b, k): return a + (b - a) * k
def bump_stop(r, lim=.06, k=.35):
    """the simulated springs give 12-18 cm, the wheel arch of the model has room for 9: squeeze the travel beyond `lim` and lift the body by the same amount"""
    r = np.array(r, np.float32); c = r[..., 17:21]; e = np.maximum(0, c - lim) * (1 - k); r[..., 17:21] = c - e; m = e.mean(-1); w, x, y, z = (r[..., i] for i in range(3, 7))
    r[..., 0] += m * 2 * (x * z + w * y); r[..., 1] += m * 2 * (y * z - w * x); r[..., 2] += m * (1 - 2 * (x * x + y * y)); return r
class Flight:
    """recording [T, n, 32] with interpolated sampling. dly = per-car start delay (s)"""
    def __init__(s, path, cars=None, off=None, dly=None):
        z = np.load(path if '/' in path else f'{ROOT}/data/fl/{path}.npz'); s.r = bump_stop(z['rec'] if cars is None else z['rec'][:, cars]); s.hz = float(z['hz']); s.n = s.r.shape[1]; s.T = (len(s.r) - 1) / s.hz; s.off = np.zeros((s.n, 3), np.float32) if off is None else np.asarray(off, np.float32); s.dly = np.zeros(s.n) if dly is None else np.asarray(dly, float); s.z = z
    def at(s, t):
        k = np.clip((t - s.dly) * s.hz, 0, len(s.r) - 1.001); i = k.astype(int); f = (k - i)[:, None].astype(np.float32); c = np.arange(s.n); a, b = s.r[i, c], s.r[np.minimum(i + 1, len(s.r) - 1), c]; o = a * (1 - f) + b * f; q = b[:, 3:7] * np.sign((a[:, 3:7] * b[:, 3:7]).sum(1, keepdims=True) + 1e-9); q = a[:, 3:7] * (1 - f) + q * f; o[:, 3:7] = q / np.linalg.norm(q, axis=1, keepdims=True); o[:, :3] += s.off; o[:, 7:17] = a[:, 7:17] * (1 - f) + b[:, 7:17] * f; o[:, 27:29] = a[:, 27:29]; idle = t < s.dly; o[idle, 7:17] = 0; return o
    def glow(s, t, sec=.07):
        """nozzle strength as it is shown: the recording averaged over 70 ms, because the net switches nozzles up to 48 times a second and every switch was a one-frame flash. The flight itself is not touched"""
        if getattr(s, '_gr', None) is not s.r: s._gr = s.r; s._g = gaussian_filter1d(np.clip(s.r[..., 7:17], 0, 1), sec * s.hz, axis=0, mode='nearest')
        k = np.clip((t - s.dly) * s.hz, 0, len(s.r) - 1.001); i = k.astype(int); f = (k - i)[:, None].astype(np.float32); c = np.arange(s.n); g = s._g[i, c] * (1 - f) + s._g[np.minimum(i + 1, len(s.r) - 1), c] * f; g[t < s.dly] = 0; return g
    def vel(s, t, e=1 / 120): return (s.at(t + e)[:, :3] - s.at(t - e)[:, :3]) / (2 * e)

def fcurves(ob, name=None):
    ob.animation_data_create(); a = bpy.data.actions.new(name or ob.name); sl = a.slots.new(id_type=ob.id_type if hasattr(ob, 'id_type') else 'OBJECT', name='s'); ob.animation_data.action = a; ob.animation_data.action_slot = sl; return a.layers.new('l').strips.new(type='KEYFRAME').channelbag(sl, ensure=True).fcurves
def keys(fc, path, idx, x, y):
    c = fc.new(path, index=idx); n = len(x); c.keyframe_points.add(n); co = np.empty(2 * n, np.float32); co[0::2] = x; co[1::2] = y; c.keyframe_points.foreach_set('co', co); c.keyframe_points.foreach_set('interpolation', np.ones(n, np.int32)); c.update()

JD = None
def jet_mat(day=False):
    """swarm version of the nitrogen recipe: blue and dense at the nozzle, white and ragged further down"""
    m = bpy.data.materials.new('jet'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); out = N.new('ShaderNodeOutputMaterial'); A = lambda n: (lambda a: (setattr(a, 'attribute_name', n), a.outputs['Fac'])[1])(N.new('ShaderNodeAttribute')); fade, ln = A('fade'), A('along'); g = N.new('ShaderNodeNewGeometry'); lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .5
    f = math_(N, L, 'POWER', math_(N, L, 'SUBTRACT', 1, lw.outputs['Facing']), 1.9); n = noise(N, L, g.outputs['Position'], 3.4, 5, .68, .6); lo = math_(N, L, 'MULTIPLY_ADD', ln, .34, .26); mr = N.new('ShaderNodeMapRange'); L.new(n, mr.inputs[0]); L.new(lo, mr.inputs[1]); L.new(math_(N, L, 'ADD', lo, .20), mr.inputs[2]); mr.inputs[3].default_value = .04; k = math_(N, L, 'MULTIPLY', math_(N, L, 'MULTIPLY', f, fade), mr.outputs[0])
    e = N.new('ShaderNodeEmission'); c = N.new('ShaderNodeMix'); c.data_type = 'RGBA'; i = [q for q in c.inputs if q.enabled]; L.new(math_(N, L, 'POWER', ln, .55), i[0]); i[1].default_value = (.36, .68, 1, 1) if not day else (.80, .90, 1, 1); i[2].default_value = (.74, .83, 1, 1) if not day else (.95, .97, 1, 1); L.new([q for q in c.outputs if q.enabled][0], e.inputs['Color']); e.name = 'JETEM'; e.inputs['Strength'].default_value = .95; t = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader'); L.new(math_(N, L, 'MINIMUM', math_(N, L, 'MULTIPLY', k, .72), 1), mx.inputs[0]); L.new(t.outputs[0], mx.inputs[1]); L.new(e.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs['Surface']); return m
class Jets:
    """plumes for swarms: one mesh with a soft, wavering column for every nozzle of every car, rebuilt each frame"""
    def __init__(s, n, length=2.6, seg=8, ground=True, day=False):
        s.n, s.k, s.L, s.ground = n, seg, length, ground; P = np.array([[-1.90, .37, .055], [-1.90, .125, .055], [-1.90, -.125, .055], [-1.90, -.37, .055], [1.215, .80, -.37], [1.215, -.80, -.37], [-1.60, .80, -.345], [-1.60, -.80, -.345], [2.13, .945, -.075], [2.13, -.945, -.075]], np.float32); D = np.array([[-1, 0, 0]] * 4 + [[0, 0, -1]] * 4 + [[0, 1, 0], [0, -1, 0]], np.float32); s.S = np.array([1.35] * 4 + [1.] * 4 + [.5] * 2, np.float32); rings = np.array([0, .05, .13, .25, .40, .58, .78, 1.0]); s.fade = np.repeat(np.array([1.0, 1.0, .92, .78, .60, .40, .18, 0.0], np.float32), seg); rad = np.array([.040, .062, .095, .14, .20, .27, .35, .42]); s.nr = len(rings); s.al = np.repeat(rings.astype(np.float32), seg); V = []; U = []
        for p, d in zip(P, D):
            u = np.cross(d, [.3, .9, .2]); u /= np.linalg.norm(u); w = np.cross(d, u); U.append((u, w)); V.append([(d * r, (u * math.cos(2 * math.pi * j / seg) + w * math.sin(2 * math.pi * j / seg)) * q) for r, q in zip(rings, rad) for j in range(seg)])
        s.U = np.array(U, np.float32); s.ph = np.random.default_rng(7).uniform(0, 6.283, (n, 10, 4)).astype(np.float32); s.P = P; s.ax = np.array([[v[0] for v in c] for c in V], np.float32); s.ra = np.array([[v[1] for v in c] for c in V], np.float32); m = s.nr * seg; f = np.array([(r * seg + j, r * seg + (j + 1) % seg, (r + 1) * seg + (j + 1) % seg, (r + 1) * seg + j) for r in range(s.nr - 1) for j in range(seg)]); F = (f[None] + np.arange(n * 10)[:, None, None] * m).reshape(-1, 4); s.me = bpy.data.meshes.new('jets'); s.me.vertices.add(n * 10 * m); s.me.loops.add(F.size); s.me.loops.foreach_set('vertex_index', F.ravel()); s.me.polygons.add(len(F)); s.me.polygons.foreach_set('loop_start', np.arange(0, F.size, 4)); s.me.update(calc_edges=True); s.me.shade_smooth(); s.me.materials.append(jet_mat(day)); s.me.attributes.new('fade', 'FLOAT', 'POINT'); s.me.attributes.new('along', 'FLOAT', 'POINT'); s.me.attributes['along'].data.foreach_set('value', np.tile(s.al, n * 10)); s.me.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT'); s.o = bpy.data.objects.new('jets', s.me); bpy.context.scene.collection.objects.link(s.o); s.o.visible_shadow = False; s.m = m
    def set(s, o, v, gain=1.0, tm=0.0):
        T = np.clip(o[:, 7:17], 0, 1) * (o[:, 7:17] > .04); R = quat_m(o[:, 3:7]); l = s.L * s.S * (.35 + .65 * T) * (T > 0); a = s.al[None, None]; ph = s.ph[..., None]; am = .20 * a ** 1.3; q1 = am * (np.sin(7 * a + ph[:, :, 0] - 13 * tm) + .5 * np.sin(15 * a + ph[:, :, 1] - 23 * tm)); q2 = am * (np.sin(8 * a + ph[:, :, 2] - 15 * tm) + .5 * np.sin(13 * a + ph[:, :, 3] - 21 * tm)); wob = q1[..., None] * s.U[None, :, None, 0] + q2[..., None] * s.U[None, :, None, 1]
        loc = s.P[None, :, None] + s.ax[None] * l[:, :, None, None] + (s.ra[None] * (.6 + .4 * T[:, :, None, None]) + wob) * (T > 0)[:, :, None, None]; W = np.einsum('nij,nkvj->nkvi', R, loc) + o[:, None, None, :3]; W -= v[:, None, None] * (.045 * a ** 1.2)[..., None] * (T > 0)[:, :, None, None] * .5
        if s.ground: W[..., 2] = np.where(W[..., 2] < .03, .03, W[..., 2])
        s.me.vertices.foreach_set('co', W.astype(np.float32).ravel()); s.me.attributes['fade'].data.foreach_set('value', (np.broadcast_to(s.fade, (s.n, 10, s.m)) * (T ** .7 * np.clip((T - .04) / .10, 0, 1))[:, :, None] * gain).astype(np.float32).ravel()); s.me.attributes['velocity'].data.foreach_set('vector', np.broadcast_to(v[:, None, None], W.shape).astype(np.float32).ravel()); s.me.update()
BC = np.array([[x, y, z] for x in (2.25, -1.95) for y in (.9, -.9) for z in (-.26, .10)] + [[.35, .5, .72], [.35, -.5, .72], [-1.7, .8, .42], [-1.7, -.8, .42], [2.2, .7, .02], [2.2, -.7, .02]], np.float32)
class Sparks:
    """glowing metal chips, born where the recorded body really touches the ground or takes a hit"""
    N = 9000
    def __init__(s, fl, cap=60000, hz=60, k=1.0):
        st = max(1, int(round(fl.hz / hz))); R = fl.r[::st]; dt = st / fl.hz; T, n = R.shape[:2]; P = R[..., :3]; V = np.gradient(P, dt, axis=0); M = quat_m(R[..., 3:7].reshape(-1, 4)).reshape(T, n, 3, 3); W = np.einsum('tnij,kj->tnki', M, BC) + P[:, :, None]; VW = np.gradient(W, dt, axis=0); rng = np.random.default_rng(3); B = []
        t, c, q = np.nonzero((W[..., 2] < .07) & (np.linalg.norm(VW[..., :2], axis=-1) > 3.5)); sp = np.linalg.norm(VW[t, c, q], axis=1); m = rng.poisson(np.minimum(sp * .30 * k, 9)); B.append((np.repeat(t, m), np.repeat(c, m), np.repeat(q, m), .30))
        dv = np.zeros_like(V); dv[2:-2] = P[4:] - 2 * P[2:-2] + P[:-4]; dv /= 2 * dt; a = np.linalg.norm(dv, axis=-1); pk = (a > 3.2) & (a >= np.maximum(np.roll(a, 1, 0), np.roll(a, -1, 0))) & ~((M[..., 2, 2] > .85) & (np.abs(dv[..., 2]) > .8 * a) & (P[..., 2] < 1)); t, c = np.nonzero(pk); q = np.einsum('ekj,ej->ek', W[t, c] - P[t, c][:, None], -dv[t, c]).argmax(1); m = rng.poisson(np.minimum(a[t, c] * 7 * k, 90)); B.append((np.repeat(t, m), np.repeat(c, m), np.repeat(q, m), .75))
        t, c, q = (np.concatenate([b[i] for b in B]) for i in range(3)); burst = np.concatenate([np.full(len(b[0]), b[3]) for b in B])
        if len(t) > cap: g = rng.choice(len(t), cap, replace=False); t, c, q, burst = t[g], c[g], q[g], burst[g]
        m = len(t); s.m = m; s.c = c; s.tb = t * dt + rng.uniform(0, dt, m) + (fl.dly[c] if m else 0); s.p = W[t, c, q] + rng.normal(0, .06, (m, 3)); s.p[:, 2] = np.maximum(s.p[:, 2], .03) if m else 0; v0 = VW[t, c, q]; sp = np.linalg.norm(v0, axis=1, keepdims=True); d = rng.normal(0, 1, (m, 3)); d[:, 2] = np.abs(d[:, 2]) * .9; s.v = v0 * rng.uniform(.15, .75, (m, 1)) + d * (1.0 + sp * .16) * (burst[:, None] + .25) * 1.5; s.v[:, 2] = np.abs(s.v[:, 2]); s.life = rng.uniform(.18, .75, m) * (.7 + burst * .6); s.vis = np.ones(fl.n, bool)
        me = bpy.data.meshes.new('sparks'); N_ = s.N; F = np.arange(N_ * 4).reshape(-1, 4); me.from_pydata(np.full((N_ * 4, 3), -50.0), [], F.tolist()); me.attributes.new('heat', 'FLOAT', 'POINT'); me.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT'); mt = bpy.data.materials.new('spark'); mt.use_nodes = True; N, L = mt.node_tree.nodes, mt.node_tree.links; N.clear(); o = N.new('ShaderNodeOutputMaterial'); e = N.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (1, .36, .07, 1); at = N.new('ShaderNodeAttribute'); at.attribute_name = 'heat'; L.new(at.outputs['Fac'], e.inputs['Strength']); L.new(e.outputs[0], o.inputs['Surface']); me.materials.append(mt); s.ob = bpy.data.objects.new('sparks', me); bpy.context.scene.collection.objects.link(s.ob); s.me = me
    def set(s, t, rate, cam):
        a = t - s.tb; i = np.flatnonzero((a > 0) & (a < s.life) & s.vis[s.c]) if s.m else np.zeros(0, int); C_ = np.array(cam)
        if len(i) > s.N: i = i[np.argsort(np.linalg.norm(s.p[i] - C_, axis=1))[:s.N]]
        co = np.full((s.N, 4, 3), -50.0, np.float32); h = np.zeros((s.N, 4), np.float32)
        if len(i):
            A = a[i][:, None]; dr = 1.6; e = np.exp(-dr * A); v = s.v[i] * e; v[:, 2] -= 9.81 * A[:, 0]; p = s.p[i] + s.v[i] * (1 - e) / dr; p[:, 2] -= 4.905 * A[:, 0] ** 2; b = p[:, 2] < .02; p[b, 2] = np.abs(p[b, 2]) * .25 + .02; v[b, 2] = np.abs(v[b, 2]) * .3; dist = np.linalg.norm(p - C_, axis=1, keepdims=True); L_ = v * .008; vel = np.zeros((s.N, 4, 3), np.float32); w = np.cross(v, p - C_); w /= np.linalg.norm(w, axis=1, keepdims=True) + 1e-9; w *= np.maximum(.004, dist * .00036); j = np.arange(len(i)); co[j] = np.stack([p - w * .3, p + w * .3, p + L_ + w, p + L_ - w], 1); h[j] = ((1 - A / s.life[i][:, None]) ** 1.3 * 90); vel[j] = v[:, None] * rate; s.me.attributes['velocity'].data.foreach_set('vector', vel.ravel())
        s.me.vertices.foreach_set('co', co.ravel()); s.me.attributes['heat'].data.foreach_set('value', h.ravel()); s.me.update()
def quat_m(q): w, x, y, z = q.T; return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], -1), np.stack([2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], -1), np.stack([2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], -1)], -2)

class Shot:
    def __init__(s, name, dur, q='tiny', spp=None):
        import sets, env; [d.clear() for d in (env.PEOPLE, sets.SIGN, sets.MATS)]   # caches point at datablocks of the previous scene
        s.name, s.dur, s.q = name, dur, q; s.n = max(1, round(dur * FPS)); res, sp = Q[q]; s.sc = reset(res, spp or sp, FPS); s.sc.cycles.adaptive_threshold = .03; s.sc.cycles.volume_biased = True; [setattr(m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'], 'default_value', 1.3) for m in bpy.data.materials if m.name.startswith('taillight') and m.node_tree]; s.hooks = []; s.kicks = []; s.track = {}; s.sw = {}; s.time = lambda f: f / FPS; s.x = np.arange(-1, 2 * s.n + 3) / 2; s.sc.render.use_motion_blur = True; s.sc.render.motion_blur_shutter = .5; s.sc.frame_start, s.sc.frame_end = 0, s.n; s.me = load_car(); s.full = None; s.info = {}
    def speed(s, fn): s.time = fn   # frame -> flight time
    def slow(s, t0, k=1.0): s.time = lambda f: t0 + k * f / FPS
    def rampt(s, pts):
        """time remap: [(shot second, flight second), ...] piecewise smooth (monotone)"""
        from scipy.interpolate import PchipInterpolator as PI
        a = np.array(pts, float); p = PI(a[:, 0], a[:, 1], extrapolate=False); s.time = lambda f: float(p(min(max(f / FPS, a[0, 0]), a[-1, 0])))
    def merged(s):
        if s.full: return s.full
        r, b, W = add_car(s.me, 'tmp'); bpy.context.view_layer.update(); bpy.ops.object.select_all(action='DESELECT'); obs = [b] + W; new = []
        for o in obs: c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c); m = o.matrix_world.copy(); c.parent = None; c.matrix_world = m; new.append(c)
        [c.select_set(True) for c in new]; bpy.context.view_layer.objects.active = new[0]; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); bpy.ops.object.join(); o = bpy.context.object; s.full = o.data; bpy.data.objects.remove(o); [bpy.data.objects.remove(q) for q in obs + [r]]; return s.full
    def hero(s, fl, i=0, name='car', wheels=True):
        r, b, W = add_car(s.me, name); S = np.stack([fl.at(s.time(f))[i] for f in s.x]); q = S[:, 3:7].copy()
        for k in range(1, len(q)):
            if q[k] @ q[k - 1] < 0: q[k] *= -1
        fc = fcurves(r); [keys(fc, 'location', a, s.x, S[:, a]) for a in range(3)]; [keys(fc, 'rotation_quaternion', a, s.x, q[:, a]) for a in range(4)]
        if wheels:
            dt = np.diff([s.time(f) for f in s.x], prepend=s.time(s.x[0]))
            for k, w in enumerate(W): sg = 1 if WHEELS[k][2] > 0 else -1; th = np.cumsum(S[:, 21 + k] * dt); fw = fcurves(w); keys(fw, 'rotation_euler', 1, s.x, th * 1.0 if sg > 0 else -th); keys(fw, 'location', 2, s.x, WHEEL_Z - .05 + np.clip(S[:, 17 + k], -.05, .16)); keys(fw, 'location', 0, s.x, np.full(len(s.x), WHEELS[k][0])); keys(fw, 'location', 1, s.x, np.full(len(s.x), WHEELS[k][1])); keys(fw, 'rotation_euler', 2, s.x, np.full(len(s.x), 0 if sg > 0 else math.pi))
        s.track[name] = S[1::2, :]; return r, b, W
    def swarm(s, fl, name='sw', clear=3.6):
        me = s.merged(); S = np.stack([fl.at(s.time(f)) for f in s.x]); q = S[..., 3:7].copy(); obs = []; s.sw[name] = (S, obs, clear)
        for k in range(1, len(q)): q[k] *= np.where((q[k] * q[k - 1]).sum(-1, keepdims=True) < 0, -1, 1)
        for i in range(fl.n):
            o = bpy.data.objects.new(f'{name}{i}', me); bpy.context.scene.collection.objects.link(o); obs.append(o); o.rotation_mode = 'QUATERNION'; still = np.ptp(S[:, i, :3], axis=0).max() < 1e-3 and np.ptp(q[:, i], axis=0).max() < 1e-3
            if still: o.location = S[0, i, :3]; o.rotation_quaternion = q[0, i]; continue
            fc = fcurves(o); [keys(fc, 'location', a, s.x, S[:, i, a]) for a in range(3)]; [keys(fc, 'rotation_quaternion', a, s.x, q[:, i, a]) for a in range(4)]
        s.track[name] = S[1::2]; return S
    def jets(s, fl, length=2.6, gain=1.0, ground=True, day=False):
        j = Jets(fl.n, length, ground=ground, day=day)
        def st(f):
            o = fl.at(s.time(f)); o[:, 7:17] = fl.glow(s.time(f)); k = next((v[1] for v in s.sw.values() if len(v[1]) == fl.n), None)
            if k is not None: o[[b.hide_render for b in k], 7:17] = 0
            return o
        s.hooks.append(lambda f: j.set(st(f), fl.vel(s.time(f)) * (s.time(f + .5) - s.time(f - .5)) * FPS, gain, s.time(f))); return j
    def sparks(s, fl, k=1.0):
        S = Sparks(fl, k=k)
        def h(f):
            b = next((v[1] for v in s.sw.values() if len(v[1]) == fl.n), None)
            if b is not None: S.vis[:] = [not o.hide_render for o in b]
            S.set(s.time(f), (s.time(f + .5) - s.time(f - .5)) * FPS, s.track['cam_p'][min(f, len(s.track['cam_p']) - 1)])
        s.hooks.append(h); return S
    def follow(s, fl, loc, level=1.0, angle=22, i=0, col=(1, .98, .95), r=.5):
        """a follow spot on a fixed tower that keeps the car lit; brightness is held constant over the flight"""
        o = spot(loc, (0, 0, 0), 1000, angle, .9, col, r, 'follow'); o.rotation_mode = 'QUATERNION'; Q_ = []; E = []; L_ = Vector(loc)
        for f in s.x:
            d = Vector([float(v) for v in fl.at(s.time(f))[i, :3]]) - L_; q = d.to_track_quat('-Z', 'Y')
            if Q_ and q.dot(Q_[-1]) < 0: q.negate()
            Q_.append(q); E.append(42.0 * level * d.length_squared)
        fc = fcurves(o); [keys(fc, 'rotation_quaternion', a, s.x, [q[a] for q in Q_]) for a in range(4)]; d = o.data; d.animation_data_create(); act = bpy.data.actions.new('fl'); sl = act.slots.new(id_type='LIGHT', name='s'); d.animation_data.action = act; d.animation_data.action_slot = sl; keys(act.layers.new('l').strips.new(type='KEYFRAME').channelbag(sl, ensure=True).fcurves, 'energy', 0, s.x, E); return o
    def belly(s, fl, level=1.0, i=0, col=(.10, .42, 1.0)):
        """blue lamps beside the nozzles: they tint the fresh gas, as on the real car"""
        r = s.sc.objects['car']; th = np.array([fl.glow(s.time(f))[i] for f in s.x]); B = []
        for k, (p, d) in enumerate(((( -2.02, .25, .06), (-1, 0, 0)), ((-2.02, -.25, .06), (-1, 0, 0)), ((1.215, .80, -.40), (0, 0, -1)), ((1.215, -.80, -.40), (0, 0, -1)), ((-1.60, .80, -.38), (0, 0, -1)), ((-1.60, -.80, -.38), (0, 0, -1)))):
            T = th[:, 4 + k - 2] if k > 1 else th[:, :4].mean(1); o = spot(p, Vector(p) + Vector(d), 100, 62, .9, col, .05, 'belly'); o.parent = r; l = o.data; l.animation_data_create(); act = bpy.data.actions.new('bl'); sl = act.slots.new(id_type='LIGHT', name='s'); l.animation_data.action = act; l.animation_data.action_slot = sl; keys(act.layers.new('l').strips.new(type='KEYFRAME').channelbag(sl, ensure=True).fcurves, 'energy', 0, s.x, 2600 * level * np.clip((T - .04) / .10, 0, 1) * (.25 + .75 * T)); B.append((o, Vector(p), o.rotation_euler.to_quaternion()))
        def h(f):   # the lamps sit in the gas: they take the pose of the moment at which the shown gas was stored, otherwise the light on the plume jumps
            if not getattr(s, 'gas', None) or not s.LOCK: return
            hz, t0 = s.gas; t = s.time(f); S = fl.at(round((t - t0) * hz) / hz + t0)[i]; q = Quaternion([float(v) for v in S[3:7]]); P = Vector([float(v) for v in S[:3]])
            for o, p, r_ in B: o.parent = None; o.location = P + q @ p; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = q @ r_
        s.hooks.append(h)
    LOCK = True
    def smoke(s, folder, hz=30, t0=0, **k):
        """hero nitrogen: always the same recipe; k may only scale it (lit, dens)"""
        if os.path.isdir(f'{ROOT}/data/smoke/{folder}_120'): folder, hz = folder + '_120', 120      # stored at every step of the simulation, for slow motion
        s.gas = (hz, t0); m = gas_mat(s.sc.objects.get('car'), **k); ob, show = add_smoke(f'{ROOT}/data/smoke/{folder}', m); s.hooks.append(lambda f: show(int(round((s.time(f) - t0) * hz)))); return ob
    def fogvol(s, folder, hz=30, dens=.045, col=(.80, .84, 1), glow=.012, emit=(.10, .14, .30), aniso=.55, wisp=.8):
        """slow stage fog"""
        m = smoke_mat(dens=dens, col=col, glow=glow, emit=emit, aniso=aniso, wisp=wisp); ob, show = add_smoke(f'{ROOT}/data/smoke/{folder}', m); s.hooks.append(lambda f: show(int(round(f / FPS * hz)))); mp = m.node_tree.nodes['RISE']; s.hooks.append(lambda f: setattr(mp.inputs['Location'], 'default_value', (.25 * f / FPS, 0, -mp['rise'] * f / FPS))); return ob
    def sec_of(s, t):
        """shot second at which flight time t is reached"""
        x = np.arange(0, s.n + 1, .25); return float(np.interp(t, [s.time(f) for f in x], x)) / FPS
    def wreck(s, fl, i=0, rb=None, kick=2.0, **k):
        from crash import wreck; H = wreck(s, fl, rb[1], rb[2], i, **k); s.kicks += [(s.sec_of(h[0]), kick * min(1.5, np.linalg.norm(h[2]) / 12) * (.8 ** j)) for j, h in enumerate(H[:4]) if s.time(0) <= h[0] <= s.time(s.n)]; s.info['hits'] = np.array([[s.sec_of(h[0]), np.linalg.norm(h[2])] for h in H]); return H
    def dust(s, folder, hz=30, t0=0, dens=.09, col=(.62, .57, .52)):
        m = smoke_mat('dust', dens=dens, col=col, glow=.01, emit=(.10, .11, .13), aniso=.25, wisp=.75, rise=.4); ob, show = add_smoke(f'{ROOT}/data/smoke/{folder}', m); s.hooks.append(lambda f: show(int(round((s.time(f) - t0) * hz)))); return ob
    def spray(s, folder, hz=30, t0=0):
        m = smoke_mat('spray', dens=.20, col=(.98, 1, 1), glow=.42, emit=(.72, .90, .97), aniso=.2, wisp=.92, rise=-2.5); ob, show = add_smoke(f'{ROOT}/data/smoke/{folder}', m); s.hooks.append(lambda f: show(int(round((s.time(f) - t0) * hz)))); return ob
    def water(s, folder, show):
        fs = sorted(glob.glob(f'{ROOT}/data/water/{folder}/*.npz')); hz = 60
        def h(f): t = s.time(f); z = np.load(fs[max(0, min(len(fs) - 1, int(round(t * hz))))]); show({k: z[k] for k in z.files}, t)
        s.hooks.append(h)
    def camera(s, fn, fstop=None, shake=0.0, seed=1):
        """fn(u, sec) -> (position, target, lens[, roll[, focus distance]])"""
        c = cam((0, 0, 0), (1, 0, 0), 35, fstop); P, R, Ln, Fd = [], [], [], []; rng = np.random.default_rng(seed); ph = rng.uniform(0, 6.28, (6, 4)); fr = rng.uniform(.5, 2.6, (6, 4))
        for f in s.x:
            sec = f / FPS; r = fn(min(1, max(0, f / s.n)), sec); p, t, l = Vector(r[0]), Vector(r[1]), r[2]; roll = r[3] if len(r) > 3 else 0; j = [sum(math.sin(fr[a, k] * (sec - getattr(s, 'pre', 0)) * 2 + ph[a, k]) for k in range(4)) / 4 * shake + sum(g * math.exp(-(sec - tk) / .20) * math.sin((31 + 9 * a) * (sec - tk) + ph[a, 0]) for tk, g in s.kicks if sec >= tk) for a in range(6)]; look(c, p, t, roll); q = c.rotation_quaternion.copy() @ Quaternion((1, 0, 0), j[0] * .010) @ Quaternion((0, 1, 0), j[1] * .010) @ Quaternion((0, 0, 1), j[2] * .006)
            if R and q.dot(R[-1]) < 0: q.negate()
            P.append(p + Vector(j[3:6]) * .02); R.append(q); Ln.append(l); Fd.append(r[4] if len(r) > 4 else (t - p).length)
        fc = fcurves(c); [keys(fc, 'location', a, s.x, [p[a] for p in P]) for a in range(3)]; [keys(fc, 'rotation_quaternion', a, s.x, [q[a] for q in R]) for a in range(4)]; c.data.animation_data_create(); act = bpy.data.actions.new('cam'); sl = act.slots.new(id_type='CAMERA', name='s'); c.data.animation_data.action = act; c.data.animation_data.action_slot = sl; fc = act.layers.new('l').strips.new(type='KEYFRAME').channelbag(sl, ensure=True).fcurves; keys(fc, 'lens', 0, s.x, Ln)
        if fstop: keys(fc, 'dof.focus_distance', 0, s.x, Fd)
        for nm, (S_, obs, clear) in s.sw.items():
            C_ = np.array(P)[:, None]; near = np.linalg.norm(S_[..., :3] - C_[:len(S_)], axis=-1).min(0)
            for i, o in enumerate(obs):
                if near[i] < clear: o.hide_render = True
        s.cam = c; s.track['cam_p'] = np.array(P)[1::2]; s.track['cam_q'] = np.array([tuple(q) for q in R])[1::2]; s.track['lens'] = np.array(Ln)[1::2]; return c
    def run(s, out, a=0, b=None, step=1, skip=True):
        os.makedirs(out, exist_ok=True); np.savez(f'{out}/track.npz', n=s.n, fps=FPS, time=np.array([s.time(f) for f in range(s.n + 1)]), **{k: v for k, v in s.track.items()}, **s.info); b = min(b if b is not None else s.n, s.n); t0 = time.time(); k = 0
        if s.name in ('o3a', 'g1', 'g2', 'g3', 'g4', 'g5', 'z2c'): [setattr(o, 'visible_glossy', False) for o in s.sc.objects if o.type == 'LIGHT']   # no lamp glare on the shop signs
        for f in range(a, b, step):
            p = f'{out}/{f:04d}.png'
            if skip and os.path.exists(p): continue
            s.sc.frame_set(f); [h(f) for h in s.hooks]; s.sc.render.filepath = p; s.sc.cycles.seed = 5 if s.q == 'fin4' else f * 7 % 9973; bpy.ops.render.render(write_still=True); k += 1
        print(f'DONE {s.name} {k} frames {(time.time() - t0) / max(1, k):.2f} s/frame', flush=True)
