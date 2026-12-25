"""All shots of the film. python shots.py q name[:dur] ... [step=2] [a=0 b=100]"""
import sys; sys.path.insert(0, __file__.rsplit('/', 1)[0]); from stage import *
SH = {}
def shot(f): SH[f.__name__] = f; return f
def mix(a, b, k): return tuple(lerp(p, q, k) for p, q in zip(a, b))
def V3(p): return Vector([float(v) for v in p[:3]])
def night(lights=((-50, 46, 9), (26, 40, 11), (-46, -40, 11), (24, -34, 10)), tgt=(-10, 0, 4), e=9000, **k): pad(**k); [floodlight(p, tgt, energy=e) for p in lights]
FK = 1.7
def big_night(redy=62):
    """lighting for the 512-car field"""
    pad(redy=redy, wet=.5); F = [(-125, 72, 17), (0, 78, 17), (125, 72, 17), (-125, -72, 17), (125, -72, 17)]
    for i, p in enumerate(F): floodlight(p, (p[0] * .3, 0, 0), energy=(260000, 260000, 260000, 110000, 110000)[i] * FK, col=(.80, .90, 1) if i < 3 else (1, .86, .70), angle=80)
    area((0, 0, 90), (0, 0, 0), 200, 75000 * FK, (.45, .66, 1), sy=90, name='moon')
    beams([((x, 84, .5), (dx, .12, 1)) for x, dx in ((-118, .55), (-92, -.25), (-60, .35), (-34, -.45), (-8, .2), (22, -.3), (48, .42), (80, -.2), (112, -.6))], es=.05, L=95, r0=.4, r1=3.4)
def at(fl, s, sec, i=0): return fl.at(s.time(sec * FPS))[i]
def smooth(fl, s, sec, i=0, w=.35):
    """averaged position, so that a following camera does not copy every jolt"""
    t = s.time(sec * FPS); return Vector(np.mean([fl.at(t + d)[i, :3] for d in np.linspace(-w, w, 9)], 0).tolist())
def gas_lights(c=(0, 0, 0), k=1.0, w=(.42, .70, 1)):
    """back and side light that makes the nitrogen glow"""
    C = Vector(c); spot(C + Vector((-10, 13, 6)), C + Vector((0, 0, 2.2)), 26000 * k, 42, .8, w, .8); spot(C + Vector((13, 12, 3.5)), C + Vector((0, 0, 2.2)), 21000 * k, 42, .8, w, .8); spot(C + Vector((-13, -6, 2.0)), C + Vector((0, 0, 2.0)), 9000 * k, 42, .8, (1, .72, .55), .8)
def lineup(led_on=True):
    Vh = vehicles(['V_sedan_blue', 'V_sedan_red', 'V_semi', 'V_pickup', 'V_cab_gold'])
    for (n, x, _), v in zip(LV.LINEUP, ('V_sedan_blue', 'V_sedan_red', 'V_semi', 'V_pickup', 'V_cab_gold')): put(Vh[v], (x, .55 if n == 'semi' else 0, 0), -math.pi / 2)
    if led_on:
        M = MB(); lm = mat('leddots', (0, 0, 0), .4, emit=(1, .010, .006), es=1.7); [M.box((x_, -4.44, .075), (.045, .03, .05), lm) for x_ in np.arange(-13, 13, .075)]; M.make('ledf'); led('ledb', (-60, 7.5, .06), (60, 7.5, .06), .03, (1, .012, .008), 9); box('base', (0, -4.3, .03), (26.6, .25, .06), mat('ledbase', (.02, .02, .02), .5)); red = (1, .018, .012)
    if led_on:   # the strips really light the tarmac and the lower bodywork, as in the photographs
        for y, e, t in ((-4.25, 420, 1.0), (4.6, 900, -1.0)): a = area((0, y, .16), (0, y + 6 * t, .9), 26, e, red, sy=.12, spread=170); a.visible_glossy = False
        for x_ in (-6.8, -2.3, 2.6, 7.1): setattr(spot((x_, 3.4, .5), (x_, -3, .3), 200, 130, 1, red, 1.0), 'visible_glossy', False)
def fog(c=(0, 5, 1.4), d=(60, 16, 2.8), dens=.035):
    m = bpy.data.materials.new('fog'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); o = N.new('ShaderNodeOutputMaterial'); v = N.new('ShaderNodeVolumePrincipled'); v.inputs['Anisotropy'].default_value = .4; tc = N.new('ShaderNodeTexCoord'); g = N.new('ShaderNodeNewGeometry').outputs['Position']; n = noise(N, L, g, .22, 6, .62, .6); sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sp.inputs[0]); z = ramp(N, L, sp.outputs['Z'], [(.0, 1), (.95, 0)]); L.new(math_(N, L, 'MULTIPLY', math_(N, L, 'MULTIPLY', ramp(N, L, n, [(.40, 0), (.72, 1)]), z), dens * 3), v.inputs['Density']); L.new(v.outputs[0], o.inputs['Volume']); b = box('fogbox', c, d, m); return b
def word(shot, line, i, end=False):
    """second within the shot at which a word of a narration line starts"""
    global CUT_
    try: CUT_
    except NameError: CUT_ = {q['shot']: q for q in json.load(open(ROOT + '/edit/cut.json'))}, json.load(open(ROOT + '/audio/lines/words.json'))
    o = next(t for k, t, d in CUT_[0][shot]['vo'] if k == line); sys.path.insert(0, ROOT + '/edit'); from timeline import RATE; from captions import nth; W = CUT_[1][line]['words']; return o + W[nth(W, i)][2 if end else 1] / RATE
def flip_lights():
    [floodlight(p, (0, 0, 4), energy=9000) for p in ((-30, 30, 9), (30, 32, 9))]; spot((-13, -24, 5), (0, 0, 7.2), 24000, 34, .7, (1, .98, .95), .8); spot((16, -22, 4), (0, 0, 7.0), 18000, 34, .7, (.86, .93, 1), .8); spot((0, -20, 13), (0, 0, 1.0), 15000, 60, .8, (1, .97, .93), 1.0); spot((0, 18, 10), (0, 0, 7), 30000, 60, .8, (.42, .70, 1), .8)
def fogbank(s, name='bank', k=1.0, x=0, hz=30):
    s.fogvol(name, hz, .036 * k); spot((x + 9, 22, .9), (x + 7, 0, 5), 13000 * k, 74, .9, (.86, .88, 1), 1.0); spot((x - 18, 22, 1.2), (x - 14, 0, 4), 5000 * k, 74, .9, (.62, .80, 1), 1.0); spot((x, 12.2, .3), (x + 8, 13, 6), 2600 * k, 100, .9, (1, .05, .03), 1.0)
def delays(n, d): return np.arange(n) * d
def rotz(a): return Quaternion((0, 0, 1), a)
def orbit(c, r, a, z): return (c[0] + r * math.cos(a), c[1] + r * math.sin(a), z)

# ================================================================= cold open
@shot
def o1(s):   # a blast of gas on the very first frame, the leap, and then it simply stands in the air
    fl = Flight('hov_hero', [0]); s.rampt([(0, .10), (1.25, .52), (1.95, 1.28), (s.dur, 2.05)]); s.hero(fl); night(lights=((-54, 16, 9), (22, 34, 11), (-30, -34, 10), (30, -30, 9)), tgt=(0, 0, 3), redy=15); spot((9, -13, 7), (0, 0, 2.6), 9000, 44, .8, (1, .97, .93), .8).visible_glossy = False; canopy((0, 0, 3)); gas_lights(); s.smoke('hov', 30); s.belly(fl)
    s.camera(lambda u, t: ((lerp(9.4, 8.4, ease(u)), lerp(-8.6, -7.8, ease(u)), .95), (0, 0, .55 + .66 * smooth(fl, s, t, w=.25).z), lerp(33, 40, u)), 5.6, .5)
@shot
def o2(s):
    fl = Flight('hov_g1'); s.slow(.05, 1); s.swarm(fl); big_night(); s.jets(fl); s.sparks(fl); s.camera(lambda u, t: ((-20, -30 + 3 * u, 2.0), (26, 6, 3.0), 26), None, 1.2)
