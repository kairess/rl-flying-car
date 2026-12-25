"""City at dusk with the 1.72 m gap, the game-show pool, the sunny parking street. Builds on env.py."""
from env import *
import random
B_ = LV.BUILD

# ------------------------------------------------------------------ materials
def attr_uv(N): return N.new('ShaderNodeUVMap').outputs[0]
def brick(name, col, mortar=(.16, .15, .14), rough=.85, scale=1.0):
    m = mat(name, rough=rough); N, L, B = nodes(m); uv = attr_uv(N); t = N.new('ShaderNodeTexBrick'); L.new(uv, t.inputs['Vector']); t.inputs['Scale'].default_value = 1; t.inputs['Brick Width'].default_value = .24 * scale; t.inputs['Row Height'].default_value = .082 * scale; t.inputs['Mortar Size'].default_value = .008; t.inputs['Mortar Smooth'].default_value = .3; t.inputs['Color1'].default_value = (*col, 1); t.inputs['Color2'].default_value = (*[c * .62 for c in col], 1); t.inputs['Mortar'].default_value = (*mortar, 1)
    g = N.new('ShaderNodeNewGeometry').outputs['Position']; n = noise(N, L, g, .35, 6, .65); d = ramp(N, L, n, [(.3, .55), (.7, 1.0)]); mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; q = [i for i in mul.inputs if i.enabled]; q[0].default_value = 1; L.new(t.outputs['Color'], q[1]); L.new(d, q[2]); L.new([o for o in mul.outputs if o.enabled][0], B.inputs['Base Color'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .5; bp.inputs['Distance'].default_value = .008; bp.invert = True; L.new(t.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], B.inputs['Normal']); return m
def plaster(name, col, rough=.8):
    m = mat(name, rough=rough); N, L, B = nodes(m); g = N.new('ShaderNodeNewGeometry').outputs['Position']; mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, .18); L.new(g, mp.inputs[0]); a = noise(N, L, mp.outputs[0], 1.6, 7, .68, .3); b = noise(N, L, g, 22, 4, .6); L.new(mixc(N, L, ramp(N, L, a, [(.36, 0), (.66, 1)]), [c * .66 for c in col], col), B.inputs['Base Color']); bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .2; bp.inputs['Distance'].default_value = .006; L.new(b, bp.inputs['Height']); L.new(bp.outputs[0], B.inputs['Normal']); return m
def lit(name, tex, s, tint=(1, 1, 1)):
    """a room behind glass: picture atlas used as light, plus a glossy pane"""
    m = mat(name, (.01, .01, .012), .07, 0, 0, (1, 1, 1), s); N, L, B = nodes(m); t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{ROOT}/assets/tex/{tex}.png', check_existing=True); L.new(attr_uv(N), t.inputs[0]); mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; q = [i for i in mul.inputs if i.enabled]; q[0].default_value = 1; L.new(t.outputs[0], q[1]); q[2].default_value = (*tint, 1); L.new([o for o in mul.outputs if o.enabled][0], B.inputs['Emission Color']); return m
def cell(k, C, R, a=0., b=1.):
    """uv corners of atlas cell k (columns C, rows R), a..b = horizontal part of it"""
    x, y = k % C, k // C; u0, u1 = (x + .004 + a * .992) / C, (x + .004 + b * .992) / C; v0, v1 = 1 - (y + .996) / R, 1 - (y + .004) / R; return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]

class MB:
    """mesh builder with uvs and material slots"""
    def __init__(s): s.v, s.f, s.i, s.uv, s.m = [], [], [], [], []
    def mi(s, m):
        if m not in s.m: s.m.append(m)
        return s.m.index(m)
    def quad(s, p, m, uv=None):
        k = len(s.v); s.v += [tuple(q) for q in p]; s.f.append(tuple(range(k, k + len(p)))); s.i.append(s.mi(m)); s.uv += uv or [(0, 0), (1, 0), (1, 1), (0, 1)][:len(p)]
    def box(s, c, d, m):
        x, y, z = c; a, b, e = [t / 2 for t in d]; P = [(x - a, y - b, z - e), (x + a, y - b, z - e), (x + a, y + b, z - e), (x - a, y + b, z - e), (x - a, y - b, z + e), (x + a, y - b, z + e), (x + a, y + b, z + e), (x - a, y + b, z + e)]
        for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): s.quad([P[i] for i in q], m, [(P[i][0] + P[i][1], P[i][2]) for i in q])
    def make(s, name):
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f); [me.materials.append(m) for m in s.m]; me.polygons.foreach_set('material_index', s.i); u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', np.array(s.uv, np.float32).ravel()); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o

