"""Sets: the night pad, the J-ramp, the vehicle line-up, the city street, the game show pool."""
from common import *; import bmesh, random
sys.path.insert(0, ROOT + '/src'); import levels as LV

def nodes(m): return m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes['Principled BSDF']
def noise(N, L, vec, scale, detail=6, rough=.6, dist=0): n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough; n.inputs['Distortion'].default_value = dist; L.new(vec, n.inputs['Vector']); return n.outputs['Fac'] if 'Fac' in n.outputs else n.outputs[0]
def ramp(N, L, f, stops): r = N.new('ShaderNodeValToRGB'); L.new(f, r.inputs[0]); e = r.color_ramp.elements; [e.new(p) for p, _ in stops[2:]]; [(setattr(e[i], 'position', p), setattr(e[i], 'color', (c, c, c, 1) if isinstance(c, (int, float)) else (*c, 1))) for i, (p, c) in enumerate(sorted(stops, key=lambda s: s[0]))]; return r.outputs[0]
def math_(N, L, op, a, b=0, c=0):
    m = N.new('ShaderNodeMath'); m.operation = op
    for i, v in enumerate((a, b, c)): (L.new(v, m.inputs[i]) if hasattr(v, 'links') else setattr(m.inputs[i], 'default_value', v))
    return m.outputs[0]
def mixc(N, L, f, a, b):
    m = N.new('ShaderNodeMix'); m.data_type = 'RGBA'
    for k, v in (('Factor', f), ('A', a), ('B', b)): s = m.inputs[k] if k != 'Factor' else m.inputs[0]; s = [q for q in m.inputs if q.name == k and q.enabled][0]; (L.new(v, s) if hasattr(v, 'links') else setattr(s, 'default_value', v if k == 'Factor' else (*v, 1)))
    return [o for o in m.outputs if o.enabled][0]

def asphalt(name='asphalt', wet=.5, base=(.032, .033, .036), scale=1.0):
    m = mat(name); N, L, B = nodes(m); g = N.new('ShaderNodeNewGeometry').outputs['Position']; mp = N.new('ShaderNodeMapping'); L.new(g, mp.inputs[0]); mp.inputs['Scale'].default_value = [scale] * 3; v = mp.outputs[0]
    fine, mid, big = noise(N, L, v, 55, 4, .7), noise(N, L, v, 2.2, 6, .62), noise(N, L, v, .11, 5, .6, .6)
    agg = N.new('ShaderNodeTexVoronoi'); agg.inputs['Scale'].default_value = 85; L.new(v, agg.inputs['Vector']); st = ramp(N, L, agg.outputs['Distance'], [(.0, 1.0), (.5, .55)])
    crack = N.new('ShaderNodeTexVoronoi'); crack.feature = 'DISTANCE_TO_EDGE'; crack.inputs['Scale'].default_value = .16; dv = N.new('ShaderNodeMix'); dv.data_type = 'VECTOR'; wn = N.new('ShaderNodeTexNoise'); wn.inputs['Scale'].default_value = .9; wn.inputs['Detail'].default_value = 6; L.new(v, wn.inputs['Vector']); add = N.new('ShaderNodeVectorMath'); add.operation = 'ADD'; L.new(v, add.inputs[0]); L.new(wn.outputs[1], add.inputs[1]); L.new(add.outputs[0], crack.inputs['Vector']); ck = ramp(N, L, crack.outputs[0], [(.0, 0), (.0035, 1)])
    c = mixc(N, L, mid, [b * .72 for b in base], [b * 1.5 for b in base]); mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; s = [q for q in mul.inputs if q.enabled]; s[0].default_value = .55; L.new(c, s[1]); L.new(st, s[2]); c = [o for o in mul.outputs if o.enabled][0]; c = mixc(N, L, ck, (.006, .006, .007), c); L.new(c, B.inputs['Base Color'])
    w = ramp(N, L, big, [(.50, 0), (.66, 1)]); r = math_(N, L, 'MULTIPLY_ADD', mid, .16, .50); wr = math_(N, L, 'MULTIPLY', w, wet); rr = math_(N, L, 'SUBTRACT', r, math_(N, L, 'MULTIPLY', wr, .46)); L.new(rr, B.inputs['Roughness'])
    h = math_(N, L, 'ADD', math_(N, L, 'MULTIPLY', st, .5), math_(N, L, 'MULTIPLY', fine, .5)); h = math_(N, L, 'MULTIPLY', h, math_(N, L, 'SUBTRACT', 1, math_(N, L, 'MULTIPLY', wr, .85))); bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .45; bp.inputs['Distance'].default_value = .006; L.new(h, bp.inputs['Height']); L.new(bp.outputs[0], B.inputs['Normal']); return m