@shot
def o3a(s):
    fl = Flight('gap_g20d', [3]); s.rampt([(0, 1.22), (.38, 1.50), (s.dur, 1.95)]); h = s.hero(fl); city(); s.wreck(fl, 0, h, n=30, lose=False, kick=1.6); s.smoke('o3a'); s.sparks(fl); spot((-14, -9, 6), (-4, -3, 2), 9000, 50, .8); s.camera(lambda u, t: ((-9.5, -11.0, 1.2), (-5.0, -2.6, 2.1), 30), None, 2.0)
@shot
def o3b(s):
    fl = Flight('flip_g1', [95]); s.rampt([(0, 1.36), (.36, 1.72), (s.dur, 2.5)]); h = s.hero(fl); night(lights=(), redy=30); lineup(); flip_lights(); fogbank(s); s.wreck(fl, 0, h, n=40, kick=2.0); s.dust('d_o3b', t0=1.7); s.smoke('o3b'); s.sparks(fl, 1.4); s.camera(lambda u, t: ((-9.0, -14.0, 1.9), (-2.0, -2.4, 3.3), 30), None, 2.0)
@shot
def o3c(s):
    fl = Flight('show_g1', [40, 52, 61]); s.rampt([(0, 1.62), (.45, 2.25), (s.dur, 3.35)]); s.swarm(fl); w = show(); s.water('o3c', w); s.spray('w_o3c', t0=1.3); s.jets(fl); s.camera(lambda u, t: ((-9.0, -9.6, 1.0), (-3.2, -.4, 1.9), 26), None, 1.5)
def fail_set(s, fl): h = s.hero(fl); night(lights=(), redy=30); lineup(); flip_lights(); fogbank(s); return h
@shot
def o4a(s):   # generation 3: comes down on its roof
    fl = Flight('flipa_g3d', [60]); x = 21.5; s.rampt([(0, 2.55), (.34, 2.95), (s.dur, 3.5)]); h = fail_set(s, fl); spot((x - 8, -20, 7), (x, 0, 1.5), 16000, 50, .8); s.follow(fl, (x, -26, 9), .9); s.wreck(fl, 0, h, n=40, kick=2.2); s.dust('d_o4a', t0=2.8); s.smoke('o4a'); s.sparks(fl, 1.4); s.camera(lambda u, t: ((x + 4.5, -11.5, 1.5), (x + .8, 0, 1.9), 28), None, 1.5)
@shot
def o4b(s):   # generation 20: never comes down at all
    fl = Flight('flip_g20', [75]); s.rampt([(0, 1.40), (s.dur, 2.36)]); fail_set(s, fl); s.follow(fl, (2, -34, 6), 1.3); s.follow(fl, (34, -30, 3), .7, col=(.62, .80, 1)); s.smoke('o4b'); s.belly(fl); s.camera(lambda u, t: ((9.5, -18.5, 1.1), smooth(fl, s, t, w=.12) + Vector((0, 0, -1.2 * (1 - u))), lerp(26, 32, u)), None, 1.2)
@shot
def o4c(s):   # generation 25: a perfect landing, for a third of a second
    fl = Flight('flipa_g25d', [83]); s.rampt([(0, 2.62), (.30, 2.95), (s.dur, 3.95)]); h = fail_set(s, fl); spot((20, -22, 7), (26, 0, 1.0), 26000, 56, .8); s.follow(fl, (30, -26, 9), .9); s.wreck(fl, 0, h, n=40, kick=2.2); s.dust('d_o4c', t0=2.7); s.smoke('o4c'); s.sparks(fl, 1.4); s.camera(lambda u, t: ((30.5, -10.0, 1.0), smooth(fl, s, t, w=.12) + Vector((.6, 0, .25)), 27), None, 1.4)
@shot
def o5(s):
    fl = Flight('flip_hero', [0]); s.rampt([(0, .78), (.6, 1.12), (3.2, 1.98), (s.dur, 2.25)]); s.hero(fl); night(lights=(), redy=30); lineup(); flip_lights(); fogbank(s); s.smoke('flip', 30); s.belly(fl); s.camera(lambda u, t: ((lerp(-10, -5, ease(u)), -14.5, 1.3), (lerp(-4.5, 3.2, ease(u)), 0, 6.0), 27), None, .6)
@shot
def ttl(s):
    fl = Flight('hov_g90'); s.slow(.35, .55); s.swarm(fl); big_night(); s.jets(fl, 3.2); s.camera(lambda u, t: ((-96 + 8 * u, -62, 15 + 3 * u), (10, 4, 1), 26), None, .4)

# ================================================================= the car
@shot
def c1(s):   # the reveal: it stands in the air in front of the crowd
    fl = Flight('hov_hero', [0]); s.rampt([(0, 1.36), (s.dur, 2.44)]); s.hero(fl); night(lights=((-22, 24, 8), (20, 26, 9), (-24, -24, 9)), tgt=(0, 0, 3), redy=8.5); barrier_crowd(-24, 24, 9.4, -1, rows=3); fog((0, 4, 1.0), (50, 12, 2.0), .03); spot((7, -11, 6), (0, 0, 3.6), 7600, 40, .8, (1, .97, .92), .8); area((-6, -4, 6), (0, 0, 3.8), 2.5, 420, (.8, .9, 1)); canopy((0, 0, 3.6)); gas_lights(); s.smoke('hov', 30); s.belly(fl)
    s.camera(lambda u, t: ((lerp(10.6, 8.2, ease(u)), lerp(-5.4, -8.2, ease(u)), lerp(1.3, 1.7, u)), (.2, 0, lerp(2.75, 3.05, u)), 37), 2.8, .4)
def ramp_set():
    night(lights=((-50, 46, 9), (26, 40, 11), (-46, -40, 11), (24, -34, 10)), tgt=(-14, 0, 2), e=7000); jramp(); spot((-24, -18, 9), (1, 0, 9), 9000, 62, .9, (1, .97, .93), 1.0); spot((-20, 14, 3), (-2, 0, 14), 5000, 50, .8, (.65, .82, 1), .8); beams([((-7 + i * 1.1, 13, .2), (-.55 + .16 * i, .25, .9)) for i in range(5)] + [((14, 16, .2), (.4, .2, .9)), ((16, 15, .2), (.7, .2, .75))])
    spot((-18, 24, 4), (-12, 0, 9), 60000, 70, .9, (.40, .68, 1), 1.0); spot((-40, 10, 3), (-16, 0, 8), 24000, 60, .9, (.45, .72, 1), 1.0); s_ = bpy.context.scene; s_['ramp'] = 1
@shot
def c2a(s):   # side profile, the way the real demo was filmed: the car hangs upside down under the end of the ramp
    fl = Flight('ramp_hero', [0]); s.rampt([(0, 2.05), (.6, 2.48), (s.dur, 2.98)]); s.hero(fl); ramp_set(); s.smoke('ramp', 30); s.belly(fl); s.follow(fl, (-10, -26, 6), .9); s.follow(fl, (-22, 6, 4), .6, col=(.65, .82, 1)); s.camera(lambda u, t: ((-9.5, -19.5, 9.0), mix((2.2, 0, 14.6), (.6, 0, 16.4), ease(u)), 36), None, .5)
@shot
def c2b(s):
    fl = Flight('flip_hero', [0]); s.slow(1.10, .46); s.hero(fl); night(lights=(), redy=30); lineup(); flip_lights(); fogbank(s); s.smoke('flip', 30); s.belly(fl); s.camera(lambda u, t: ((2, -30, 2.0), (0, 0, 5.0), 40), None, .4)
def softbox(loc, tgt, w, h, col, es):
    """what the paint and the glass see instead of the hard-edged lamps: a panel that fades out towards its rim"""
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.scale = (w, h, 1); o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('Z', 'Y').to_euler()
    m = bpy.data.materials.new('softbox'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); out = N.new('ShaderNodeOutputMaterial'); t = N.new('ShaderNodeTexCoord'); g = N.new('ShaderNodeTexGradient'); g.gradient_type = 'SPHERICAL'; L.new(t.outputs['Object'], g.inputs[0]); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (2, 2, 2); L.new(t.outputs['Object'], mp.inputs[0]); L.new(mp.outputs[0], g.inputs[0])
    e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1); L.new(math_(N, L, 'MULTIPLY', math_(N, L, 'POWER', g.outputs['Fac'], 1.3), es), e.inputs[1]); L.new(e.outputs[0], out.inputs[0]); o.data.materials.append(m)
    o.visible_camera = o.visible_diffuse = o.visible_transmission = o.visible_shadow = o.visible_volume_scatter = False; return o