def facade(M, O, U, Lu, H, Nn, wall, frame, panes, rnd, fl=3.3, cw=2.6, ww=.62, wh=.58, z0=0, rec=.16, shop=None, sill=None):
    """windows with real recesses on one rectangular wall. O origin (left bottom seen from outside), U unit vector to the right, Nn outward normal"""
    O, U, Nn = Vector(O), Vector(U), Vector(Nn); Z = Vector((0, 0, 1)); nx = max(1, round(Lu / cw)); cw = Lu / nx; nf = max(1, round((H - z0) / fl)); fl = (H - z0) / nf; P = lambda u, z, d=0: O + U * u + Z * z - Nn * d
    if z0 > 0:
        if shop:
            m = .35; e = [(0, m), (m, Lu - m), (Lu - m, Lu)]; M.quad([P(0, 0), P(m, 0), P(m, z0), P(0, z0)], wall, [(0, 0), (m, 0), (m, z0), (0, z0)]); M.quad([P(Lu - m, 0), P(Lu, 0), P(Lu, z0), P(Lu - m, z0)], wall, [(0, 0), (m, 0), (m, z0), (0, z0)]); M.quad([P(m, z0 - .95), P(Lu - m, z0 - .95), P(Lu - m, z0), P(m, z0)], wall, [(0, 0), (Lu, 0), (Lu, 1), (0, 1)]); n = max(1, round((Lu - 2 * m) / 2.2)); w = (Lu - 2 * m) / n; h = z0 - .95; d = .35
            M.quad([P(m, 0, 0), P(m, 0, d), P(m, h, d), P(m, h, 0)][::-1], frame); M.quad([P(Lu - m, 0, d), P(Lu - m, 0, 0), P(Lu - m, h, 0), P(Lu - m, h, d)][::-1], frame); M.quad([P(m, h, d), P(Lu - m, h, d), P(Lu - m, h, 0), P(m, h, 0)][::-1], frame)
            for k in range(n):
                a = m + k * w; sk = sk if k else rnd.randrange(8); M.quad([P(a + .05, .25, d), P(a + w - .05, .25, d), P(a + w - .05, h - .05, d), P(a + .05, h - .05, d)], shop, cell(sk, 2, 4, k / n, (k + 1) / n)); c = P(a, h / 2, d - .04); M.box(c, (abs(U.x) * .09 + abs(Nn.x) * .08, abs(U.y) * .09 + abs(Nn.y) * .08, h), frame)
            c = P(Lu / 2, .125, d - .05); M.box(c, (abs(U.x) * (Lu - 2 * m) + abs(Nn.x) * .1, abs(U.y) * (Lu - 2 * m) + abs(Nn.y) * .1, .25), frame)
        else: M.quad([P(0, 0), P(Lu, 0), P(Lu, z0), P(0, z0)], wall, [(0, 0), (Lu, 0), (Lu, z0), (0, z0)])
    for j in range(nf):
        for i in range(nx):
            a, b = i * cw, z0 + j * fl; w, h = cw * ww, fl * wh; x0, x1 = a + (cw - w) / 2, a + (cw + w) / 2; y0, y1 = b + fl * .24, b + fl * .24 + h; A, B2 = a + cw, b + fl
            for q in (((a, b), (A, b), (x1, y0), (x0, y0)), ((A, b), (A, B2), (x1, y1), (x1, y0)), ((A, B2), (a, B2), (x0, y1), (x1, y1)), ((a, B2), (a, b), (x0, y0), (x0, y1))): M.quad([P(*t) for t in q], wall, [t for t in q])
            for q in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))): M.quad([P(*q[0]), P(*q[1]), P(*q[1], rec), P(*q[0], rec)], frame)
            pm = rnd.choices(panes[0], panes[1])[0]; r1, r2 = rnd.random() * 9, rnd.random() * 9; M.quad([P(x0, y0, rec), P(x1, y0, rec), P(x1, y1, rec), P(x0, y1, rec)], pm, cell(rnd.randrange(16), 4, 4)); mid = (x0 + x1) / 2; c = P(mid, (y0 + y1) / 2, rec - .03); M.box(c, (abs(U.x) * .055 + abs(Nn.x) * .05, abs(U.y) * .055 + abs(Nn.y) * .05, h), frame)
            if sill: c = P(mid, y0 - .05, -.05); M.box(c, (abs(U.x) * (w + .2) + abs(Nn.x) * .14, abs(U.y) * (w + .2) + abs(Nn.y) * .14, .09), sill)

SIGN = {}
def sign_mat(i, es=1.5):
    k = (i, es)
    if k in SIGN: return SIGN[k]
    m = mat(f'sign{i}', (.02, .02, .02), .3); N, L, B = nodes(m); t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(ROOT + '/assets/tex/signs.png', check_existing=True); mp = N.new('ShaderNodeMapping'); n = 8; c, r = i % 2, i // 2; mp.inputs['Scale'].default_value = (.5, 1 / n, 1); mp.inputs['Location'].default_value = (c * .5, 1 - (r + 1) / n, 0); L.new(attr_uv(N), mp.inputs[0]); L.new(mp.outputs[0], t.inputs[0]); L.new(t.outputs[0], B.inputs['Emission Color']); B.inputs['Emission Strength'].default_value = es; L.new(t.outputs[0], B.inputs['Base Color']); SIGN[k] = m; return m
def sign(M, O, U, Nn, w, h, i, vertical=False, es=1.5):
    """flat light box on a wall"""
    O, U, Nn = Vector(O), Vector(U), Vector(Nn); Z = Vector((0, 0, 1)); d = .18; f = O + Nn * d; M.quad([f, f + U * w, f + U * w + Z * h, f + Z * h], sign_mat(i, es)); fr = MATS['frame']; c = O + U * w / 2 + Z * h / 2 + Nn * (d / 2 - .01); M.box(c, (abs(U.x) * (w + .06) + abs(Nn.x) * d, abs(U.y) * (w + .06) + abs(Nn.y) * d, h + .06), fr)
MATS = {}

def building(M, x0, x1, y0, y1, H, wall, rnd, faces='xXyY', shop=None, signs=(), fl=3.3, cw=2.6, lit_p=.38, plain=None, sill=None):
    fr = MATS['frame']; panes = ([MATS['dark'], MATS['w1'], MATS['w2'], MATS['w3']], [1 - lit_p, lit_p * .55, lit_p * .25, lit_p * .2]); z0 = 4.0 if shop else 0
    F = dict(x=((x0, y1, 0), (0, -1, 0), y1 - y0, (-1, 0, 0)), X=((x1, y0, 0), (0, 1, 0), y1 - y0, (1, 0, 0)), y=((x0, y0, 0), (1, 0, 0), x1 - x0, (0, -1, 0)), Y=((x1, y1, 0), (-1, 0, 0), x1 - x0, (0, 1, 0)))
    for k, (O, U, Lu, n) in F.items():
        if k in faces: facade(M, O, U, Lu, H, n, wall, fr, panes, rnd, fl, cw, z0=z0, shop=shop, sill=sill)
        else: P = lambda u, z: Vector(O) + Vector(U) * u + Vector((0, 0, z)); M.quad([P(0, 0), P(Lu, 0), P(Lu, H), P(0, H)], plain or wall, [(0, 0), (Lu, 0), (Lu, H), (0, H)])
    M.quad([(x0, y0, H), (x1, y0, H), (x1, y1, H), (x0, y1, H)], MATS['roof'])
    for c, d in (((x0 + .12, (y0 + y1) / 2), (.24, y1 - y0)), ((x1 - .12, (y0 + y1) / 2), (.24, y1 - y0)), (((x0 + x1) / 2, y0 + .12), (x1 - x0, .24)), (((x0 + x1) / 2, y1 - .12), (x1 - x0, .24))): M.box((*c, H + .4), (*d, .8), wall)
    for _ in range(3): M.box((rnd.uniform(x0 + 1, x1 - 1), rnd.uniform(y0 + 1.2, y1 - 1.2), H + .6), (rnd.uniform(.9, 2.2), rnd.uniform(.9, 1.8), 1.2), MATS['metal'])
    for (f, u, z, w, h, i) in signs:
        O, U, Lu, n = F[f]; sign(M, Vector(O) + Vector(U) * u + Vector((0, 0, z)), U, n, w, h, i)