def concrete(name, base=(.33, .33, .32), rough=.75, panel=None, stain=.5):
    m = mat(name, rough=rough); N, L, B = nodes(m); g = N.new('ShaderNodeTexCoord').outputs['Object']; a, b = noise(N, L, g, .7, 8, .65, .4), noise(N, L, g, 9, 5, .6); c = mixc(N, L, ramp(N, L, a, [(.3, 0), (.72, 1)]), [x * (1 - .45 * stain) for x in base], base); c2 = mixc(N, L, math_(N, L, 'MULTIPLY', b, .35), c, [x * 1.15 for x in base]); L.new(c2, B.inputs['Base Color']); bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .25; bp.inputs['Distance'].default_value = .01; L.new(b, bp.inputs['Height']); L.new(bp.outputs[0], B.inputs['Normal']); return m

def box(name, c, s, m, bevel=0, rot=0, col=None):
    x, y, z = [v / 2 for v in s]; v = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]; me = bpy.data.meshes.new(name); me.from_pydata(v, [], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]); me.materials.append(m); o = bpy.data.objects.new(name, me); (col or bpy.context.scene.collection).objects.link(o); o.location = c; o.rotation_euler.z = rot
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 3
    return o

def mesh(name, v, f, m, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, p)) for p in v], [], [tuple(q) for q in f]); [me.materials.append(q) for q in (m if isinstance(m, (list, tuple)) else [m])]; o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.shade_smooth() if smooth else None; return o

def tubes(name, segs, r, m, n=6):
    """one mesh made of many straight pipes: segs = [(a, b), ...]"""
    V, F = [], []
    for a, b in segs:
        a, b = Vector(a), Vector(b); d = (b - a).normalized(); u = d.orthogonal().normalized(); w = d.cross(u); k = len(V)
        for p in (a, b): V += [tuple(p + (u * math.cos(2 * math.pi * i / n) + w * math.sin(2 * math.pi * i / n)) * r) for i in range(n)]
        F += [(k + i, k + (i + 1) % n, k + n + (i + 1) % n, k + n + i) for i in range(n)]
    return mesh(name, V, F, m, True)

def led(name, a, b, r, col, s):
    if col[1] < .1 and col[2] < .1: s *= .11
    return tubes(name, [(a, b)], r, mat(name, (0, 0, 0), .4, emit=col, es=s), 8)

def sky(top=(.0014, .0023, .0052), hor=(.0135, .0205, .0400), stars=1.0, strength=1.0, glow=None):
    w = bpy.data.worlds.new('sky'); bpy.context.scene.world = w; w.use_nodes = True; N, L = w.node_tree.nodes, w.node_tree.links; B = N['Background']; tc = N.new('ShaderNodeTexCoord').outputs['Generated']; sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc, sp.inputs[0]); h = ramp(N, L, sp.outputs['Z'], [(0, 1), (.32, 0)]); c = mixc(N, L, h, top, hor)
    if stars:
        v = N.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 240; L.new(tc, v.inputs['Vector']); s = ramp(N, L, v.outputs['Distance'], [(.0, 1), (.075, 0)]); wn = N.new('ShaderNodeTexWhiteNoise'); L.new(v.outputs['Position'], wn.inputs[0]); p = math_(N, L, 'POWER', wn.outputs[0], 9); s2 = math_(N, L, 'MULTIPLY', s, p); s2 = math_(N, L, 'MULTIPLY', s2, ramp(N, L, sp.outputs['Z'], [(.03, 0), (.25, 1)])); a = N.new('ShaderNodeMix'); a.data_type = 'RGBA'; a.blend_type = 'ADD'; q = [i for i in a.inputs if i.enabled]; q[0].default_value = 1; L.new(c, q[1]); cc = N.new('ShaderNodeCombineColor'); [L.new(math_(N, L, 'MULTIPLY', s2, k * stars), cc.inputs[i]) for i, k in enumerate((.85, .92, 1.1))]; L.new(cc.outputs[0], q[2]); c = [o for o in a.outputs if o.enabled][0]
    L.new(c, B.inputs[0]); B.inputs[1].default_value = strength; return w