def canopy(c, k=1.0, col=(.50, .70, 1)):
    """a faint cool sheen on roof and glass, so the car keeps its outline against the night; lamps are hidden from the paint"""
    c = Vector(c); return softbox(c + Vector((-5, 11, 7)), c, 22, 7, col, 1.5 * k), softbox(c + Vector((3, -2, 11)), c, 16, 9, col, .55 * k)
def studio(ringc=(.35, .62, 1)):
    bpy.ops.mesh.primitive_plane_add(size=120); f = mat('stfl', (.018, .019, .022), .22); bpy.context.object.data.materials.append(f); world((.006, .0075, .011)); hid = [area((3, -4, 5.5), (0, 0, .5), 4.5, 620, sy=1.6), area((-4, 5, 4.5), (0, 0, .5), 4.5, 420, ringc, sy=1.4), area((0, 0, 6), (0, 0, 0), 5, 240, sy=1.0)]; area((-6, -5, 3), (0, 0, .6), 2.0, 200, (1, .92, .82))
    for o in hid: o.visible_glossy = False
    softbox((3, -4.2, 5.6), (0, 0, .5), 9, 3.6, (1, 1, 1), 14); softbox((-5, 6, 5), (0, 0, .5), 11, 4.2, (.55, .75, 1), 9); softbox((0, 0, 6.4), (0, 0, 0), 9, 2.6, (.9, .95, 1), 5)
def turn(s, z=0): return lambda u, t: (orbit((.25, 0), 7.6, math.radians(lerp(-62, -22, ease(u))), lerp(2.0, 1.15, u)), (.25, 0, .52 + z), 50)
REST = np.load(ROOT + '/data/fl/hov_hero.npz')['rec'][-1, 0, 17:21]
class Still:
    def __init__(s, z=.42, q=(1, 0, 0, 0)): s.r = np.zeros((1, 32), np.float32); s.r[0, 2] = z; s.r[0, 3:7] = q; s.r[0, 17:21] = REST if abs(z - .42) < .02 else 0; s.n = 1
    def at(s, t): return s.r
def recolor(b, W, m):
    for o in [b] + list(W): o.data = o.data.copy(); [o.data.materials.__setitem__(i, m) for i in range(len(o.data.materials))]
@shot
def c3(s): s.hero(Still()); studio(); s.camera(turn(s))
@shot
def c3c(s): r, b, W = s.hero(Still()); studio(); recolor(b, W, mat('clay', (.36, .36, .37), .62)); s.camera(turn(s))
@shot
def c3w(s):
    r, b, W = s.hero(Still()); studio(); m = mat('wfill', (.004, .006, .010), .6); recolor(b, W, m); w = mat('wire', (0, 0, 0), .5, emit=(.28, .72, 1), es=2.6)
    for o in [b] + list(W): c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c); c.data.materials.clear(); c.data.materials.append(w); d = c.modifiers.new('dec', 'DECIMATE'); d.ratio = .16 if o is b else .10; q = c.modifiers.new('w', 'WIREFRAME'); q.thickness = .007; q.use_even_offset = False
    s.camera(turn(s))
def xray():
    m = bpy.data.materials.new('xray'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); o = N.new('ShaderNodeOutputMaterial'); lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .35; e = N.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (.30, .62, 1, 1); e.inputs['Strength'].default_value = .55; t = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader'); L.new(math_(N, L, 'MULTIPLY_ADD', math_(N, L, 'POWER', lw.outputs['Facing'], 1.8), .42, .018), mx.inputs[0]); L.new(t.outputs[0], mx.inputs[1]); L.new(e.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs['Surface']); return m
def tanks():
    """nitrogen bottles, lines and the ten nozzles inside the transparent car"""
    st = mat('tank', (.10, .32, .75), .25, .6, .5, (.10, .45, 1), .9); ln = mat('line', (.05, .2, .5), .3, .5, 0, (.15, .55, 1), 1.6); nz = mat('nozz', (.5, .32, .1), .3, 1, 0, (1, .55, .12), 1.2); z = .42
    def cap(a, b, r):
        a, b = Vector(a), Vector(b); d = (b - a).normalized(); u = d.orthogonal().normalized(); w = d.cross(u); P = []; n = 28; prof = [(-r + r * (1 - math.cos(k * math.pi / 14)), r * math.sin(k * math.pi / 14)) for k in range(8)]; L_ = (b - a).length; prof = prof + [(L_ + r - q[0] - 0 if False else L_ - q[0], q[1]) for q in prof[::-1]]; V = []; F = []
        for t, q in prof: V += [tuple(a + d * t + (u * math.cos(2 * math.pi * i / n) + w * math.sin(2 * math.pi * i / n)) * q) for i in range(n)]
        for j in range(len(prof) - 1): F += [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for i in range(n)]
        return mesh('tank', V, F, st, True)
    cap((-1.12, .0, z + .12), (.02, .0, z + .12), .30); cap((.95, -.42, z - .02), (.95, .42, z - .02), .235); S = [((-1.42, 0, z + .12), (-1.75, 0, z + .06)), ((.32, 0, z + .12), (.95, 0, z + .10))]; S += [((-1.75, 0, z + .06), (-1.78, y, z + .055)) for y in (.37, .125, -.125, -.37)]
    for sy in (1, -1): S += [((.95, sy * .60, z - .02), (1.215, sy * .80, z - .20)), ((1.215, sy * .80, z - .20), (1.215, sy * .80, z - .36)), ((-1.42, 0, z + .12), (-1.60, sy * .80, z - .18)), ((-1.60, sy * .80, z - .18), (-1.60, sy * .80, z - .33)), ((1.215, sy * .80, z - .20), (2.13, sy * .80, z - .075))]
    tubes('lines', S, .017, ln, 8)
    for p, d in zip(NP, ND): a = Vector(p) + Vector((0, 0, z)); q = Vector(d); tubes('nz', [(a - q * .12, a + q * .03)], .055 if abs(d[1]) < .5 else .035, nz, 16)
NP = [(-1.90, .37, .055), (-1.90, .125, .055), (-1.90, -.125, .055), (-1.90, -.37, .055), (1.215, .80, -.37), (1.215, -.80, -.37), (-1.60, .80, -.345), (-1.60, -.80, -.345), (2.13, .945, -.075), (2.13, -.945, -.075)]; ND = [(-1, 0, 0)] * 4 + [(0, 0, -1)] * 4 + [(0, 1, 0), (0, -1, 0)]
@shot
def c4(s): r, b, W = s.hero(Still()); studio(); recolor(b, W, xray()); b.visible_shadow = False; [setattr(w, 'visible_shadow', False) for w in W]; tanks(); s.camera(lambda u, t: (orbit((.0, 0), 7.7, math.radians(lerp(-40, -62, ease(u))), 1.9), (.15, 0, .62), 48))
class Seq(Still):
    """x-ray car floating, nozzle groups firing one after the other"""
    def __init__(s, t): super().__init__(1.5); s.t = t
    def at(s, t):
        o = s.r.copy()
        for g, (a, b) in zip((slice(7, 11), slice(11, 15), slice(15, 17)), s.t): o[0, g] = ease((t - a) / .15) * ease((b - t) / .25)
        return o
    def vel(s, t): return np.zeros((1, 3), np.float32)