def lamps(P, h=6.2, energy=260, col=(1, .74, .46), arm=1.5):
    """street lamps: P = [(x, y, side)] side = direction of the arm along y"""
    seg = []; hd = mat('lamphead', (.05, .05, .05), .4); em = mat('lampem', (0, 0, 0), .5, emit=col, es=30); pm = mat('lamppole', (.05, .055, .06), .45, .7)
    for x, y, s in P: seg += [((x, y, 0), (x, y, h)), ((x, y, h), (x, y + s * arm, h + .25))]; box('lh', (x, y + s * (arm + .25), h + .27), (.22, .62, .09), hd, .02); box('le', (x, y + s * (arm + .25), h + .215), (.16, .52, .02), em); l = spot((x, y + s * (arm + .25), h + .15), (x, y + s * (arm + .6), 0), energy * 12, 130, .9, col, .15, name='street')
    tubes('poles', seg, .06, pm, 8)

def road(x0, x1, hw, wet=.8, walk=3.0, lanes=True, base=(.030, .031, .034), paint=.55):
    A = asphalt('road', wet, base); mesh('road', [(x0, -hw - 30, 0), (x1, -hw - 30, 0), (x1, hw + 30, 0), (x0, hw + 30, 0)], [(0, 1, 2, 3)], A); W = mat('paint', (paint, paint, paint * .96), .6); V, F = [], []
    def strip(a, b, y, w): k = len(V); V.extend([(a, y - w / 2, .004), (b, y - w / 2, .004), (b, y + w / 2, .004), (a, y + w / 2, .004)]); F.append((k, k + 1, k + 2, k + 3))
    if lanes:
        for x in np.arange(x0, x1, 5): strip(x, x + 2.4, 0, .13)
        for s in (-1, 1): strip(x0, x1, s * (hw - .35), .12)
    if V: mesh('paint', V, F, W)

def dusk(sunset=(1.0, .36, .13), mid=(.34, .20, .30), top=(.018, .035, .10), strength=1.0, az=0.0):
    """sunset glow around azimuth az, deep blue above"""
    w = bpy.data.worlds.new('dusk'); bpy.context.scene.world = w; w.use_nodes = True; N, L = w.node_tree.nodes, w.node_tree.links; B = N['Background']; tc = N.new('ShaderNodeTexCoord').outputs['Generated']; sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc, sp.inputs[0]); d = N.new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'; L.new(tc, d.inputs[0]); d.inputs[1].default_value = (math.cos(az), math.sin(az), 0); side = ramp(N, L, d.outputs['Value'], [(.0, .12), (1.0, 1.0)])
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.2, 1.2, 7); L.new(tc, mp.inputs[0]); cl = noise(N, L, mp.outputs[0], 1.6, 8, .62, .5); z = math_(N, L, 'ADD', sp.outputs['Z'], math_(N, L, 'MULTIPLY', math_(N, L, 'SUBTRACT', cl, .5), .16)); low = mixc(N, L, side, [c * .35 for c in mid], sunset); a = mixc(N, L, ramp(N, L, z, [(.02, 0), (.20, 1)]), low, mid); c = mixc(N, L, ramp(N, L, z, [(.14, 0), (.55, 1)]), a, top); L.new(c, B.inputs[0]); B.inputs[1].default_value = strength; return w