def floodlight(p, tgt, energy=9000, col=(.86, .93, 1), h=None, angle=65):
    """a mast with a bank of lamps that really light the scene"""
    x, y, z = p; steel = mat('mast', (.10, .10, .11), .5, .8); s = .16; segs = []
    for a, b in ((-s, -s), (s, -s), (s, s), (-s, s)): segs.append(((x + a, y + b, 0), (x + a, y + b, z)))
    for i in range(int(z / .8)): k = i * .8; segs += [((x - s, y - s, k), (x + s, y - s, k + .8)), ((x + s, y - s, k), (x + s, y + s, k + .8)), ((x + s, y + s, k), (x - s, y + s, k + .8)), ((x - s, y + s, k), (x - s, y - s, k + .8))]
    tubes('mast', segs, .018, steel, 5); d = Vector(tgt) - Vector(p); yaw = math.atan2(d.y, d.x); lamp = mat('lamp', (0, 0, 0), .4, emit=col, es=55); R = Matrix.Rotation(yaw, 4, 'Z')
    for i in range(4):
        for j in range(2): q = Vector(p) + R @ Vector((.12, (i - 1.5) * .52, j * .42)); o = box('can', q, (.16, .44, .34), steel, .02, yaw); o = box('lens', q + R @ Vector((.085, 0, 0)), (.01, .36, .27), lamp, 0, yaw)
    spot(Vector(p) + R @ Vector((.4, 0, .2)), tgt, energy, angle, .6, col, .8)

def pad(lights=True, red=True, wet=.55, far=True, size=700, crowd=True, redy=17):
    """the night test site"""
    A = asphalt('pad', wet); bpy.ops.mesh.primitive_plane_add(size=size); g = bpy.context.object; g.name = 'ground'; g.data.materials.append(A); sky()
    if far:
        rnd = random.Random(4); E = [mat(f'far{i}', (0, 0, 0), 1, emit=c, es=e) for i, (c, e) in enumerate([((1, .75, .45), 26), ((.8, .9, 1), 30), ((1, .12, .06), 22)])]
        for i in range(120):
            a = rnd.uniform(0, 2 * math.pi); d = rnd.uniform(150, 330); b = box('fl', (d * math.cos(a), d * math.sin(a), rnd.choice([1.5, 2, 3, 5, 8])), (.5, .5, .4), E[0 if rnd.random() < .5 else (1 if rnd.random() < .8 else 2)])
        hill = mat('hill', (.004, .005, .007), 1); V, F = [], []; n = 160
        for i in range(n): a = 2 * math.pi * i / n; h = 9 + 7 * math.sin(a * 3 + 1) + 5 * math.sin(a * 7) + 2.5 * math.sin(a * 17 + 2); V += [(345 * math.cos(a), 345 * math.sin(a), -2), (345 * math.cos(a), 345 * math.sin(a), max(3, h))]
        mesh('hills', V, [(2 * i, 2 * ((i + 1) % n), 2 * ((i + 1) % n) + 1, 2 * i + 1) for i in range(n)], hill)
    if red:
        for y in (redy, -redy): led('redline', (-90, y, .07), (90, y, .07), .035, (1, .02, .012), 16)
    return A

PEOPLE = {}
def people(face=-1, bright=False):
    """six joined low-poly spectators (three of them filming / cheering), facing `face` along y"""
    if (face, bright) in PEOPLE: return PEOPLE[(face, bright)]
    cols = [(.26, .035, .05), (.03, .09, .22), (.30, .22, .07), (.05, .16, .13), (.34, .33, .32), (.13, .06, .16)] if bright else [(.03, .035, .05), (.10, .10, .11), (.16, .05, .04), (.05, .09, .14), (.22, .20, .17), (.02, .02, .02)]
    cloth = [mat(f'cl{i}{bright}', c, .85) for i, c in enumerate(cols)]; skin = mat('skin', (.42, .26, .18), .6); hair = mat('hair', (.02, .015, .012), .6); ph = mat('phone', (0, 0, 0), .3, emit=(.75, .87, 1), es=5); protos = []
    for k in range(6):
        parts = []
        def ell(c, r, m, n=10): bpy.ops.mesh.primitive_uv_sphere_add(segments=n + 4, ring_count=n, location=c); o = bpy.context.object; o.scale = r; o.data.materials.append(m); o.data.shade_smooth(); parts.append(o)
        c = cloth[k]; up = k % 3 == 0; cheer = k == 4; ell((0, 0, 1.18), (.21, .13, .33), c); ell((0, 0, .58), (.17, .13, .60), cloth[(k + 4) % 6]); ell((0, 0, 1.44), (.23, .11, .10), c); ell((0, 0, 1.68), (.088, .10, .125), skin); ell((0, .02 * face, 1.72), (.098, .11, .115), hair)
        for s in (-1, 1):
            if up: ell((s * .20, face * .16, 1.50), (.05, .20, .06), c); ell((s * .09, face * .33, 1.58), (.045, .05, .05), skin)
            elif cheer: ell((s * .27, 0, 1.72), (.055, .06, .30), c); ell((s * .29, 0, 2.04), (.05, .05, .06), skin)
            else: ell((s * .25, 0, 1.16), (.055, .07, .30), c)
        if up: parts.append(box('ph', (0, face * .36, 1.62), (.15, .012, .08), ph))
        bpy.ops.object.select_all(action='DESELECT'); [q.select_set(True) for q in parts]; bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); bpy.ops.object.join(); o = bpy.context.object; protos.append(o.data); bpy.data.objects.remove(o)
    PEOPLE[(face, bright)] = protos; return protos