@shot
def c5(s):
    W_ = {k: (o, d) for k, o, d in next(q for q in json.load(open(ROOT + '/edit/cut.json')) if q['shot'] == 'c5')['vo']}['b5']; o, d = W_; f = lambda k: o + d * k; fl = Seq([(f(.40), f(.60)), (f(.58), f(.78)), (f(.76), f(1.02))]); s.hero(fl); r = s.sc.objects['car']; studio(); recolor(s.sc.objects['car_body'], [s.sc.objects[f'car_w{i}'] for i in range(4)], xray()); [setattr(o_, 'visible_shadow', False) for o_ in s.sc.objects if o_.name.startswith('car')]; n0 = set(o_.name for o_ in s.sc.objects); tanks(); [setattr(o_.location, 'z', 1.08) for o_ in s.sc.objects if o_.name not in n0]; s.jets(fl, 2.0, 1.5); s.info['fire'] = np.array(fl.t); s.camera(lambda u, t: (orbit((0, 0), 8.6, math.radians(lerp(-142, -48, ease(u))), lerp(2.3, 1.5, u)), (0, 0, 1.45), 46))
@shot
def c6(s):
    fl = Flight('fuel', [0]); s.rampt([(0, 1.66), (.5, 2.0), (3.3, 7.9), (s.dur - 2.4, 9.35), (s.dur, 11.9)]); h = s.hero(fl); night(lights=((-54, 16, 9), (22, 34, 11), (-30, -34, 10), (30, -30, 9)), tgt=(0, 0, 5), redy=15); spot((14, -16, 6), (0, 0, 8), 24000, 50, .8, (1, .97, .93), .8).visible_glossy = False; canopy((0, 0, 8)); s.smoke('fuel', 30, t0=1.2); s.wreck(fl, 0, h, after=9, kick=2.6); s.dust('d_c6', t0=10.2); s.sparks(fl, 1.4); s.belly(fl); gas_lights((0, 0, 4), 2.0); s.camera(lambda u, t: ((15.5, -14.5, 1.5), (0, 0, lerp(8.6, 3.0, ease((t - s.dur + 2.5) / 1.6))), 30), None, .7)
@shot
def c7(s):
    fl = Flight('one_lift', [0]); D0 = 3.2; s.pre = .8; D = s.dur - s.pre; s.rampt([(0, 0), (D - 3.4, .28), (D - 3.0, .42), (D, 3.4)]); t_ = s.time; s.time = lambda f: t_(f - s.pre * FPS); h = s.hero(fl); s.wreck(fl, 0, h, n=26, lose=False, thr=3.5, kick=1.6); s.dust('d_c7', t0=2.0); night(lights=((-40, 12, 8), (20, 26, 9), (-24, -24, 9), (22, -24, 8)), tgt=(0, 0, 1), redy=11); spot((9, -11, 6), (0, 0, 1), 9000, 46, .8, (1, .97, .93), .8).visible_glossy = False; canopy((0, 0, 1)); s.smoke('lift', 30); s.sparks(fl); s.belly(fl); gas_lights(k=.6); s.camera(lambda u, t: ((8.8, -8.6, 1.25), mix((.3, 0, .9), smooth(fl, s, t, w=.4), .55), 34), None, .8)
@shot
def c7b(s):
    fl = Flight('one_lift', [0]); s.slow(3.4, 1); h = s.hero(fl); s.wreck(fl, 0, h, n=26, lose=False, thr=3.5, kick=1.6); s.dust('d_c7', t0=2.0); night(lights=((-40, 12, 8), (20, 26, 9), (-24, -24, 9), (22, -24, 8)), tgt=(0, 0, 1), redy=11); spot((9, -11, 6), (0, 0, 1), 9000, 46, .8, (1, .97, .93), .8).visible_glossy = False; canopy((0, 0, 1)); s.smoke('lift', 30); s.sparks(fl); s.belly(fl); gas_lights(k=.6); s.follow(fl, (12, -16, 3), 2.2); s.follow(fl, (-12, -12, 6), 1.4, col=(.75, .87, 1)); s.follow(fl, (4, 16, 8), 1.6, col=(.55, .76, 1)); s.camera(lambda u, t: ((9.5, -12.5, 2.6), smooth(fl, s, t, w=.4), 32), None, .8)

# ================================================================= the brain
@shot
def n1(s):
    fl = Flight('fuel', [0]); s.slow(.35, .72); s.hero(fl); night(lights=((-54, 16, 9), (22, 34, 11), (-30, -34, 10), (30, -30, 9)), tgt=(0, 0, 8), redy=22); spot((12, -14, 12), (0, 0, 9), 22000, 50, .8, (1, .97, .93), .8).visible_glossy = False; canopy((0, 0, 10)); spot((-10, 12, 15), (0, 0, 9), 9000, 50, .8, (.6, .8, 1), .8); s.smoke('n1'); s.belly(fl)
    def c(u, t): p = smooth(fl, s, t, w=.5); a = math.radians(lerp(-58, -30, u)); f = Vector((math.cos(a), math.sin(a), 0)); r = Vector((-f.y, f.x, 0)); return p + f * 11 + Vector((0, 0, .9)), p + r * 2.55 + Vector((0, 0, .15)), 38
    s.camera(c, None, .5)
@shot
def n2(s):
    fl = Flight('n2'); s.slow(0, .72); s.hero(fl); night(lights=((-40, 12, 8), (20, 26, 9), (-24, -24, 9), (22, -24, 8)), tgt=(0, 0, 2), redy=16); s.follow(fl, (11, -14, 8), 1.0); s.follow(fl, (-10, 12, 10), .5, col=(.6, .8, 1)); s.smoke('n2'); s.belly(fl); s.sparks(fl); s.camera(lambda u, t: ((8.6, -9.6, 1.5), mix((0, 0, 1.6), smooth(fl, s, t, w=.4), .8) + Vector((0, 0, .35)) if False else Vector(mix((0, 0, 1.8), smooth(fl, s, t, w=.4), .75)) + Vector((0, 0, .4)), 33), None, .6)
@shot
def n3(s):   # one car, then twice as many, then twice as many ...
    fl = Flight('hov_g1'); s.time = lambda f: 0.0; s.swarm(fl); big_night(); g = fl.at(0); i = int(np.argmin(np.abs(g[:, 0] + 24.5) + np.abs(g[:, 1] + 23.1))); a = V3(g[i]); s.info['one'] = np.array(a); D = s.dur; T0, T1 = .75, D * .56
    def cp(k): return mix(a + Vector((4.6, -5.6, 1.1)), (-30, -104, 52), k ** 1.6), mix(a, (0, -2, 0), k ** 1.28), lerp(40, 30, k ** 1.6)
    # order: whatever is nearest to the first car in the frame at the time, so every doubling is seen
    d = np.linalg.norm((g[:, :2] - np.array(a[:2])) * [1, .8], axis=1); order = np.argsort(d); rank = np.empty(len(d), int); rank[order] = np.arange(len(d)); tt = T0 + (T1 - T0) * np.log2(rank + 1) / 9.0; tt[rank == 0] = -9; step = np.where(rank > 0, T0 + (T1 - T0) * np.ceil(np.log2(rank + 1)) / 9.0, -9) + np.random.default_rng(1).uniform(0, .10, len(d)); obs = s.sw['sw'][1]; s.info['pop'] = np.sort(step)
    def h(f):
        t = f / FPS
        for o, q in zip(obs, step): k = min(1, max(0, (t - q) / .22)); o.hide_render = bool(k <= 0); z = 1 + 1.2 * (k - 1) ** 3 + .2 * (k - 1) ** 2 if k < 1 else 1; o.scale = (max(.01, z),) * 3
    s.hooks.append(h); s.camera(lambda u, t: cp(ease((t - .55) / (D * .66))), None, .3)
# ================================================================= hover
def hologram():
    m = xray(); m.name = 'holo'; N = m.node_tree.nodes; e = next(n for n in N if n.type == 'EMISSION'); e.inputs['Color'].default_value = (.20, 1, .55, 1); e.inputs['Strength'].default_value = 1.1; return m