def city(seed=3):
    global MATS
    MATS.update(frame=mat('frame', (.035, .036, .04), .4, .6), dark=mat('pane', (.006, .008, .012), .06, 0, 1), roof=mat('roof', (.06, .06, .06), .9), metal=mat('ac', (.42, .43, .44), .5, .6), w1=lit('w1', 'rooms', 1.5, (1, .86, .66)), w2=lit('w2', 'rooms', 1.0), w3=lit('w3', 'rooms', .55, (.8, .9, 1)), shop=lit('shopw', 'shops', 1.15, (1, .90, .74)), shop2=lit('shopc', 'shops', 1.05, (.90, .96, 1)))
    rnd = random.Random(seed); W = [brick('br1', (.28, .095, .055)), brick('br2', (.34, .23, .15)), plaster('pl1', (.34, .32, .29)), plaster('pl2', (.20, .23, .26)), brick('br3', (.16, .10, .08)), plaster('pl3', (.42, .36, .28))]; M = MB(); g2, d2 = B_['gap'] / 2, B_['depth'] / 2; H = B_['h']; w = B_['w']
    # the two buildings with the gap (exactly the boxes of the simulator)
    building(M, -d2, d2, g2, g2 + w, H, W[0], rnd, 'xXY', MATS['shop'], signs=[('x', .6, 3.02, 5.6, 1.4, 10), ('x', 7.0, 3.02, 5.4, 1.4, 1), ('X', .8, 3.02, 5.6, 1.4, 3)], plain=W[0], sill=MATS['metal'])
    building(M, -d2, d2, -g2 - w, -g2, H - 3.5, W[1], rnd, 'xXy', MATS['shop2'], signs=[('x', .5, 3.02, 5.6, 1.4, 2), ('x', 6.9, 3.02, 5.4, 1.4, 11), ('X', 6.4, 3.02, 5.6, 1.4, 0)], plain=W[2], sill=MATS['metal'])
    M.box((0, -g2 - w / 2, H - 1.75), (6, w, 3.5), W[1])
    idx = [4, 5, 7, 8, 9, 12, 13, 14, 15, 6, 0, 3]; k = 0
    for s in (-1, 1):
        x = -78
        while x < -14: L_ = rnd.choice([9, 11, 13]); x1 = min(x + L_, -13); y = 11.5; h = rnd.choice([13.2, 16.5, 19.8, 26.4]); f = 'Y' if s < 0 else 'y'; building(M, x, x1 - .05, *((y, y + 12) if s > 0 else (-y - 12, -y)), h, rnd.choice(W), rnd, f + 'xX', rnd.choice([MATS['shop'], MATS['shop2']]), signs=[(f, .6, 3.02, min(6.0, x1 - x - 1.4), 1.35, idx[k % len(idx)])] + ([(f, L_ - 2.2, 5.0, 1.5, .4, idx[(k + 3) % len(idx)])] if k % 2 else []), sill=MATS['metal'] if k % 2 else None); k += 1; x = x1
        x = 12
        while x < 96: L_ = rnd.choice([10, 12, 14]); x1 = x + L_; y = 13; h = rnd.choice([13.2, 16.5, 23.1, 29.7]); f = 'Y' if s < 0 else 'y'; building(M, x, x1 - .05, *((y, y + 12) if s > 0 else (-y - 12, -y)), h, rnd.choice(W), rnd, f + 'xX', rnd.choice([MATS['shop'], MATS['shop2']]), signs=[(f, .6, 3.02, 6.0, 1.35, idx[k % len(idx)])]); k += 1; x = x1
        for x in (-6.5, 6.5): building(M, x - 4, x + 4, *((g2 + w + 6, g2 + w + 20) if s > 0 else (-g2 - w - 20, -g2 - w - 6)), 23, W[3], rnd, 'xXyY')
    for i in range(16): y = (i - 7.5) * 13; h = rnd.choice([26, 33, 43, 56, 69]); (building(M, 112 + rnd.uniform(0, 14), 134, y, y + 11.5, h, rnd.choice(W), rnd, 'x', fl=3.4, cw=2.9, lit_p=.45) if abs(y + 5.75) > 16 else 0); h = rnd.choice([26, 33, 43, 56]); building(M, -134, -100 - rnd.uniform(0, 14), y, y + 11.5, h, rnd.choice(W), rnd, 'X', fl=3.4, cw=2.9, lit_p=.45)
    M.make('city'); road(-98, 110, 8.4); pav = concrete('pave', (.26, .25, .24), .8, stain=.6)
    for s in (-1, 1): box('walk', (-46, s * 9.95, .075), (66, 3.1, .15), pav, .02); box('walk', (55, s * 11, .075), (86, 4, .15), pav, .02)
    zb = mat('zebra', (.62, .62, .60), .6); mesh('zebra', [p for i in range(12) for p in ((-11.5, -7.2 + i * 1.25, .005), (-8.0, -7.2 + i * 1.25, .005), (-8.0, -6.6 + i * 1.25, .005), (-11.5, -6.6 + i * 1.25, .005))], [tuple(range(4 * i, 4 * i + 4)) for i in range(12)], zb)
    lamps([(x, s * 8.7, -s) for x in (-62, -44, -26) for s in (-1, 1)] + [(x, s * 9.3, -s) for x in (16, 34, 52) for s in (-1, 1)]); dusk(sunset=(2.6, .82, .22), mid=(.50, .30, .42), top=(.035, .075, .20), strength=1.25); area((70, 0, 9), (0, 0, 4), 26, 9000, (1, .50, .22), sy=12, name='sunset')

def vehicles(names):
    with bpy.data.libraries.load(ROOT + '/assets/vehicles.blend') as (a, b): b.meshes = list(a.meshes); nm = list(a.objects)
    with bpy.data.libraries.load(ROOT + '/assets/vehicles.blend') as (a, b): b.objects = list(names)
    return {o.name.split('.')[0]: o for o in b.objects}
def put(src, loc, yaw=0): o = src.copy(); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = (0, 0, yaw); return o

# ------------------------------------------------------------------ game show
def water_mat():
    m = bpy.data.materials.new('water'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); out = N.new('ShaderNodeOutputMaterial'); g = N.new('ShaderNodeBsdfPrincipled'); g.inputs['Base Color'].default_value = (.70, .95, .97, 1); g.inputs['Roughness'].default_value = .02; g.inputs['IOR'].default_value = 1.33; g.inputs['Transmission Weight'].default_value = 1; geo = N.new('ShaderNodeNewGeometry').outputs['Position']; a = noise(N, L, geo, 2.6, 4, .55, .4); b = noise(N, L, geo, 9, 3, .5); bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .35; bp.inputs['Distance'].default_value = .035; L.new(math_(N, L, 'ADD', a, math_(N, L, 'MULTIPLY', b, .25)), bp.inputs['Height']); L.new(bp.outputs[0], g.inputs['Normal'])
    fo = N.new('ShaderNodeAttribute'); fo.attribute_name = 'foam'; f = math_(N, L, 'MULTIPLY', fo.outputs['Fac'], ramp(N, L, noise(N, L, geo, 7, 6, .7, 1.2), [(.34, 0), (.60, 1)])); d = N.new('ShaderNodeBsdfDiffuse'); d.inputs['Color'].default_value = (.86, .93, .95, 1); mx = N.new('ShaderNodeMixShader'); L.new(math_(N, L, 'MINIMUM', math_(N, L, 'MULTIPLY', f, 1.6), .92), mx.inputs[0]); L.new(g.outputs[0], mx.inputs[1]); L.new(d.outputs[0], mx.inputs[2])
    t = N.new('ShaderNodeBsdfTransparent'); t.inputs['Color'].default_value = (.62, .90, .94, 1); lp = N.new('ShaderNodeLightPath'); s = N.new('ShaderNodeMixShader'); L.new(math_(N, L, 'MAXIMUM', lp.outputs['Is Shadow Ray'], lp.outputs['Is Diffuse Ray']), s.inputs[0]); L.new(mx.outputs[0], s.inputs[1]); L.new(t.outputs[0], s.inputs[2]); L.new(s.outputs[0], out.inputs['Surface']); return m