def stand(protos, x, y, z, rnd):
    o = bpy.data.objects.new('p', rnd.choice(protos)); bpy.context.scene.collection.objects.link(o); s = rnd.uniform(.92, 1.08); o.location = (x, y, z); o.scale = (s, s, s); o.rotation_euler.z = rnd.uniform(-.35, .35); return o

def barrier_crowd(x0, x1, y, face=-1, rows=3, seed=1, density=1.0, bright=False):
    """spectators behind a barrier"""
    rnd = random.Random(seed); steel = mat('rail', (.35, .35, .37), .35, 1); seg = [((x0, y, 1.05), (x1, y, 1.05)), ((x0, y, .18), (x1, y, .18))] + [((x, y, .0), (x, y, 1.05)) for x in np.arange(x0, x1, .22)]; tubes('rail', seg, .014, steel, 5)
    if rows:
        P = people(face, bright)
        for r in range(rows):
            for i in range(int((x1 - x0) / .62 * density)): stand(P, x0 + (i + .5) * .62 / density + rnd.uniform(-.16, .16), y - face * (.55 + r * .75 + rnd.uniform(-.12, .12)), r * .22, rnd)

def jramp():
    """the hot-wheels style wall: lit deck, red LED edges, steel truss behind it"""
    R = LV.RAMP; x0, r, th, Ln, hw, tk = R['x0'], R['R'], R['th'], R['L'], R['hw'], R['tk']; n = 90; P = []
    for i in range(n + 1): t = th * i / n; P.append((x0 + r * math.sin(t), r - r * math.cos(t), t))
    for i in range(1, 13): P.append((P[n][0] + Ln * i / 12 * math.cos(th), P[n][1] + Ln * i / 12 * math.sin(th), th))
    P = [(x0 - 3 + .5 * i, 0.012 if i else .004, 0) for i in range(6)] + P; deck = concrete('deck', (.17, .17, .168), .66, stain=.6); N, L, B = nodes(deck); V, F = [], []; s = 0; S = []
    for i, (x, z, t) in enumerate(P):
        nx, nz = -math.sin(t), math.cos(t); k = min(tk, .02 + .06 * i); V += [(x, -hw, z), (x, hw, z), (x - nx * k, hw, z - nz * k), (x - nx * k, -hw, z - nz * k)]
    m = len(P); F = [(4 * i + a, 4 * i + 4 + a, 4 * i + 4 + (a + 1) % 4, 4 * i + (a + 1) % 4) for i in range(m - 1) for a in range(4)] + [(0, 1, 2, 3), (4 * m - 1, 4 * m - 2, 4 * m - 3, 4 * m - 4)]; o = mesh('deck', V, F, deck, False)
    line = mat('line', (.8, .8, .8), .5, emit=(1, 1, 1), es=.25); V = []
    for x, z, t in P: nx, nz = -math.sin(t), math.cos(t); V += [(x + nx * .012, -.055, z + nz * .012), (x + nx * .012, .055, z + nz * .012)]
    mesh('cline', V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(m - 1)], line); pj = []
    for i in range(12, m, 6): x, z, t = P[i]; nx, nz = -math.sin(t), math.cos(t); pj.append(((x + nx * .004, -hw, z + nz * .004), (x + nx * .004, hw, z + nz * .004)))
    tubes('joints', pj, .008, mat('joint', (.05, .05, .05), .9), 4); redm = mat('rampled', (0, 0, 0), .4, emit=(1, .010, .006), es=1.5)
    for sg in (-1, 1): tubes('edge', [((P[i][0] - math.sin(P[i][2]) * .03, sg * (hw + .03), P[i][1] + math.cos(P[i][2]) * .03), (P[i + 1][0] - math.sin(P[i + 1][2]) * .03, sg * (hw + .03), P[i + 1][1] + math.cos(P[i + 1][2]) * .03)) for i in range(6, m - 1)], .03, redm, 6)
    steel = mat('truss', (.30, .31, .33), .42, .9); seg, seg2 = [], []; top = max(p[1] for p in P); xb = x0 + r + 2.2
    for y in (-hw, hw):
        back = []
        for z in np.arange(0, top + .3, 1.6): back.append((xb, y, z))
        front = [(xb - 1.5, y, z) for z in np.arange(0, top + .3, 1.6)]
        for a, b in zip(back, back[1:]): seg.append((a, b))
        for a, b in zip(front, front[1:]): seg.append((a, b))
        for i in range(len(back)): seg2.append((back[i], front[i])); (seg2.append((back[i], front[i + 1])) if i + 1 < len(front) else 0)
        roof = [(x, y, top + .9 + .02 * (xb - x)) for x in np.arange(xb, x0 + r * math.sin(th) + Ln * math.cos(th) + 1.0, -1.6)]; rl = [(x, y, z - 1.2) for x, y, z in roof]
        for a, b in zip(roof, roof[1:]): seg.append((a, b))
        for a, b in zip(rl, rl[1:]): seg.append((a, b))
        for i in range(len(roof)): seg2.append((roof[i], rl[i])); (seg2.append((roof[i], rl[i + 1])) if i + 1 < len(rl) else 0)
        for i in range(8, m, 5):
            x, z, t = P[i]; q = (x + math.sin(t) * tk, y, z - math.cos(t) * tk)
            if t < math.radians(100): seg2.append((q, (xb - 1.5, y, max(0, z - .8 if z > 1 else 0))))
            else: j = min(range(len(rl)), key=lambda k: abs(rl[k][0] - q[0])); seg2.append((q, rl[j]))
    for z in np.arange(0, top + .3, 1.6): seg2 += [((xb, -hw, z), (xb, hw, z)), ((xb - 1.5, -hw, z), (xb - 1.5, hw, z)), ((xb, -hw, z), (xb, hw, min(top, z + 1.6)))]
    for a in roof: seg2.append((a, (a[0], -a[1], a[2])))
    tubes('truss', seg, .085, steel, 8); tubes('truss2', seg2, .042, steel, 6); [box('foot', (x, y, .15), (1.0, 1.0, .3), concrete('foot', (.3, .3, .3)), .03) for x in (xb, xb - 1.5) for y in (-hw, hw)]
    for sg in (-1, 1): area((x0 - 6, sg * 9, .5), (x0 + r, 0, r), 1.2, 1500, (.95, .97, 1), spread=70, name='rampfill')