@shot
def h1(s):   # the task, shown by a ghost: up four metres, hold, back down
    fl = Flight('hov_g1'); D = s.dur; s.time = lambda f: 0.0; s.swarm(fl); big_night(); g = fl.at(0); i = int(np.argmin(np.abs(g[:, 0] - 3.5) + np.abs(g[:, 1] + 36.3))); a = V3(g[i]); s.info['one'] = np.array(a); hv = Flight('hov_hero', [0]); o0 = hv.at(0)[0, :3]; hv.off[:] = [a.x - o0[0], a.y - o0[1], 0]
    w3, w5, w7 = word('h1', 'd1', '사'), word('h1', 'd1', '이'), word('h1', 'd1', '착륙'); s.rampt([(0, 0), (w3 - .15, 0), (w3 + .75, 1.15), (w7 - .15, 2.65), (w7 + .75, 3.7), (max(D, w7 + 1.0), 4.4)]); r, b, W = s.hero(hv); recolor(b, W, hologram()); [setattr(q, 'visible_shadow', False) for q in [b] + list(W)]; s.camera(lambda u, t: (a + Vector((lerp(-10.5, -9.0, ease(u)), lerp(-11.5, -10.4, ease(u)), 1.7)), a + Vector((1.2, 1.0, 2.3)), 28), None, .4)
@shot
def h2(s):
    fl = Flight('hov_g1'); s.rampt([(0, 0), (.95, .0 + .02), (s.dur - 1.5, 3.9), (s.dur, 6.7)]); s.swarm(fl); big_night(); s.jets(fl); s.sparks(fl); s.camera(lambda u, t: ((lerp(-50, -42, u), -61, lerp(8, 6.2, u)), (4, -4, 2.0), 27), None, .9)
@shot
def h3(s):
    fl = Flight('hov_g25'); D = s.dur; s.rampt([(0, .10), (1.0, 1.0), (D - .9, 3.9), (D, 5.6)]); s.swarm(fl); big_night(); s.jets(fl); s.sparks(fl); s.camera(lambda u, t: ((34, -41, 1.9), (-12, -12, 2.6), 27), None, 1.0)
@shot
def h4(s):   # nobody moves
    fl = Flight('lazy'); s.time = lambda f: 6.5; s.swarm(fl); big_night(); g = fl.at(6.5); i = int(np.argmin(np.abs(g[:, 0] - 3.5) + np.abs(g[:, 1] + 24))); a = V3(g[i]); s.info['one'] = np.array(a); s.camera(lambda u, t: (a + Vector(mix((-13.0, -11.0, 4.6), (-5.6, -6.6, 1.5), ease(u * 1.05))), a + Vector(mix((5, 5, .2), (1.2, 1.2, .25), ease(u))), lerp(30, 36, u)), None, .12)
@shot
def h5(s):
    fl = Flight('lazy'); s.slow(3, .8); s.swarm(fl); big_night(); s.camera(lambda u, t: ((lerp(30, 26, u), -63, 17), (2, -8, 0), 30), None, .3)
@shot
def h6(s):
    fl = Flight('wheelie'); s.rampt([(0, .0), (.9, .15), (s.dur, 5.2)]); s.swarm(fl); big_night(); spot((-16, -70, 8), (-4, -49, 1), 60000, 75, 1.0, (1, .95, .88), 1.5); s.jets(fl, 1.2, .8); s.sparks(fl); s.camera(lambda u, t: ((lerp(-15.5, -4.5, ease((t - .8) / 6.5)), -60.8, 1.35), (lerp(-8.5, .5, ease((t - .8) / 6.5)), -49.6, 1.25), 31), 5.6, .35)
@shot
def h7(s):
    fl = Flight('hov_g50'); s.slow(.05, .8); s.swarm(fl); big_night(); s.jets(fl); s.camera(lambda u, t: ((-24, -34, 1.5), (8, -8, 3.8), 28), None, .6)
@shot
def h8(s):
    fl = Flight('hov_g75'); s.rampt([(0, .9), (1.0, 2.0), (s.dur, 6.2)]); s.swarm(fl); big_night(); s.jets(fl); s.camera(lambda u, t: (mix((-52, -62, 7), (-64, -78, 24), ease(u)), (0, -4, 1.8), 28), None, .4)

# ================================================================= ramp
@shot
def r1(s):
    fl = Flight('ramp_hero', [0]); s.time = lambda f: 0.0; s.hero(fl); ramp_set(); s.follow(fl, (-40, -11, 5), 1.5); s.follow(fl, (-22, 9, 5), 1.0, col=(.6, .8, 1)); fog((-12, 0, 1.2), (60, 30, 2.4), .02); s.camera(lambda u, t: (mix((-33.5, -5.2, 1.0), (-41, -8.6, 2.3), ease(u)), mix((-24, 0, 1.5), (-11, 0, 5.9), ease(u * 1.2)), lerp(34, 28, ease(u))), None, .4)
@shot
def r2(s):
    D = s.dur; W = word('r2', 'e2', '거꾸로'); fl = Flight('ramp_hero', [0]); s.rampt([(0, .45), (1.4, 1.20), (2.6, 1.72), (W - .5, 2.30), (W + .2, 2.60), (D, 2.99)]); s.hero(fl); ramp_set(); s.smoke('ramp', 30); s.follow(fl, (-12, -26, 7), .9); s.follow(fl, (-24, 8, 4), .6, col=(.65, .82, 1))
    def c(u, t): p = smooth(fl, s, t, w=.14); k = ease((t - 1.3) / (W - 1.6)); return mix((p.x - 8.5, -8.8, 1.8), (-9.0, -17.5, 9.2), k), p + Vector((0, 0, -.5 * k)), lerp(30, 40, k)
    s.camera(c, None, .7)
@shot
def r3(s):   # climbs, loses the wall, drops flat on its roof
    fl = Flight('ramp_g12', [23]); D = s.dur; TH = 6.40; s.rampt([(0, 1.45), (1.2, 2.75), (2.1, 4.0), (3.55, TH - .04), (4.3, TH + .55), (D, TH + 1.5)]); h = s.hero(fl); ramp_set(); s.wreck(fl, 0, h, after=5, kick=3.0); s.dust('d_r3', t0=6.3); s.smoke('r3'); s.sparks(fl, 1.6); s.follow(fl, (-30, -18, 9), 1.0); s.follow(fl, (-24, 16, 6), .7, col=(.65, .82, 1)); spot((-20, -16, 7), (-9, 3, .5), 12000, 60, .9)
    def c(u, t): p = smooth(fl, s, t, w=.25); return (-20.5, -8.5, 1.5), Vector(mix((1.0, 0, 6.5), p, .86)), lerp(25, 29, ease((t - 2.2) / 1.6))
    s.camera(c, None, 1.0)
@shot
def r4(s):   # five cars, well apart, each doing the whole trick
    c = [2, 5, 6, 9, 13]; fl = Flight('ramp_g150', c, dly=[0, .85, 1.7, 2.55, 3.4]); s.slow(2.35, 1.08); s.swarm(fl); ramp_set(); s.jets(fl); [s.follow(fl, (-38 + 3 * i, -30, 8), .8, angle=13, i=i) for i in range(5)]; [s.follow(fl, (-30, 24 - 2 * i, 14), .7, angle=13, i=i, col=(.62, .80, 1)) for i in range(5)]; s.camera(lambda u, t: ((-34, -22, 2.6), (-11.0, 0, 8.2), 30), None, .6)
@shot
def r5(s):
    fl = Flight('ramp_hero', [0]); D = s.dur; s.rampt([(0, .55), (1.0, 1.35), (2.5, 2.35), (4.6, 3.05), (6.4, 4.35), (7.35, 5.15), (D, 6.3)]); s.hero(fl); ramp_set(); s.smoke('ramp', 30); s.belly(fl); s.follow(fl, (-34, -26, 9), 1.5); s.follow(fl, (-26, 24, 16), 1.6, col=(.62, .80, 1)); s.follow(fl, (-46, 6, 5), .8, col=(.75, .86, 1))
    def c(u, t): p = smooth(fl, s, t, w=.25); k = ease((t - 3.2) / 3.5); q = Vector(mix((-23, -17, 4.0), (-31.5, -10.5, 1.4), k)); z = min(62, max(30, 2.15 * (p - q).length)); return tuple(q), mix(p, (p.x, p.y, p.z * .94 + .2), 1), lerp(33, z, ease((t - 1.6) / 1.5))
    s.camera(c, None, .5)