def tile_mat(name, col, grout=(.75, .82, .84), size=.22, caustic=True):
    m = mat(name, rough=.25); N, L, B = nodes(m); t = N.new('ShaderNodeTexBrick'); t.offset = 0; t.inputs['Scale'].default_value = 1; t.inputs['Brick Width'].default_value = size; t.inputs['Row Height'].default_value = size; t.inputs['Mortar Size'].default_value = .009; t.inputs['Color1'].default_value = (*col, 1); t.inputs['Color2'].default_value = (*[c * .72 for c in col], 1); t.inputs['Mortar'].default_value = (*grout, 1); L.new(attr_uv(N), t.inputs['Vector']); L.new(t.outputs['Color'], B.inputs['Base Color'])
    if caustic:
        g = N.new('ShaderNodeNewGeometry').outputs['Position']; c = N.new('ShaderNodeTexVoronoi'); c.feature = 'DISTANCE_TO_EDGE'; c.voronoi_dimensions = '4D'; c.inputs['Scale'].default_value = 1.15; nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.1; L.new(g, nz.inputs['Vector']); ad = N.new('ShaderNodeVectorMath'); ad.operation = 'ADD'; L.new(g, ad.inputs[0]); L.new(nz.outputs[1], ad.inputs[1]); L.new(ad.outputs[0], c.inputs['Vector']); v = N.new('ShaderNodeValue'); v.name = 'TIME'; L.new(v.outputs[0], c.inputs['W']); r = ramp(N, L, c.outputs['Distance'], [(.0, 1), (.045, .42), (.15, .05), (.4, 0)]); L.new(math_(N, L, 'MULTIPLY', r, .50), B.inputs['Emission Strength']); B.inputs['Emission Color'].default_value = (.42, .86, .95, 1)
    return m
def curve_wall(name, outer, holes, tk, m, loc, rot, bevel=.05):
    """flat panel with holes: outlines in (y, z), extruded along x"""
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'; c.extrude = tk - bevel; c.bevel_depth = bevel; c.bevel_resolution = 3; c.offset = -bevel
    for P in [outer] + holes: s = c.splines.new('POLY'); s.points.add(len(P) - 1); [setattr(s.points[i], 'co', (p[0], p[1], 0, 1)) for i, p in enumerate(P)]; s.use_cyclic_u = True
    c.materials.append(m); o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); o.matrix_world = Matrix.Translation(loc) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))); return o
def text(s, loc, size, m, rot=(math.pi / 2, 0, -math.pi / 2), ext=.02, font='/System/Library/Fonts/AppleSDGothicNeo.ttc'):
    c = bpy.data.curves.new('t', 'FONT'); c.body = s; c.size = size; c.extrude = ext; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.materials.append(m); o = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = rot
    try: c.font = bpy.data.fonts.load(font, check_existing=True)
    except Exception as e: print('font', e)
    return o
def rounded(w, h, r, n=8): return [(sx * (w - r) + r * math.cos(a), sy * (h - r) + r * math.sin(a)) for sx, sy, a0 in ((1, 1, 0), (-1, 1, math.pi / 2), (-1, -1, math.pi), (1, -1, 1.5 * math.pi)) for a in [a0 + math.pi / 2 * i / n for i in range(n + 1)]]
FOAM = [(.80, .018, .10), (.90, .36, .004), (.004, .36, .30)]
def show(crowd=True):
    """pool, three foam walls, bleachers, lights"""
    P = LV.SHOW_POOL; x0, x1, y0, y1, D, lv = P['x0'], P['x1'], P['y0'], P['y1'], P['depth'], P['level']; M = MB(); tile = tile_mat('tiles', (.05, .42, .56)); deck = mat('deckblue', (.045, .055, .10), .22, 0, .4); N, L, B = nodes(deck); g = N.new('ShaderNodeNewGeometry').outputs['Position']; L.new(math_(N, L, 'MULTIPLY_ADD', noise(N, L, g, 1.2, 6, .6), .25, .14), B.inputs['Roughness'])
    for q in ([(x0, y0, -D), (x1, y0, -D), (x1, y1, -D), (x0, y1, -D)],): M.quad(q, tile, [(p[0], p[1]) for p in q])
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))): q = [(*a, -D), (*a, 0), (*b, 0), (*b, -D)]; M.quad(q, tile, [(p[0] + p[1], p[2]) for p in q])
    for q in ([(-140, -60, 0), (x0, -60, 0), (x0, 60, 0), (-140, 60, 0)], [(x1, -60, 0), (160, -60, 0), (160, 60, 0), (x1, 60, 0)], [(x0, -60, 0), (x1, -60, 0), (x1, y0, 0), (x0, y0, 0)], [(x0, y1, 0), (x1, y1, 0), (x1, 60, 0), (x0, 60, 0)]): M.quad(q, deck)
    ye, bk = mat('hz1', (.95, .55, .02), .45), mat('hz2', (.02, .02, .02), .5); w = .35
    for (a, b, ax, c, s) in ((x0 - w, x1 + w, 0, y0, -1), (x0 - w, x1 + w, 0, y1, 1), (y0, y1, 1, x0, -1), (y0, y1, 1, x1, 1)):
        n = int((b - a) / .5); d = (b - a) / n
        for i in range(n):
            u0, u1 = a + i * d, a + (i + 1) * d; lo, hi = c, c + s * w; q = [(u0, lo, .006), (u1, lo, .006), (u1, hi, .006), (u0, hi, .006)] if ax == 0 else [(lo, u0, .006), (lo, u1, .006), (hi, u1, .006), (hi, u0, .006)]; M.quad(q, ye if i % 2 else bk)
    wh = mat('mark', (.85, .85, .85), .5)
    for k in range(7): x = -30 + k * 3; M.quad([(x, -1.6, .005), (x + 1.4, 0, .005), (x + 2.2, 0, .005), (x + .8, -1.6, .005)], wh); M.quad([(x + 1.4, 0, .005), (x, 1.6, .005), (x + .8, 1.6, .005), (x + 2.2, 0, .005)], wh)
    M.make('showfloor')
    for i, W in enumerate(LV.SHOW_WALLS):
        col = FOAM[i]; fm = mat(f'foam{i}', col, .62); N, L, B = nodes(fm); g = N.new('ShaderNodeNewGeometry').outputs['Position']; bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .12; bp.inputs['Distance'].default_value = .01; L.new(noise(N, L, g, 30, 4, .6), bp.inputs['Height']); L.new(bp.outputs[0], B.inputs['Normal']); hw, hh = LV.SHOW_HW, LV.SHOW_HH
        hole = [(p[0], p[1] - hh) for p in LV.hole(LV.SHOW_MARGIN, W['y'], W['z'], W['roll'])]; curve_wall(f'wall{i}', rounded(hw, hh, .5), [hole], LV.W_T, fm, (W['x'], 0, hh), 0)
        rim = [Vector((W['x'] - LV.W_T - .015, p[0], p[1] + hh)) for p in hole]; wm = mat('rim', (0, 0, 0), .5, emit=(1, 1, 1), es=3.0); tubes('rim', [(a, b) for a, b in zip(rim, rim[1:] + rim[:1])], .035, wm, 6); text(str(i + 1), (W['x'] - LV.W_T - .03, 4.5, 8.1), 1.25, wh)
        st = mat('stand', (.05, .05, .06), .4, .8)
        for s in (-1, 1): box('post', (W['x'], s * (hw + .25), 2.4), (.34, .34, 13.6), st, .02); box('foot', (W['x'], s * (hw + .25), -D + .1), (1.6, .8, .2), st, .02)
        box('beam', (W['x'], 0, 2 * hh + .20), (.34, 2 * hw + .84, .34), st, .02)
    # bleachers with people
    st = mat('steps', (.07, .075, .10), .6); rnd = random.Random(5)
    for s in (-1, 1):
        for r in range(6): box('row', (20, s * (13.6 + r * 1.0), .25 + r * .5), (92, 1.0, .5 + r * 1.0), st)
        led('lip', (-26, s * 13.05, .52), (66, s * 13.05, .52), .04, (.05, .55, 1) if s > 0 else (1, .06, .35), 9)
    if crowd:
        barrier_crowd(-24, 64, 12.4, -1, rows=0); barrier_crowd(-24, 64, -12.4, 1, rows=0); crowd_rows(rnd)
    # roof truss, lights
    tr = mat('rooftruss', (.10, .10, .12), .4, .8); seg = []
    for y in (-11, -4, 4, 11):
        for z in (15.0, 15.8): seg.append(((-34, y, z), (80, y, z)))
        for x in np.arange(-34, 80, 1.6): seg += [((x, y, 15.0), (x + .8, y, 15.8)), ((x + .8, y, 15.8), (x + 1.6, y, 15.0))]
    for x in np.arange(-34, 81, 12): seg += [((x, -11, 15.4), (x, 11, 15.4))]
    tubes('rooftruss', seg, .05, tr, 5); world((.010, .012, .030), 1.0)
    for x in (-26, -8, 7, 22, 40, 60): area((x, -7, 14.6), (x + 2, 0, 2), 3.2, 1900, (1, .95, .88), sy=1.2, name='key'); area((x, 7, 14.6), (x + 2, 0, 2), 3.2, 1300, (.86, .92, 1), sy=1.2, name='key2')
    for x in (-4, 8, 20, 32): area((x, 0, -D + .08), (x, 0, 3), 2.4, 260, (.30, .85, 1), name='poollight')
    screen('show', (84, 0, 8.2), 26, 11, 1.7); box('scrback', (84.6, 0, 7.6), (1, 27.4, 15.2), mat('scrb', (.02, .02, .03), .5)); screen('show', (-64, 0, 8.2), 26, 11, 1.4, math.pi)
    for i, (x, y, c) in enumerate([(-20, -11, (.2, .5, 1)), (-4, 11, (1, .12, .5)), (12, -11, (1, .6, .1)), (27, 11, (.1, .9, .8)), (44, -11, (.6, .2, 1)), (58, 11, (.2, .5, 1))]): spot((x, y, 14.8), (x + 5, -y * .4, 0), 22000, 20, .3, c, .1, name='colour')
    return water_surface(P)