def beams(P, col=(.45, .75, 1), es=.05, L=26, r0=.12, r1=.9):
    """thin search-light beams: cones that fade along their length. P = [(foot, direction), ...]"""
    m = bpy.data.materials.new('beam'); m.use_nodes = True; N, K = m.node_tree.nodes, m.node_tree.links; N.clear(); o = N.new('ShaderNodeOutputMaterial'); a = N.new('ShaderNodeAttribute'); a.attribute_name = 'fade'; lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .5; e = N.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (*col, 1); f = math_(N, K, 'MULTIPLY', a.outputs['Fac'], math_(N, K, 'POWER', math_(N, K, 'SUBTRACT', 1, lw.outputs['Facing']), 2.0)); K.new(math_(N, K, 'MULTIPLY', f, es), e.inputs['Strength']); t = N.new('ShaderNodeBsdfTransparent'); ad = N.new('ShaderNodeAddShader'); K.new(e.outputs[0], ad.inputs[0]); K.new(t.outputs[0], ad.inputs[1]); K.new(ad.outputs[0], o.inputs['Surface']); V, F, A = [], [], []; n = 20
    for p, d in P:
        p, d = Vector(p), Vector(d).normalized(); u = d.orthogonal().normalized(); w = d.cross(u); b = len(V)
        for k in range(9): t_ = k / 8; r = r0 + (r1 - r0) * t_; V += [tuple(p + d * (L * t_) + (u * math.cos(2 * math.pi * i / n) + w * math.sin(2 * math.pi * i / n)) * r) for i in range(n)]; A += [(1 - t_) ** 1.6] * n
        F += [(b + k * n + i, b + k * n + (i + 1) % n, b + (k + 1) * n + (i + 1) % n, b + (k + 1) * n + i) for k in range(8) for i in range(n)]
    ob = mesh('beams', V, F, m, True); at = ob.data.attributes.new('fade', 'FLOAT', 'POINT'); at.data.foreach_set('value', A); ob.visible_shadow = ob.visible_diffuse = False; return ob