# ================================================================= kickflip
def flip_set(s, f=True): night(lights=(), redy=30); lineup(); flip_lights(); fogbank(s)
@shot
def f1(s):
    fl = Flight('flip_hero', [0]); s.time = lambda f: 0.0; s.hero(fl); flip_set(s); s.camera(lambda u, t: (mix((-14.5, -8.2, 1.0), (11.5, -9.2, 1.5), ease(u)), mix((-7, 0, 1.0), (4.5, 0, 1.7), ease(u)), 30), 4.0, .35)
@shot
def f2(s):
    fl = Flight('f2mix', None, dly=[.0, .55, 1.25, 1.75, .30, .95, 1.55, .75, 1.95]); s.rampt([(0, 1.05), (s.dur - .8, 4.2), (s.dur, 5.3)]); s.swarm(fl); flip_set(s); s.jets(fl); s.sparks(fl, 1.4); spot((12, -26, 9), (8, -7, .5), 22000, 60, .9); s.camera(lambda u, t: ((5.5, -25.5, 2.1), (3.6, 0, 3.3), 29), None, 1.2)
@shot
def f3(s):
    fl = Flight('flip_ram', [2]); D = s.dur; TH = 2.63; WE = word('f3', 'f3', -1, True) - .12; s.rampt([(0, .25), (1.5, .95), (WE - 1.6, 1.85), (WE, TH - .02), (WE + .9, TH + .5), (D, TH + 1.25)]); h = s.hero(fl); flip_set(s); [floodlight(p, (28, 0, 1), energy=9000) for p in ((44, 24, 9), (18, 26, 9))]; spot((20, -20, 7), (28, 0, 1), 16000, 50, .8); s.wreck(fl, 0, h, kick=3.0); s.dust('d_f3', t0=2.5); s.smoke('ram'); s.sparks(fl, 1.6); s.follow(fl, (18, -30, 11), 1.0); s.follow(fl, (24, 26, 12), .6, col=(.65, .82, 1))
    def c(u, t): p = smooth(fl, s, t, w=.22); k = ease((t - WE + 2.2) / 1.7); return mix((p.x - 1.5, -17.5, 2.4), (41.0, -11.5, 1.2), k), Vector(mix(p, (p.x, p.y * .6, max(p.z * .75, .9)), k)), lerp(30, 31, u)
    s.camera(c, None, .8)
@shot
def f4(s):
    n = 30; fl = Flight('flip_ram', range(4, 4 + n), dly=delays(n, .27)); s.slow(2.45, 1.0); s.swarm(fl); flip_set(s); [floodlight(p, (28, 0, 1), energy=9000) for p in ((49, 24, 9), (21, 26, 9))]; spot((29, -24, 8), (29, 0, 1), 26000, 60, .8); s.jets(fl); s.sparks(fl); s.camera(lambda u, t: ((40.5, -13.0, 2.0), (25.5, 0, 2.5), 26), None, 1.4)
@shot
def f5(s):
    n = 24; fl = Flight('flip_barrel', range(n), dly=delays(n, .12)); s.slow(1.2, .8); s.swarm(fl); flip_set(s); s.jets(fl); s.camera(lambda u, t: ((-12, -15, 1.6), (2, 0, 5.6), 25), None, .8)
@shot
def f6(s):
    fl = Flight('flip_hero', [0]); D = s.dur; s.rampt([(0, .15), (1.0, .85), (D - .9, 2.32), (D, 2.75)]); s.hero(fl); flip_set(s); s.smoke('flip', 30); s.belly(fl); s.follow(fl, (-22, -26, 9), .6); s.camera(lambda u, t: (mix((-5, -25, 1.9), (3.0, -22, 1.6), ease(u)), mix(mix((-5.0, 0, 4.2), (1.5, 0, 4.9), ease((t - .3) / 3)), smooth(fl, s, t, w=.3), .8 * ease((t - D + 2.6) / 2.2)), lerp(30, 33, ease(u))), None, .45)
@shot
def f7(s):
    fl = Flight('flip_hero', [0]); s.rampt([(0, 2.55), (s.dur, 4.7)]); s.hero(fl); flip_set(s); [floodlight(p, (36, 0, 1), energy=9000) for p in ((62, 22, 9), (30, 26, 9))]; spot((44, -20, 7), (36, 0, 1), 16000, 50, .8); s.smoke('flip', 30); s.belly(fl); s.follow(fl, (48, -22, 9), 1.0); s.follow(fl, (30, 24, 11), .6, col=(.65, .82, 1)); s.camera(lambda u, t: ((47.5, -4.6, .8), mix(smooth(fl, s, t, w=.2), (36, 0, .8), .25), 36), None, .6)

# ================================================================= gap
@shot
def g1(s):   # over the driver's shoulder at the gap
    fl = Flight('gap_hero', [0]); s.time = lambda f: 0.0; s.hero(fl); city(); p = V3(fl.at(0)[0]); spot((p.x - 8, -9, 6), (p.x, 0, .5), 5000, 45, .9, (1, .95, .9)); s.camera(lambda u, t: (mix((p.x - 8.2, -3.4, 1.0), (p.x - 7.0, -2.7, 1.7), ease(u)), mix((p.x + 8, .2, 1.7), (p.x + 12, .1, 2.6), ease(u)), lerp(30, 34, u)), None, .3)
class Pose(Still):
    def __init__(s, p, q=(1, 0, 0, 0)): super().__init__(); s.r[0, :3] = p; s.r[0, 3:7] = q
@shot
def g2(s):
    s.hero(Pose((-8.4, 0, .42))); city(); area((-15, -5, 5), (-8.4, 0, .5), 3, 500, (1, .95, .9)); s.camera(lambda u, t: (mix((-19.5, -.9, 1.7), (-17.4, -.2, 1.9), ease(u)), (-3, 0, 2.2), 36), None, .25)
@shot
def g3(s):   # straight on: the nose fits, the rest does not
    from crash import crack; fl = Flight('gap_jam', [0]); TH = 1.50; s.rampt([(0, .92), (.55, 1.34), (.95, TH + .02), (1.6, TH + .55), (s.dur, 3.35)]); h = s.hero(fl); city(); H = s.wreck(fl, 0, h, n=60, lose=False, kick=3.0); crack(s, [(-3.014, 1.10, 2.75), (-3.014, -1.08, 2.35), (-3.014, -1.12, 4.7)], TH, size=.80, ok=lambda x, y, z: abs(y) > .885); s.smoke('g3'); s.dust('d_g3', t0=1.4, dens=.13, col=(.66, .56, .50)); s.sparks(fl, 1.4); spot((-15, -5, 6), (-4, 0, 2.6), 11000, 50, .8, (1, .96, .9)); spot((-13, 6, 3), (-3, 0, 2.5), 4000, 50, .8, (.7, .8, 1)); s.camera(lambda u, t: (mix((-14.5, -2.2, 1.7), (-12.2, -2.9, 2.0), ease((t - 1.0) / 2.5)), (-3.6, -.1, 2.55), 33), None, .9)
@shot
def g4(s):
    fl = Flight('gap_hero', [0]); D = s.dur; s.rampt([(0, .55), (1.5, 1.38), (D - 1.5, 2.22), (D, 3.1)]); s.hero(fl); city(); s.smoke('gap', 30); s.belly(fl, .7); s.follow(fl, (-46, -3.5, 7), 1.5, angle=16); s.follow(fl, (44, 2.5, 13), 1.5, angle=16, col=(1, .70, .46)); spot((-20, -6, 3), (-4, 0, 5), 9000, 40, .8, (1, .97, .93), .6); spot((14, 5, 8), (1, 0, 5), 7000, 50, .8, (1, .75, .5), .6)
    def c(u, t): p = smooth(fl, s, t, w=.12); k = ease((t - 1.0) / 2.0); q = mix((p.x - 9.5, p.y - 2.4, p.z - 1.2), (p.x - 7.0, -.05, p.z + .15), k); return (q[0], q[1], max(1.0, q[2])), mix(p, (p.x + 5, 0, p.z - .1), .5 * k), lerp(30, 25, k)
    s.camera(c, None, .45)