def crowd_rows(rnd):
    for s in (-1, 1):
        P = people(-s, True)
        for r in range(6):
            for i in range(int(90 / .66)):
                if rnd.random() < .86: stand(P, -25 + i * .66 + rnd.uniform(-.14, .14), s * (13.6 + r * 1.0 + rnd.uniform(-.1, .1)), .5 + r * 1.0, rnd)
def screen(img, loc, w, h, es=1.6, yaw=0):
    """LED wall showing a picture; faces -x at yaw 0"""
    m = mat('led_' + img, (.01, .01, .01), .35); N, L, B = nodes(m); t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{ROOT}/assets/tex/{img}.png', check_existing=True); L.new(attr_uv(N), t.inputs[0]); L.new(t.outputs[0], B.inputs['Emission Color']); B.inputs['Emission Strength'].default_value = es; M = MB(); c, s = math.cos(yaw), math.sin(yaw); P = lambda y, z: (loc[0] + s * y, loc[1] + c * y, loc[2] + z); M.quad([P(w / 2, -h / 2), P(-w / 2, -h / 2), P(-w / 2, h / 2), P(w / 2, h / 2)], m); M.make('screen'); return m
def water_surface(P, h=.12):
    nx, ny = int(round((P['x1'] - P['x0']) / h)) + 1, int(round((P['y1'] - P['y0']) / h)) + 1; X, Y = np.meshgrid(P['x0'] + np.arange(nx) * h, P['y0'] + np.arange(ny) * h, indexing='ij'); V = np.stack([X, Y, np.full_like(X, P['level'])], -1).reshape(-1, 3).astype(np.float32); i, j = np.meshgrid(np.arange(nx - 1), np.arange(ny - 1), indexing='ij'); a = (i * ny + j).ravel(); F = np.stack([a, a + ny, a + ny + 1, a + 1], 1); me = bpy.data.meshes.new('water'); me.from_pydata(V.tolist(), [], F.tolist()); me.materials.append(water_mat()); me.shade_smooth(); me.attributes.new('foam', 'FLOAT', 'POINT'); o = bpy.data.objects.new('water', me); bpy.context.scene.collection.objects.link(o)
    pc = bpy.data.meshes.new('drops'); pc.attributes.new('radius', 'FLOAT', 'POINT'); pc.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT'); d = bpy.data.objects.new('drops', pc); bpy.context.scene.collection.objects.link(d); dm = mat('drop', (.90, .96, .98), .06); B = dm.node_tree.nodes['Principled BSDF']; B.inputs['Transmission Weight'].default_value = .65; B.inputs['IOR'].default_value = 1.33; pc.materials.append(dm)
    ng = bpy.data.node_groups.new('dropsg', 'GeometryNodeTree'); ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N, L = ng.nodes, ng.links; gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput'); mp = N.new('GeometryNodeMeshToPoints'); at = N.new('GeometryNodeInputNamedAttribute'); at.data_type = 'FLOAT'; at.inputs['Name'].default_value = 'radius'; L.new(gi.outputs[0], mp.inputs['Mesh']); L.new(at.outputs['Attribute'], mp.inputs['Radius']); sm = N.new('GeometryNodeSetMaterial'); sm.inputs['Material'].default_value = dm; L.new(mp.outputs[0], sm.inputs['Geometry']); L.new(sm.outputs[0], go.inputs[0]); d.modifiers.new('g', 'NODES').node_group = ng; tm = bpy.data.materials['tiles'].node_tree.nodes.get('TIME')
    def show_(fr, t=0):
        V[:, 2] = P['level'] + fr['z'].ravel(); me.vertices.foreach_set('co', V.ravel()); me.attributes['foam'].data.foreach_set('value', fr['foam'].ravel()); me.update(); n = len(fr['P']); pc.clear_geometry()
        if n: pc.vertices.add(n); pc.vertices.foreach_set('co', fr['P'].ravel()); [pc.attributes.new(k, ty, 'POINT') for k, ty in (('radius', 'FLOAT'), ('velocity', 'FLOAT_VECTOR')) if k not in pc.attributes]; pc.attributes['radius'].data.foreach_set('value', fr['R']); pc.attributes['velocity'].data.foreach_set('vector', fr['V'].ravel())
        pc.update()
        if tm: tm.outputs[0].default_value = t * .35
    return show_