@shot
def g5(s):   # from the far side: one after the other out of the slit, landing past the camera
    n = 60; fl = Flight('gap_all', [int(i) for i in np.random.default_rng(3).permutation(512)[:n]], dly=delays(n, .155)); s.slow(4.2, 1.0); s.swarm(fl, clear=2.6); city(); s.jets(fl); spot((40, 14, 11), (16, 0, 2), 90000, 60, .9, (1, .92, .85), 1.0); spot((26, -14, 8), (10, 0, 3), 36000, 60, .9, (.7, .8, 1), 1.0); s.camera(lambda u, t: ((33.5, lerp(-7.8, -7.0, u), 2.5), (13, 0, 2.7), 27), None, .5)
# ================================================================= the wall show
@shot
def s1(s):
    fl = Flight('show_hero', [0]); s.time = lambda f: 0.0; s.hero(fl); w = show(); s.water('calm', w); s.camera(lambda u, t: (mix((-31.5, -5.8, 1.5), (-29.5, -3.6, 3.4), ease(u)), mix((-14, .4, 2.0), (-6, 0, 3.0), ease(u)), lerp(27, 30, u)), None, .3)
def wall_(s, x, y, z, side):
    """one hole, straight on"""
    s.time = lambda f: 0.0; w = show(); s.water('calm', w); s.hero(Pose((-60, 0, .42))); d = 9.5; s.camera(lambda u, t: ((x - d + .5 * u, y + side, z + .5), (x, y, z), 32), None, .2)
@shot
def s1a(s): wall_(s, 0, 0, 3.3, -1.6)
@shot
def s1b(s): wall_(s, 15, .9, 5.0, 1.6)
@shot
def s1c(s): wall_(s, 30, -.6, 4.6, -1.6)
@shot
def s2a(s):
    fl = Flight('show_g6', [23]); s.rampt([(0, .55), (1.0, 1.26), (1.35, 1.40), (s.dur, 2.95)]); s.hero(fl); w = show(); s.water('s2a', w); s.spray('w_s2a', t0=1.4); s.smoke('s2a'); s.camera(lambda u, t: ((-10.6, -7.6, 1.3), mix((-1.5, -.1, 3.2), smooth(fl, s, t, w=.2), .80 * ease((t - 1.1) / .6)), 27), None, 1.0)
@shot
def s2b(s):
    fl = Flight('show_g1', list(range(3, 27, 2))); s.rampt([(0, 1.62), (.6, 2.2), (s.dur, 3.55)]); s.swarm(fl); w = show(); s.water('s2b', w); s.spray('w_s2b', t0=1.3); s.jets(fl); s.camera(lambda u, t: ((-11.5, 8.6, 1.3), (-3.2, -.6, 2.0), 25), None, 1.4)
@shot
def s2c(s):   # wriggles into the sideways hole, gets wedged half way and see-saws there (full-skin contact replay)
    fl = Flight('show_g45d', [55]); s.rampt([(0, 1.72), (.42, 2.28), (.75, 2.62), (1.7, 4.15), (s.dur, 6.6)]); s.hero(fl); w = show(); s.water('calm', w); s.smoke('s2c'); s.camera(lambda u, t: ((lerp(4.6, 7.6, ease(u * 1.4)), lerp(-6.6, -5.6, ease(u * 1.4)), 5.0), (lerp(12.4, 14.7, ease(u * 1.4)), .85, lerp(4.4, 4.1, ease(u * 1.4))), lerp(31, 25, ease(u * 1.4))), None, .8)
def thin_foam(s, t0, t1, lo=.04):
    """finer froth instead of marbling, and it thins out once the water has calmed down"""
    e = __import__('os').environ; N, L = (m := bpy.data.materials['water']).node_tree.nodes, m.node_tree.links; n = [x for x in N if x.type == 'TEX_NOISE' and x.inputs['Distortion'].default_value > 1][0]; n.inputs['Distortion'].default_value = 0; n.inputs['Scale'].default_value = 19; n.inputs['Detail'].default_value = 3
    a = [x for x in N if x.type == 'ATTRIBUTE'][0].outputs['Fac'].links[0]; dst = a.to_socket; src = a.from_socket; L.remove(a); q = N.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; L.new(src, q.inputs[0]); L.new(q.outputs[0], dst)
    s.hooks.append(lambda f: setattr(q.inputs[1], 'default_value', lerp(1, lo, ease(min(1, max(0, (s.time(f) - t0) / (t1 - t0)))))))
def wet(keep=.12):
    """glass and paint under water hardly reflect (1.5 against 1.33 instead of 1.0): fade coat and specular out below the surface"""
    lv = __import__('levels').SHOW_POOL['level']
    for m in bpy.data.materials:
        if not m.use_nodes or m.name.split('.')[0] in ('water', 'drop', 'tiles'): continue
        N, L = m.node_tree.nodes, m.node_tree.links; B = [b for b in N if b.type == 'BSDF_PRINCIPLED' and b.inputs['Metallic'].default_value < .5]
        if not B: continue
        sp = N.new('ShaderNodeSeparateXYZ'); L.new(N.new('ShaderNodeNewGeometry').outputs['Position'], sp.inputs[0]); r = N.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; L.new(sp.outputs['Z'], r.inputs[0])
        for k, v in ((1, lv - .05), (2, lv + .01), (3, keep), (4, 1)): r.inputs[k].default_value = v
        for b in B:
            for k in ('Coat Weight', 'Specular IOR Level'):
                i = b.inputs[k]
                if i.is_linked or i.default_value == 0: continue
                q = N.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; q.inputs[1].default_value = i.default_value; L.new(r.outputs[0], q.inputs[0]); L.new(q.outputs[0], i)
@shot
def s3(s):   # hits the water, bobs up, floats - and then fills
    fl = Flight('show_g6', [2]); D = s.dur; WE = word('s3', 'h3', -1); s.rampt([(0, 4.42), (.7, 5.0), (1.5, 5.9), (WE, 7.35), (D - .3, 9.1), (D, 9.4)]); s.hero(fl); w = show(); s.water('s3', w); s.spray('w_s3', t0=4.4); wet(); thin_foam(s, 5.6, 7.6); p = fl.at(5.5)[0]; s.camera(lambda u, t: ((float(p[0]) + 5.4, float(p[1]) - 7.4, lerp(1.5, 2.7, ease(u))), (float(p[0]) - .1, float(p[1]), lerp(.15, -.45, ease(u))), lerp(34, 38, ease(u))), 5.6, .5)
@shot
def s4(s):
    fl = Flight('show_hero', [0]); D = s.dur; s.rampt([(0, .25), (1.0, .95), (D - 1.4, 2.85), (D, 4.3)]); s.hero(fl); w = show(); s.water('calm', w); s.smoke('show')
    def c(u, t):   # the camera itself threads all three holes
        p = smooth(fl, s, t, w=.12); k = ease((t - .6) / 1.2); cx = p.x - lerp(10.5, 7.6, k); X = (-24, -8, -1.2, 1.2, 13.8, 16.2, 28.8, 31.2, 42, 60)
        return (cx, float(np.interp(cx, X, (-2.2, -.9, 0, 0, .78, .78, -.6, -.6, 0, 0))), float(np.interp(cx, X, (2.6, 3.1, 3.42, 3.42, 5.0, 5.0, 4.45, 4.45, 2.6, 1.7)))), mix(p, (p.x + 6, p.y, p.z), .35), lerp(28, 26, k)
    s.camera(c, None, .5)

# ================================================================= parking
@shot
def p1(s):
    fl = Flight('park_hero', [0]); s.time = lambda f: 0.0; s.hero(fl); street(); p = V3(fl.at(0)[0]); s.camera(lambda u, t: (mix((p.x - 8.6, p.y - 2.6, 1.1), (p.x - 6.8, p.y - 3.6, 2.7), ease(u)), mix((p.x + 6, -2.4, .8), (p.x + 11, -1.2, .7), ease(u)), lerp(32, 34, u)), None, .3)
@shot
def p2(s):
    fl = Flight('park_hero', [0]); s.time = lambda f: 99.0; s.hero(fl); street(trees=False); s.camera(lambda u, t: ((0, -1.4, lerp(15.5, 14.2, ease(u))), (0, -.39, 0), 38), None, .1)
@shot
def p3(s):
    fl = Flight('park_g1', [116, 84], dly=[.30, 0]); s.rampt([(0, 4.2), (2.3, 6.9), (s.dur, 7.95)]); s.swarm(fl, clear=3); street(); s.jets(fl, day=True); s.sparks(fl); s.camera(lambda u, t: ((lerp(-2.6, -1.2, ease(u)), lerp(-10.8, -9.8, ease(u)), 2.4), (5.2, -.1, 1.25), 27), None, .8)
@shot
def p4(s):
    fl = Flight('park_hero', [0]); D = s.dur; s.rampt([(0, .12), (1.0, .72), (4.4, 2.05), (6.0, 2.85), (D, 4.6)]); s.hero(fl); street(); s.smoke('park', 30, day=True); s.camera(lambda u, t: (mix((-9.5, -9.6, 1.5), (4.6, -8.2, 1.35), ease((t - .5) / (D * .8))), mix(smooth(fl, s, t, w=.3), (-.3, 0, .9), ease((t - 4.2) / 2)), lerp(28, 36, ease((t - 4.2) / 3))), None, .4)

# ================================================================= finale
@shot
def z1(s):
    fl = Flight('hov_g10'); s.slow(.2, .85); s.swarm(fl); big_night(); s.jets(fl); s.sparks(fl); s.camera(lambda u, t: ((lerp(-20, 8, u), -30, lerp(34, 40, u)), (lerp(-8, 14, u), 0, 0), 30), None, .5)
@shot
def z2a(s):
    fl = Flight('ramp_hero', [1]); s.slow(2.35, .55); s.hero(fl); ramp_set(); s.smoke('ramp', 30); s.belly(fl); s.camera(lambda u, t: ((-20, 6.5, 9), smooth(fl, s, t, 0, .3), 32), None, .5)
@shot
def z2b(s):
    fl = Flight('flip_hero', [0]); s.slow(1.18, .5); s.hero(fl); flip_set(s); s.smoke('flip', 30); s.belly(fl); s.camera(lambda u, t: ((15.5, -7.5, 5.2), smooth(fl, s, t, 0, .3), 30), None, .5)
@shot
def z2c(s):
    fl = Flight('gap_hero', [0]); s.slow(1.72, .5); s.hero(fl); city(); s.smoke('gap', 30); spot((14, 5, 8), (1, 0, 5), 9000, 50, .8, (1, .85, .7), .6); s.camera(lambda u, t: ((15.5, .5, 4.9), (0, .2, 5.1), 45), None, .5)
@shot
def z2d(s):
    fl = Flight('park_hero', [0]); s.slow(1.0, .75); s.hero(fl); street(); s.smoke('park', 30, day=True); s.camera(lambda u, t: ((6.4, -6.8, 1.4), mix(smooth(fl, s, t, 0, .3), (-.5, 0, 2.2), .4), 30), None, .5)
def mix3(a, b, k): return mix(a[0], b[0], k), mix(a[1], b[1], k), lerp(a[2], b[2], k)
def form_cam(t): return (112, lerp(-14, 0, ease(t / 6)), lerp(6, 20, ease(t / 6))), (0, 0, lerp(16, 26.5, ease(t / 4.5))), lerp(34, 36, ease(t / 6))
@shot
def z3(s):
    fl = Flight('form'); s.rampt([(0, 0), (3.5, 1.6), (6.0, 4.3), (s.dur, 5.6)]); s.swarm(fl); big_night(70); [spot((95, y, 6), (0, y * .5, 26), 420000, 46, .9, (.86, .93, 1), 2.0) for y in (-46, 0, 46)]; s.jets(fl, 3.0, 1.3, ground=True); s.camera(lambda u, t: form_cam(t), None, .25)
@shot
def z4(s):   # out of gas: the letters come apart, a wall of dust, and what is left
    sys.path.insert(0, ROOT + '/src'); from scatter import scatter
    fl = Flight('form'); fl.r, land = scatter(np.asarray(fl.r, np.float32), fl.hz); D = s.dur; C = word('z3', 'j4', -1, True) - CUT_[0]['z3']['dur']; s.rampt([(0, 5.6), (C - .1, 7.52), (C + 1.2, 8.45), (C + 4.5, 12.6), (D, 12.95)]); s.swarm(fl); big_night(70); [spot((95, y, 6), (0, y * .5, 26), 420000, 46, .9, (.86, .93, 1), 2.0) for y in (-46, 0, 46)]; spot((-40, 0, 14), (6, 0, 2), 260000, 110, .9, (.70, .82, 1), 2.0); s.jets(fl, 3.0, 1.3); s.sparks(fl, 2.0); s.dust('d_z4', t0=8.6, dens=.055, col=(.74, .74, .78))
    for q in (.10, .3, .5, .7, .9): s.kicks.append((s.sec_of(float(np.quantile(land, q))), 1.7))
    s.camera(lambda u, t: mix3(form_cam(99), ((80, -16, 17.0), (0, 0, 7.0), 28), ease((t - C - .3) / 5.0)), None, .25)
@shot
def thumb(s):
    """still for the thumbnail: one big wreck in front, the car that learned to hover behind it, the wrecks of generation 25 all around"""
    from crash import hits, dent
    fl = Flight('hov_hero', [0]); s.time = lambda f: 2.02 + f / FPS * .3; w = Flight('hov_g25'); w.r = w.r[-3:]; r = w.r[-1]; cam_, at_ = np.array([-12.6, -8.4, 1.05]), np.array([-8.2, -4.55, 1.0]); d = np.linalg.norm(r[:, :2], axis=1); w.r[:, (d < 4.6) | (np.linalg.norm(r[:, :2] - cam_[:2], axis=1) < 6.5) | (np.linalg.norm(r[:, :2] - at_[:2], axis=1) < 5.2), 2] -= 60
    s.swarm(w, clear=0); s.hero(fl); star = Flight('hov_g25', [247]); star.r = star.r[-3:].copy(); q = Quaternion((0, 0, 1), math.radians(74)) @ Quaternion((1, 0, 0), math.radians(168)) @ Quaternion((0, 1, 0), math.radians(5)); star.r[:, 0, :3] = (at_[0], at_[1], .74); star.r[:, 0, 3:7] = tuple(q); star.r[:, 0, 7:17] = 0
    _, b, W = s.hero(star, name='wreck'); g = Flight('ramp_g12', [23]); H = [h for h in hits(g.r[:, 0], g.hz, 4.5) if h[0] >= 5]; me, co, K = dent(b.data, H[:5], .10, 1); me.vertices.foreach_set('co', K[-1][1].astype(np.float32).ravel()); b.data = me; W[1].rotation_mode = 'XYZ'
    big_night(); s.smoke('hov', 30); s.belly(fl); s.follow(fl, (10, -20, 7), 1.5); s.follow(fl, (-14, 12, 9), 2.4, col=(.45, .72, 1)); spot((-6, -19, 8), (-8, -4.5, .8), 24000, 50, .9, (1, .95, .88), 1.2); spot((-3, 6, 7), (-8, -4.5, .8), 16000, 50, .9, (.55, .75, 1), .8)
    s.camera(lambda u, t: (tuple(cam_), (-5.6, -.7, 2.35), 29), None, .0)

if __name__ == '__main__':
    q = sys.argv[1]; opt = dict(a.split('=') for a in sys.argv[2:] if '=' in a); D = json.load(open(ROOT + '/edit/durs.json')); names = [a for a in sys.argv[2:] if '=' not in a]
    for a in names:
        n, _, d = a.partition(':'); base = {'c3w': 'c3', 'c3c': 'c3'}.get(n, n); d = float(d) if d else D.get(base, .2)
        try: s = Shot(n, d, q, int(opt['spp']) if 'spp' in opt else None); t = time.time(); SH[n](s); print(f'built {n} {time.time() - t:.1f}s', flush=True); s.run(opt.get('out', f'{ROOT}/out/{q}') + '/' + n, int(opt.get('a', 0)), int(opt['b']) if 'b' in opt else None, int(opt.get('step', 1)))
        except Exception as e: import traceback; print('ERROR', n, traceback.format_exc()[-900:], flush=True)