# ------------------------------------------------------------------ parking street, sunny
def leaf_mat(name, col, sub=.55):
    m = bpy.data.materials.new(name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; B = N['Principled BSDF']; out = N['Material Output']; oi = N.new('ShaderNodeObjectInfo'); g = N.new('ShaderNodeNewGeometry'); r = g.outputs['Random Per Island']; c = mixc(N, L, r, [v * .55 for v in col], [min(1, col[0] * 1.9), min(1, col[1] * 1.45), col[2] * 1.1]); L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .42; t = N.new('ShaderNodeBsdfTranslucent'); tc = mixc(N, L, .5, (0, 0, 0), (0, 0, 0)); hs = N.new('ShaderNodeHueSaturation'); hs.inputs['Value'].default_value = 1.9; hs.inputs['Saturation'].default_value = 1.1; L.new(c, hs.inputs['Color']); L.new(hs.outputs[0], t.inputs['Color']); mx = N.new('ShaderNodeMixShader'); mx.inputs[0].default_value = sub * .75; L.new(B.outputs[0], mx.inputs[1]); L.new(t.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs['Surface']); return m
def tree_mesh(name, seed, h=7.5, leaves=9000, leaf=.13, mats=None):
    """recursive branching trunk, leaves as small folded blades around the twigs"""
    rnd = random.Random(seed); V, F, I = [], [], []; tips = []
    def limb(p, d, ln, r, depth):
        n = 5 if depth < 2 else 3; k = 9 if depth < 1 else 6 if depth < 3 else 4; ring = None; q = Vector(p); d = Vector(d).normalized()
        for i in range(n + 1):
            u = d.orthogonal().normalized(); w = d.cross(u); rr = r * (1 - .42 * i / n) * (1.35 if depth == 0 and i == 0 else 1); b = len(V); V.extend([tuple(q + (u * math.cos(2 * math.pi * j / k) + w * math.sin(2 * math.pi * j / k)) * rr) for j in range(k)])
            if ring is not None:
                for j in range(k): F.append((ring + j, ring + (j + 1) % k, b + (j + 1) % k, b + j)); I.append(0)
            ring = b
            if depth >= 3: tips.append((Vector(q), Vector(d)))
            if i < n: q = q + d * (ln / n); d = (d + Vector((rnd.gauss(0, .10), rnd.gauss(0, .10), rnd.gauss(.05, .07))) * (1.2 if depth else .45)).normalized()
        if depth < 5:
            m = 3 if depth < 2 else rnd.choice([2, 3])
            for j in range(m + (1 if depth == 0 else 0)): a = 2 * math.pi * (j + rnd.random() * .7) / (m + (1 if depth == 0 else 0)); u = d.orthogonal().normalized(); w = d.cross(u); t = rnd.uniform(.45, .80) if depth else rnd.uniform(.55, .85); nd = d * math.cos(t) + (u * math.cos(a) + w * math.sin(a)) * math.sin(t); limb(q, nd, ln * rnd.uniform(.62, .80), r * .56, depth + 1)
            if depth: limb(q, d, ln * .72, r * .55, depth + 1)
    limb((0, 0, 0), (0, 0, 1), h * .30, h * .021, 0); wn = len(F)
    for _ in range(leaves):
        p, d = rnd.choice(tips); c = p + Vector((rnd.gauss(0, .17), rnd.gauss(0, .17), rnd.gauss(0, .13))); ax = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(-.35, .6))).normalized(); s = ax.cross(Vector((rnd.gauss(0, .5), rnd.gauss(0, .5), 1))).normalized(); nrm = ax.cross(s); l = leaf * rnd.uniform(.7, 1.25); w = l * .30; b = len(V); V.extend([tuple(c), tuple(c + ax * l * .45 + s * w + nrm * l * .10), tuple(c + ax * l), tuple(c + ax * l * .45 - s * w + nrm * l * .10)]); F.append((b, b + 1, b + 2)); F.append((b, b + 2, b + 3)); I.extend([1, 1])
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); [me.materials.append(m) for m in mats]; me.polygons.foreach_set('material_index', I); sm = [i < wn for i in range(len(F))]; me.polygons.foreach_set('use_smooth', sm); return me
def bark(): m = mat('bark', (.10, .070, .048), .9); N, L, B = nodes(m); g = N.new('ShaderNodeTexCoord').outputs['Object']; mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (14, 14, 2.6); L.new(g, mp.inputs[0]); n = noise(N, L, mp.outputs[0], 1.5, 8, .7, .6); L.new(mixc(N, L, ramp(N, L, n, [(.35, 0), (.65, 1)]), (.035, .024, .017), (.17, .125, .09)), B.inputs['Base Color']); bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .8; bp.inputs['Distance'].default_value = .02; L.new(n, bp.inputs['Height']); L.new(bp.outputs[0], B.inputs['Normal']); return m
def sunny(az=2.2, el=.62, sun=4.2, sky=1.0):
    w = bpy.data.worlds.new('sunny'); bpy.context.scene.world = w; w.use_nodes = True; N, L = w.node_tree.nodes, w.node_tree.links; B = N['Background']; tc = N.new('ShaderNodeTexCoord').outputs['Generated']; sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc, sp.inputs[0]); z = sp.outputs['Z']; c = mixc(N, L, ramp(N, L, z, [(.0, 0), (.45, 1)]), (.62, .76, .92), (.10, .25, .62)); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 2.6); L.new(tc, mp.inputs[0]); n = noise(N, L, mp.outputs[0], 2.3, 10, .58, .25); cl = math_(N, L, 'MULTIPLY', ramp(N, L, n, [(.50, 0), (.66, 1)]), ramp(N, L, z, [(.03, 0), (.16, 1)])); c = mixc(N, L, cl, c, (1.05, 1.05, 1.08)); L.new(c, B.inputs[0]); B.inputs[1].default_value = sky
    l = bpy.data.lights.new('sun', 'SUN'); l.energy = sun; l.angle = math.radians(.8); l.color = (1, .93, .82); o = bpy.data.objects.new('sun', l); bpy.context.scene.collection.objects.link(o); d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
def street(slot_cars=True, trees=True):
    """the parallel parking test: kerb at y = 1.35, travel lane at y = -4.2"""
    global MATS
    MATS.update(frame=mat('frame', (.62, .60, .56), .45), dark=mat('pane', (.02, .028, .036), .05, 0, 1), roof=mat('roof', (.10, .10, .10), .9), metal=mat('ac', (.62, .63, .64), .5, .4), w1=lit('w1', 'rooms', .35), w2=lit('w2', 'rooms', .25), w3=lit('w3', 'rooms', .2), shop=lit('shopw', 'shops', .55), shop2=lit('shopc', 'shops', .5))
    rnd = random.Random(11); W = [brick('br1', (.36, .13, .075)), plaster('pl1', (.62, .57, .49)), brick('br2', (.46, .33, .22)), plaster('pl2', (.42, .47, .50)), plaster('pl3', (.66, .52, .36))]; M = MB(); k = 0; idx = [9, 12, 0, 6, 4, 13, 1, 14, 8, 5, 3, 7, 2, 15]
    for s, y in ((1, 7.6), (-1, -15.5)):
        x = -70
        while x < 72: L_ = rnd.choice([9, 11, 13]); x1 = x + L_; h = rnd.choice([10.6, 13.9, 13.9, 17.2]); f = 'y' if s > 0 else 'Y'; building(M, x, x1 - .05, *((y, y + 11) if s > 0 else (y - 11, y)), h, W[k % 5], rnd, f + 'xX', rnd.choice([MATS['shop'], MATS['shop2']]), signs=[(f, .6, 3.02, min(6.2, L_ - 1.4), 1.35, idx[k % len(idx)])], lit_p=.12, sill=MATS['metal']); k += 1; x = x1
    M.make('street'); A = asphalt('road', .0, (.115, .115, .118)); mesh('road', [(-90, -12.5, 0), (90, -12.5, 0), (90, 1.4, 0), (-90, 1.4, 0)], [(0, 1, 2, 3)], A); pav = concrete('pave', (.50, .48, .45), .85, stain=.45); kerb = concrete('kerb', (.58, .57, .55), .8); box('kerb', (0, 1.42, .08), (180, .18, .16), kerb, .02); box('walk', (0, 4.6, .078), (180, 6.2, .156), pav); box('kerb2', (0, -12.5, .08), (180, .18, .16), kerb, .02); box('walk2', (0, -14.0, .078), (180, 2.9, .156), pav)
    J = []; [J.append(((x, 1.55, .158), (x, 7.6, .158))) for x in np.arange(-88, 88, 1.2)]; [J.append(((-88, y, .158), (88, y, .158))) for y in (2.7, 3.9, 5.1, 6.3)]; tubes('joint', J, .008, mat('joint', (.20, .19, .18), .9), 4)
    P = mat('paint', (.80, .80, .78), .6); V, F = [], []
    def strip(x0, x1, y0, y1): b = len(V); V.extend([(x0, y0, .004), (x1, y0, .004), (x1, y1, .004), (x0, y1, .004)]); F.append((b, b + 1, b + 2, b + 3))
    for x in np.arange(-88, 88, 6): strip(x, x + 3, -5.75, -5.62)
    S = LV.PARK_SLOT
    for i in range(-9, 10): c = i * (S + .1); strip(c - S / 2 - .1, c - S / 2, -1.15, 1.25)
    strip(-88, 88, -1.20, -1.10); mesh('paint', V, F, P)
    if trees:
        B = bark(); LM = leaf_mat('leaf', (.10, .19, .035)); T = [tree_mesh(f'tree{i}', 20 + i, h, 15000, .15, (B, LM)) for i, h in enumerate((7.4, 6.6, 8.0))]; grate = mat('soil', (.05, .035, .025), .95)
        for i, x in enumerate(np.arange(-50, 56, 9.5)):
            o = bpy.data.objects.new('tree', T[i % 3]); bpy.context.scene.collection.objects.link(o); o.location = (x + rnd.uniform(-.5, .5), 2.45, .14); o.rotation_euler.z = rnd.uniform(0, 6.3); s = rnd.uniform(.9, 1.1); o.scale = (s, s, s); box('soil', (o.location.x, 2.45, .15), (1.1, 1.1, .02), grate)
            o = bpy.data.objects.new('tree', T[(i + 1) % 3]); bpy.context.scene.collection.objects.link(o); o.location = (x + 4, -14.0, .14); o.rotation_euler.z = rnd.uniform(0, 6.3)
    if slot_cars:
        Vh = vehicles(['V_sedan_silver', 'V_sedan_black', 'V_sedan_blue', 'V_sedan_red', 'V_cab_gold', 'V_pickup']); off = S / 2 + 4.7 / 2; N_ = ['V_sedan_black', 'V_sedan_silver', 'V_sedan_red', 'V_sedan_blue']; X = [-(off + 5.6), -off, off, off + 5.6]; [put(Vh[n], (x, 0, 0)) for n, x in zip(N_, X)]
        for x, n in ((-20.5, 'V_sedan_blue'), (-26, 'V_sedan_silver'), (20.5, 'V_sedan_black'), (26, 'V_sedan_red')): put(Vh[n], (x, 0, 0))
        for x, n in ((-14, 'V_sedan_red'), (4, 'V_sedan_black'), (19, 'V_sedan_silver')): put(Vh[n], (x, -11.2, 0), math.pi)
    sunny(az=-2.25, el=.98, sun=5.2, sky=1.15); bpy.context.scene.view_settings.exposure = .55
