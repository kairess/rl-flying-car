"""Builds the car (body, wheel, nozzle parts) from measured section curves and saves assets/car.blend."""
import bpy, bmesh, math, os, sys
import numpy as np
from scipy.interpolate import Akima1DInterpolator
from scipy.ndimage import gaussian_filter1d
from mathutils import Matrix, Vector
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); TEX = ROOT + '/assets/tex'
CG = 0.42
ARCH_F, ARCH_R, WZ = 1.695, -1.13, 0.350

# ---- feature lines: x -> (y, z above ground)
LINES = {      # solved from three photographs at once (camera positions + mirror symmetry), not read off one picture
 'L0': dict(x=[2.480, 2.30, 2.10, 1.90, 1.79, 1.60, 1.30, 1.00, .76, .538, .35, .15, -.208, -.73, -1.178, -1.55, -1.835], y=[0] * 17,
            z=[.457, .542, .634, .708, .741, .812, .925, 1.030, 1.092, 1.135, 1.156, 1.164, 1.150, 1.040, .925, .884, .893], r=.20),
 'LH': dict(x=[2.458, 2.30, 2.10, 1.90, 1.775, 1.70, 1.64, 1.587, 1.30, 1.00, .76, .538, .35, .15, -.208, -.73, -1.178, -1.55, -1.835], y=[.600, .570, .532, .490, .468, .580, .685, .778, .722, .655, .600, .552, .528, .517, .505, .450, .330, .300, .330],
            z=[.451, .537, .630, .704, .738, .752, .768, .784, .886, .986, 1.052, 1.101, 1.121, 1.127, 1.117, 1.040, .930, .882, .893], r=.03),
 'LP': dict(x=[2.455, 2.40, 2.30, 2.20, 2.10, 2.00, 1.90, 1.80, 1.70, 1.64, 1.587, 1.30, 1.00, .76, .538, .35, .15, -.208, -.73, -1.178, -1.55, -1.835], y=[.613, .631, .676, .720, .761, .795, .823, .843, .848, .830, .800, .738, .670, .614, .565, .540, .529, .517, .470, .430, .412, .402],
            z=[.457, .488, .545, .604, .660, .709, .747, .774, .786, .786, .782, .880, .980, 1.046, 1.095, 1.115, 1.121, 1.111, 1.050, .980, .922, .893], r=.010),
 'LB': dict(x=[2.452, 2.30, 2.10, 1.90, 1.70, 1.587, 1.45, 1.10, .76, .55, .30, 0, -.30, -.60, -.90, -1.178, -1.55, -1.835], y=[.614, .735, .872, .922, .934, .930, .925, .912, .890, .868, .826, .765, .702, .650, .625, .630, .650, .660],
            z=[.450, .512, .606, .684, .732, .750, .768, .784, .794, .804, .821, .845, .874, .905, .924, .925, .905, .889], r=.09),
 'LC': dict(x=[2.450, 2.30, 2.03, 1.88, 1.70, 1.135, .76, .35, -.04, -.60, -1.178, -1.55, -1.835], y=[.616, .775, .940, .964, .974, .978, .958, .934, .920, .922, .930, .905, .862],
            z=[.440, .487, .553, .585, .620, .672, .706, .748, .786, .820, .858, .884, .889], r=.018),
 'LM': dict(x=[2.435, 2.30, 2.03, 1.70, 1.135, .35, -.04, -.60, -1.178, -1.55, -1.835], y=[.628, .775, .945, .980, .972, .938, .930, .950, .993, .962, .884], z=[.350, .372, .398, .425, .445, .490, .520, .585, .690, .785, .855], r=.10),
 'LS': dict(x=[2.412, 2.30, 2.15, 2.03, 1.90, 1.70, 1.135, .35, -.04, -.60, -1.178, -1.55, -1.835], y=[.650, .755, .868, .920, .948, .966, .948, .915, .908, .925, .968, .935, .868], z=[.268, .264, .260, .256, .250, .246, .245, .285, .310, .380, .560, .680, .772], r=.006),
 'LF': dict(x=[2.40, 2.30, 2.15, 2.03, 1.90, 1.70, 1.135, .35, -.04, -.60, -1.178, -1.55, -1.835], y=[.648, .750, .858, .908, .932, .945, .925, .895, .890, .900, .915, .885, .82], z=[.160, .157, .152, .146, .136, .122, .108, .108, .108, .110, .250, .460, .765], r=.02),
}
ORDER = ['L0', 'LH', 'LP', 'LB', 'LC', 'LM', 'LS', 'LF']
SEG = [18, 8, 10, 6, 8, 6, 5]; BULGE = [.0, .010, .012, .004, .010, .004, .0]
RN = 7

def loft():
    u = np.linspace(0, 1, 420); xs = 2.455 - (2.455 + 1.835) * (u + .035 * np.sin(2 * np.pi * u) * -1 * 0)
    ip = {k: (Akima1DInterpolator(np.array(L['x'])[::-1], np.array(L['y'], float)[::-1], method='makima'), Akima1DInterpolator(np.array(L['x'])[::-1], np.array(L['z'], float)[::-1], method='makima')) for k, L in LINES.items()}
    secs, owner = [], None; h = (xs[0] - xs[-1]) / (len(xs) - 1); C = {}
    for k in ORDER:
        lx = np.clip(xs, min(LINES[k]['x']), max(LINES[k]['x'])); a = np.stack([ip[k][0](lx), ip[k][1](lx)], 1)
        if k in ('LB', 'LC', 'LM', 'LS', 'LF'):      # body sides: fair the curves so highlights run without ripples
            n = 60; pad = np.concatenate([2 * a[0] - a[n:0:-1], a, 2 * a[-1] - a[-2:-n - 2:-1]]); a = gaussian_filter1d(pad, .075 / h, axis=0)[n:-n]
        C[k] = a
    CR = ['L0', 'LH', 'LP', 'LB', 'LC', 'LS', 'LF']; RAD = [0, .03, .010, .06, .040, .006, 0]; NS = [18, 8, 10, 10, 18, 5]
    def quad(a, m, b):      # one smooth curve through three points
        tm = np.linalg.norm(m - a) / (np.linalg.norm(m - a) + np.linalg.norm(b - m) + 1e-12); tm = min(.8, max(.2, tm))
        return lambda t: a * (t - tm) * (t - 1) / tm + m * t * (t - 1) / (tm * (tm - 1)) + b * t * (t - tm) / (1 - tm)
    for ix, x in enumerate(xs):
        P = [C[k][ix] for k in CR]; n = len(P); SG = []
        for i in range(n - 1):
            a, b = P[i], P[i + 1]; e = b - a; L = np.linalg.norm(e) + 1e-9; nn = np.array([-e[1], e[0]]) / L
            if i == 0: nn = nn if nn[1] > 0 else -nn; bl = (a[1] - b[1]) / 4      # crown of the glass pane
            else: nn = nn if nn @ (np.array([0.0, .45]) - (a + b) / 2) < 0 else -nn; bl = [0, .008, .010, .003, 0, 0][i] * min(1, L / .15) * float(np.clip((x + 1.835) / .5, 0, 1))
            SG.append(quad(a, C['LM'][ix], b) if i == 4 else (lambda t, a=a, e=e, nn=nn, bl=bl: a + e * t + nn * bl * 4 * t * (1 - t)))
        ln = [np.linalg.norm(P[i + 1] - P[i]) + 1e-9 for i in range(n - 1)]; rad = [RAD[i] if i in (0, n - 1) else min(RAD[i] * (1 if i != 4 else .15 + .85 * float(np.clip((2.42 - x) / .4, 0, 1))) * (.12 + .88 * float(np.clip((x + 1.80) / .40, 0, 1))), .42 * ln[i - 1], .42 * ln[i]) for i in range(n)]
        pts, own, mark = [], [], {}
        for i in range(n):
            if 0 < i < n - 1:
                A, B = SG[i - 1](1 - rad[i] / ln[i - 1]), SG[i](rad[i] / ln[i]); mark[i] = (len(pts), len(pts) + RN - 1)
                for t in np.linspace(0, 1, RN): pts.append((1 - t) ** 2 * A + 2 * t * (1 - t) * P[i] + t * t * B); own.append(i - 1 if t < .5 else i)
            else: pts.append(P[i]); own.append(min(i, n - 2))
            if i < n - 1:
                for t in np.linspace(rad[i] / ln[i], 1 - rad[i + 1] / ln[i], NS[i] + 2)[1:-1]: pts.append(SG[i](t)); own.append(i)
        w = float(np.clip((x - 1.42) / .24, 0, 1)); w = w * w * (3 - 2 * w)      # over the front wing the flank is one smooth sweep, along the cabin it breaks at the window sill
        if w > 0:
            i0, i1 = mark[2][1], mark[4][0]; q = quad(pts[i0], P[3], pts[i1])
            for m, t in zip(range(i0 + 1, i1), np.linspace(0, 1, i1 - i0 + 1)[1:-1]): pts[m] = (1 - w) * pts[m] + w * q(t)
        secs.append([(x, *p) for p in pts]); owner = own
    return np.array(secs), owner

def new_mat(name): m = bpy.data.materials.new(name); m.use_nodes = True; return m, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes['Principled BSDF']

def paint_mat(name, tex, axes, scale_v, off_v):
    """White satin paint / tinted glass / black trim / panel gaps, blended by a projected mask."""
    m, N, K, B = new_mat(name); N.remove(B); out = N['Material Output']
    tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); K.new(tc.outputs['Object'], sp.inputs[0]); cb = N.new('ShaderNodeCombineXYZ')
    def lin(o, a, b): q = N.new('ShaderNodeMath'); q.operation = 'MULTIPLY_ADD'; K.new(o, q.inputs[0]); q.inputs[1].default_value = a; q.inputs[2].default_value = b; return q.outputs[0]
    K.new(lin(sp.outputs['X'], 1 / 4.9, 2.1 / 4.9), cb.inputs[0]); K.new(lin(sp.outputs[axes], scale_v, off_v), cb.inputs[1])
    im = N.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(f'{TEX}/{tex}.png'); im.image.colorspace_settings.name = 'Non-Color'; im.interpolation = 'Cubic'; im.extension = 'EXTEND'; K.new(cb.outputs[0], im.inputs[0])
    ch = N.new('ShaderNodeSeparateColor'); K.new(im.outputs[0], ch.inputs[0])
    def pbsdf(col, rough, metal=0, coat=0, cr=.05, ior=1.5, spec=.5):
        b = N.new('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = cr; b.inputs['IOR'].default_value = ior; b.inputs['Specular IOR Level'].default_value = spec; return b
    white = pbsdf((.80, .80, .785), .38, 0, .55, .12); glass = pbsdf((.060, .036, .024), .035, 0, 1, .0, 1.6, .8); black = pbsdf((.012, .012, .014), .36, 0, .25, .2)
    # carbon weave sheen on trim
    w = N.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value = 90; w.inputs['Distortion'].default_value = 0; K.new(tc.outputs['Object'], w.inputs['Vector'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .9; bp.inputs['Distance'].default_value = .004; iv = N.new('ShaderNodeMath'); iv.operation = 'SUBTRACT'; iv.inputs[0].default_value = 1; K.new(ch.outputs[2], iv.inputs[1]); K.new(iv.outputs[0], bp.inputs['Height'])
    for b in (white, black, glass): K.new(bp.outputs[0], b.inputs['Normal'])
    def mix(f, a, b): q = N.new('ShaderNodeMixShader'); K.new(f, q.inputs[0]); K.new(a, q.inputs[1]); K.new(b, q.inputs[2]); return q.outputs[0]
    gap = pbsdf((.004, .004, .004), .8, spec=.1); s = mix(ch.outputs[0], white.outputs[0], glass.outputs[0]); s = mix(ch.outputs[1], s, black.outputs[0]); s = mix(ch.outputs[2], s, gap.outputs[0])
    ie = N.new('ShaderNodeTexImage'); ie.image = bpy.data.images.load(f'{TEX}/{tex}_em.png'); ie.image.colorspace_settings.name = 'Non-Color'; ie.extension = 'EXTEND'; K.new(cb.outputs[0], ie.inputs[0])
    em = N.new('ShaderNodeEmission'); em.name = 'LAMP'
    if tex == 'top': em.inputs[0].default_value = (.85, .93, 1, 1); em.inputs[1].default_value = 9
    else:
        r = N.new('ShaderNodeMath'); r.operation = 'GREATER_THAN'; K.new(sp.outputs['X'], r.inputs[0]); r.inputs[1].default_value = 0; c = N.new('ShaderNodeMix'); c.data_type = 'RGBA'; K.new(r.outputs[0], c.inputs['Factor']); c.inputs['A'].default_value = (1, .02, .01, 1); c.inputs['B'].default_value = (1, .30, .03, 1); K.new(c.outputs['Result'], em.inputs[0]); em.inputs[1].default_value = 5
    K.new(mix(ie.outputs[0], s, em.outputs[0]), out.inputs['Surface']); return m

def simple(name, col, rough, metal=0, coat=0, emit=None, es=0):
    m, N, K, B = new_mat(name); B.inputs['Base Color'].default_value = (*col, 1); B.inputs['Roughness'].default_value = rough; B.inputs['Metallic'].default_value = metal; B.inputs['Coat Weight'].default_value = coat
    if emit: B.inputs['Emission Color'].default_value = (*emit, 1); B.inputs['Emission Strength'].default_value = es
    return m

def mesh_obj(name, v, f, mats=(), idx=None, smooth=30):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, p)) for p in v], [], [tuple(map(int, q)) for q in f]); [me.materials.append(m) for m in mats]
    if idx is not None: me.polygons.foreach_set('material_index', np.asarray(idx, np.int32))
    me.validate(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if smooth: me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(smooth))
    return o

def lathe(name, prof, n=64, axis='y', mat=None, smooth=35):
    """prof: list of (radius, offset along axis)"""
    v, f = [], []; k = len(prof)
    for i in range(n):
        a = 2 * math.pi * i / n; c, s = math.cos(a), math.sin(a)
        for r, h in prof: v.append({'y': (r * c, h, r * s), 'x': (h, r * c, r * s), 'z': (r * c, r * s, h)}[axis])
    for i in range(n):
        for j in range(k - 1): q = [i * k + j, i * k + j + 1, ((i + 1) % n) * k + j + 1, ((i + 1) % n) * k + j]; f.append(q if axis == 'x' or axis == 'z' else q[::-1])
    return mesh_obj(name, v, f, [mat] if mat else [], smooth=smooth)

def slab(name, pts_yz, x0, x1, mat, bevel=.004, taper=1.0):
    n = len(pts_yz); cy = np.mean([p[0] for p in pts_yz]); cz = np.mean([p[1] for p in pts_yz])
    v = [(x0, y, z) for y, z in pts_yz] + [(x1, cy + (y - cy) * taper, cz + (z - cz) * taper) for y, z in pts_yz]
    f = [list(range(n)), list(range(2 * n - 1, n - 1, -1))] + [[i, i + n, (i + 1) % n + n, (i + 1) % n] for i in range(n)]
    o = mesh_obj(name, v, f, [mat]); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 3; b.limit_method = 'ANGLE'
    return o

def apply_all(objs):
    for i, o in enumerate(objs):
        if o.type == 'FONT':
            me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); n = bpy.data.objects.new('txt', me); bpy.context.scene.collection.objects.link(n); n.matrix_world = o.matrix_world.copy(); objs[i] = n; bpy.data.objects.remove(o)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world); o.modifiers.clear(); o.data = me; o.matrix_world = Matrix()

def join(objs, name):
    apply_all(objs); bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); o = bpy.context.object; o.name = name; o.data.name = name; return o

def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    zoff = CG   # textures use height above ground
    M = dict(side=paint_mat('paint_side', 'side', 'Z', 1 / 1.225, zoff / 1.225), top=paint_mat('paint_top', 'top', 'Y', 1 / 2.45, .5), black=simple('trim_black', (.012, .012, .014), .34, 0, .3), satin=simple('trim_satin', (.070, .073, .080), .36, .25, .35), rubber=simple('rubber', (.012, .012, .012), .78),
             well=simple('well', (.004, .004, .004), .9), white=simple('panel_white', (.80, .80, .785), .38, 0, .5), gold=simple('nozzle_gold', (.62, .42, .22), .28, 1), steel=simple('steel', (.55, .53, .50), .25, 1), dark=simple('dark_metal', (.05, .05, .055), .35, .8),
             tail=simple('taillight', (.1, 0, 0), .3, 0, 0, (1, .010, .006), 7), drl=simple('front_bar', (.2, .2, .2), .3, 0, 0, (.88, .95, 1), 9), disc=simple('wheel_disc', (.74, .74, .75), .36, .45), spoke=simple('wheel_spoke', (.02, .02, .022), .25, .4, .6), brake=simple('brake_gold', (.55, .36, .12), .4, .8), plate=simple('plate', (.62, .62, .63), .42, .35))
    secs, own = loft(); ns, npnt = secs.shape[:2]; V, F, I = [], [], []
    for sg in (1, -1):
        b = len(V); V += [(x, sg * y, z - CG) for s in secs for x, y, z in s]
        for i in range(ns - 1):
            for j in range(npnt - 1):
                q = [b + i * npnt + j, b + i * npnt + j + 1, b + (i + 1) * npnt + j + 1, b + (i + 1) * npnt + j]; F.append(q[::-1] if sg > 0 else q); I.append(1 if own[j] < 2 else 0)
        # floor strip to the centre
        fl = len(V); V += [(s[-1][0], 0, s[-1][2] - CG) for s in secs]
        for i in range(ns - 1): q = [b + i * npnt + npnt - 1, fl + i, fl + i + 1, b + (i + 1) * npnt + npnt - 1]; F.append(q[::-1] if sg > 0 else q); I.append(2)
        # tail cap
        t = b + (ns - 1) * npnt; c0 = len(V); V.append((secs[-1][0][0] + .16, 0, secs[-1][-1][2] - CG)); 
        for j in range(npnt - 1): q = [t + j, t + j + 1, c0]; F.append(q[::-1] if sg > 0 else q); I.append(2)
        c1 = len(V); V += [(2.15, y * .97, z - CG) for _, y, z in secs[0]] + [(2.15, 0, secs[0][-1][2] - CG)]; cc = c1 + npnt      # open mouth: the nose walls run back to a rear wall
        for j in range(npnt - 1): q = [b + j, b + j + 1, c1 + j + 1, c1 + j]; F.append(q if sg > 0 else q[::-1]); I.append(3); q = [c1 + j, c1 + j + 1, cc]; F.append(q if sg > 0 else q[::-1]); I.append(3)
    hull = mesh_obj('hull', V, F, [M['side'], M['top'], M['black'], M['well']], I, smooth=None); bm = bmesh.new(); bm.from_mesh(hull.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-4); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(hull.data); bm.free()
    # wheel arches
    cutters = []
    for x, r in ((ARCH_F, .392), (ARCH_R, .410)):
        for sg in (1, -1):
            o = lathe('cut', [(0, sg * .735), (r - .035, sg * .735), (r, sg * .90), (r, sg * 1.3), (0, sg * 1.3)], 96, 'y', M['well'], None); o.location = (x, 0, WZ - CG + .01); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); cutters.append(o)
    for c in cutters: b = hull.modifiers.new('b', 'BOOLEAN'); b.operation = 'DIFFERENCE'; b.object = c; b.solver = 'EXACT'; b.material_mode = 'TRANSFER'
    apply_all([hull]); [bpy.data.objects.remove(c) for c in cutters]; hull.data.shade_smooth(); hull.data.set_sharp_from_angle(angle=math.radians(32)); wn = hull.modifiers.new('wn', 'WEIGHTED_NORMAL'); wn.mode = 'FACE_AREA_WITH_ANGLE'; wn.weight = 90; wn.keep_sharp = True; apply_all([hull]); parts = [hull]
    gz = lambda pts: [(y, z - CG) for y, z in pts]
    # nose: thin light bar, black band, splitter with raised corners
    def bow(name, half, z0, z1, x0, x1, m, bev, sag=.026, n=17, slope=0):      # bar that follows the slightly bowed nose
        v, f = [], []
        for k in range(n):
            y = half * (2 * k / (n - 1) - 1); d = -sag * (y / half) ** 2; v += [(x0 + d, y, z0 - CG), (x1 + d - slope, y, z0 - CG), (x1 + d, y, z1 - CG), (x0 + d, y, z1 - CG)]
        for k in range(n - 1): f += [[4 * k + a, 4 * k + (a + 1) % 4, 4 * k + 4 + (a + 1) % 4, 4 * k + 4 + a] for a in range(4)]
        f += [[0, 1, 2, 3], [4 * n - 1 - a for a in range(4)]]; o = mesh_obj(name, v, f, [m]); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(o.data); b.free()
        if bev: w = o.modifiers.new('b', 'BEVEL'); w.width = bev; w.segments = 3; w.limit_method = 'ANGLE'
        parts.append(o)
    bow('drl', .606, .4430, .4490, 2.40, 2.462, M['drl'], .002, .004); bow('band', .608, .330, .440, 2.34, 2.456, M['satin'], .008, .004, slope=.022)
    bow('seam', .608, .440, .443, 2.36, 2.448, M['well'], 0, .004)
    sp_v = []; prof = [(-.935, 2.105, .150, .014), (-.815, 2.27, .152, .016), (-.690, 2.415, .155, .018), (-.630, 2.470, .158, .020), (-.545, 2.535, .176, .028), (-.30, 2.566, .178, .030), (0, 2.576, .179, .030)]; prof = prof + [(-a, b, c, d) for a, b, c, d in prof[-2::-1]]
    for y, x, z, h in prof: sp_v += [(x, y, z - CG), (x - .012, y, z + h - CG), (min(x - .16, 2.30), y, z + h + .004 - CG), (min(x - .16, 2.30), y, z - .012 - CG)]
    sp_f = [[4 * i + a, 4 * i + (a + 1) % 4, 4 * i + 4 + (a + 1) % 4, 4 * i + 4 + a] for i in range(len(prof) - 1) for a in range(4)] + [[0, 1, 2, 3], [4 * len(prof) - 1 - a for a in range(4)]]
    s_ = mesh_obj('splitter', sp_v, sp_f, [M['satin']]); bm = bmesh.new(); bm.from_mesh(s_.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(s_.data); bm.free(); b = s_.modifiers.new('b', 'BEVEL'); b.width = .005; b.segments = 2; b.limit_method = 'ANGLE'; parts.append(s_)
    for y in (-.50, .50): parts.append(slab('vane', gz([(y - .007, .19), (y + .007, .19), (y + .007, .33), (y - .007, .33)]), 2.18, 2.38, M['black'], .002))
    parts.append(slab('radiator', gz([(-.44, .20), (.44, .20), (.44, .33), (-.44, .33)]), 2.17, 2.20, M['dark'], .004))
    for k in range(9): parts.append(slab('rib', gz([(-.43, .208 + .0135 * k), (.43, .208 + .0135 * k), (.43, .213 + .0135 * k), (-.43, .213 + .0135 * k)]), 2.195, 2.215, M['black'], 0))
    # tail: light bar recess, fascia, diffuser frame, four nozzles, four fan outlets
    parts.append(slab('tailband', gz([(-.848, .800), (.848, .800), (.843, .872), (-.843, .872)]), -1.82, -1.842, M['black'], .003))
    parts.append(slab('taillight', gz([(-.822, .829), (.822, .829), (.822, .843), (-.822, .843)]), -1.835, -1.850, M['tail'], .002))
    fas = [(-1.848, .802), (-1.825, .700), (-1.765, .612)]; fv = []
    for x, z in fas:
        for y in np.linspace(-1, 1, 9): fv.append((x - .006 * y * y, y * (.848 if z > .75 else .74 if z > .65 else .52), z - CG))
    ff = [[9 * i + j, 9 * i + j + 1, 9 * i + 10 + j, 9 * i + 9 + j] for i in range(2) for j in range(8)]; o = mesh_obj('fascia', fv, ff, [M['white']]); so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = .012; parts.append(o)
    parts.append(slab('plate', gz([(-.155, .632), (.155, .632), (.155, .742), (-.155, .742)]), -1.845, -1.855, M['plate'], .004))
    tx = bpy.data.curves.new('t', 'FONT'); tx.body = 'RL-512'; tx.size = .088; tx.extrude = .003; tx.align_x = 'CENTER'; tx.align_y = 'CENTER'; o = bpy.data.objects.new('t', tx); bpy.context.scene.collection.objects.link(o); o.rotation_euler = (math.pi / 2, 0, -math.pi / 2); o.location = (-1.856, 0, .687 - CG); tx.materials.append(M['dark']); bpy.context.view_layer.update(); parts.append(o)
    parts.append(slab('tailbox', gz([(-.84, .24), (.84, .24), (.865, .46), (.852, .72), (-.852, .72), (-.865, .46)]), -1.45, -1.725, M['black'], .02, .985))
    fr = [(-.62, .165), (.62, .165), (.66, .44), (.54, .575), (-.54, .575), (-.66, .44)]; inn = [(-.585, .20), (.585, .20), (.622, .43), (.52, .545), (-.52, .545), (-.622, .43)]
    fv = [(x, y, z - CG) for x in (-1.70, -1.86) for ring in (fr, inn) for y, z in ring]; ff = []
    for i in range(6): j = (i + 1) % 6; ff += [[12 + i, 12 + j, 18 + j, 18 + i], [i, j, 12 + j, 12 + i], [6 + i, 6 + j, 18 + j, 18 + i]]
    o = mesh_obj('frame', fv, ff, [M['black']]); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); be = o.modifiers.new('b', 'BEVEL'); be.width = .008; be.segments = 3; parts.append(o)
    parts.append(slab('shelf', gz([(-.63, .395), (.63, .395), (.63, .412), (-.63, .412)]), -1.70, -1.85, M['black'], .003))
    for y in (-.31, 0, .31): parts.append(slab('fin', gz([(y - .006, .19), (y + .006, .19), (y + .006, .40), (y - .006, .40)]), -1.68, -1.845, M['black'], .002))
    for y in (-.465, -.155, .155, .465): 
        parts.append(lathe('fan', [(.0, -1.79), (.028, -1.785), (.034, -1.76), (.055, -1.72), (.098, -1.70), (.100, -1.69)], 40, 'x', M['dark'])); parts[-1].location = (0, y, .295 - CG)
        for k in range(9):
            a = k * 2 * math.pi / 9; b = mesh_obj('blade', [(-1.735, .045 * math.cos(a), .045 * math.sin(a)), (-1.715, .098 * math.cos(a), .098 * math.sin(a)), (-1.70, .098 * math.cos(a + .5), .098 * math.sin(a + .5)), (-1.70, .045 * math.cos(a + .5), .045 * math.sin(a + .5))], [[0, 1, 2, 3]], [M['dark']]); b.location = (0, y, .295 - CG); parts.append(b)
    for y in (-.37, -.125, .125, .37):
        parts.append(lathe('noz', [(.022, -1.70), (.030, -1.74), (.050, -1.83), (.0555, -1.885), (.0585, -1.887), (.0585, -1.880), (.054, -1.83), (.040, -1.72)], 48, 'x', M['gold'])); parts[-1].location = (0, y, .475 - CG)
        parts.append(lathe('nozin', [(.0, -1.71), (.024, -1.71)], 32, 'x', M['well'])); parts[-1].location = (0, y, .475 - CG)
        parts.append(lathe('pipe', [(.034, -1.66), (.034, -1.74)], 24, 'x', M['dark'])); parts[-1].location = (0, y + .08, .485 - CG)
    # lift nozzles behind every wheel, yaw nozzles in the front corners
    for x in (1.215, -1.60):
        for y in (.80, -.80):
            parts.append(lathe('lift', [(.020, .02), (.024, -.03), (.040, -.085), (.043, -.110), (.046, -.110), (.046, -.104), (.040, -.07), (.036, -.02), (.036, .03)], 40, 'z', M['steel'])); parts[-1].location = (x, y, .16 - CG if x > 0 else .185 - CG)
            parts.append(lathe('liftin', [(.0, .0), (.024, .0)], 24, 'z', M['well'])); parts[-1].location = (x, y, .16 - CG if x > 0 else .185 - CG)
    ix = int(np.argmin(abs(secs[:, 0, 0] - 2.15))); half = secs[ix][secs[ix][:, 1] > .5]; ys = float(half[np.argmin(abs(half[:, 2] - .345)), 1])
    for sg in (1, -1): parts.append(lathe('yaw', [(.0, .002), (.016, .002), (.026, .014), (.030, .014), (.030, .0)], 32, 'y', M['dark'])); parts[-1].location = (2.15, sg * (ys - .012), .345 - CG); parts[-1].rotation_euler.z = -.42 * sg if sg > 0 else math.pi - .42 * sg
    # underbody
    um, N, K, B = new_mat('underbody'); tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); K.new(tc.outputs['Object'], mp.inputs[0]); mp.inputs['Scale'].default_value = (1 / 4.9, 1 / 2.45, 1); mp.inputs['Location'].default_value = (2.1 / 4.9, .5, 0)
    im = N.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(TEX + '/under.png'); im.image.colorspace_settings.name = 'Non-Color'; K.new(mp.outputs[0], im.inputs[0]); ch = N.new('ShaderNodeSeparateColor'); K.new(im.outputs[0], ch.inputs[0])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; K.new(ch.outputs[1], mx.inputs['Factor']); mx.inputs['A'].default_value = (.17, .165, .16, 1); mx.inputs['B'].default_value = (.5, .48, .45, 1); m2 = N.new('ShaderNodeMix'); m2.data_type = 'RGBA'; K.new(ch.outputs[2], m2.inputs['Factor']); K.new(mx.outputs['Result'], m2.inputs['A']); m2.inputs['B'].default_value = (.01, .01, .01, 1); m3 = N.new('ShaderNodeMix'); m3.data_type = 'RGBA'; K.new(ch.outputs[0], m3.inputs['Factor']); K.new(m2.outputs['Result'], m3.inputs['A']); m3.inputs['B'].default_value = (.5, .22, .05, 1)
    K.new(m3.outputs['Result'], B.inputs['Base Color']); B.inputs['Metallic'].default_value = .75; B.inputs['Roughness'].default_value = .42; bp = N.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = .004; bp.invert = True; K.new(ch.outputs[2], bp.inputs['Height']); K.new(bp.outputs[0], B.inputs['Normal'])
    parts.append(slab('floor', [(-.885, .100 - CG), (.885, .100 - CG), (.885, .112 - CG), (-.885, .112 - CG)], 1.27, -.70, um, .004)); parts.append(slab('floorF', [(-.52, .100 - CG), (.52, .100 - CG), (.52, .14 - CG), (-.52, .14 - CG)], 2.02, 1.27, um, .004)); parts.append(slab('floorR', [(-.52, .100 - CG), (.52, .100 - CG), (.52, .20 - CG), (-.52, .20 - CG)], -.70, -1.55, um, .004))
    for y in (-.36, -.12, .12, .36):
        ring = lathe('fanring', [(.085, -.012), (.110, -.012), (.110, .01)], 40, 'z', M['steel']); ring.location = (-.95, y, .100 - CG); parts.append(ring); d = lathe('fanhole', [(.0, .0), (.085, .0)], 40, 'z', M['well']); d.location = (-.95, y, .094 - CG); parts.append(d)
        for k in range(7): a = k * 2 * math.pi / 7; b = mesh_obj('bl', [(.02 * math.cos(a), .02 * math.sin(a), 0), (.082 * math.cos(a), .082 * math.sin(a), 0), (.082 * math.cos(a + .45), .082 * math.sin(a + .45), .006), (.02 * math.cos(a + .9), .02 * math.sin(a + .9), .004)], [[0, 1, 2, 3]], [M['dark']]); b.location = (-.95, y, .087 - CG); parts.append(b)
    for sg in (1, -1): parts.append(slab('skirt', [(sg * .872, .078 - CG), (sg * .890, .078 - CG), (sg * .890, .13 - CG), (sg * .872, .13 - CG)], 1.25, -.68, M['rubber'], .003))
    body = join(parts, 'CAR_body')
    # ---- wheel: axis along +y, outer face at +y
    R = .350; w = .135; W = []
    tyre = [(.284, -w + .012), (.300, -w), (.322, -w - .003), (.341, -w + .016), (R, -w + .045)]
    for y in np.linspace(-w + .05, w - .05, 13): g = abs(((y + w) / .054) % 1 - .5) > .42; tyre.append((R - (.007 if g else 0), y))
    tyre += [(R, w - .045), (.341, w - .016), (.322, w + .003), (.300, w), (.284, w - .012)]; W.append(lathe('tyre', tyre, 128, 'y', M['rubber'], 50))
    W.append(lathe('rim', [(.277, -w + .01), (.288, -w + .004), (.290, -w + .02), (.267, -w + .05), (.267, w - .05), (.284, w - .016), (.290, w - .010), (.290, w - .002), (.283, w - .001), (.279, w - .012)], 128, 'y', M['spoke'], 35))
    W.append(lathe('disc', [(.2795, w - .012), (.268, w - .020), (.18, w - .034), (.07, w - .042), (0, w - .042)], 128, 'y', M['disc'], 40)); W.append(lathe('back', [(.268, -.03), (0, -.03)], 64, 'y', M['well'], None))
    for k in range(6):
        a = k * math.pi / 3; sv = []; pr = [(.020, .040, .008), (.10, .037, .006), (.19, .036, .003), (.281, .040, -.003)]
        for r, hw_, h in pr: sv += [(r, w - .050 + 0, -hw_), (r, w - .008 + h, -hw_ * .78), (r, w - .008 + h, hw_ * .78), (r, w - .050, hw_)]
        sf = [[4 * i + b, 4 * i + b + 1, 4 * i + 5 + b, 4 * i + 4 + b] for i in range(3) for b in range(3)] + [[0, 1, 2, 3], [15, 14, 13, 12]]
        o = mesh_obj('spoke', sv, sf, [M['spoke']]); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); b = o.modifiers.new('b', 'BEVEL'); b.width = .003; b.segments = 2; o.rotation_euler.y = a; bpy.context.view_layer.update(); W.append(o)
        c = mesh_obj('slot', [(.105, w - .0010, -.010), (.235, w - .0040, -.013), (.235, w - .0040, .013), (.105, w - .0010, .010)], [[0, 1, 2, 3]], [M['well']], smooth=None); c.rotation_euler.y = a; W.append(c)
        c = mesh_obj('calip', [(.150, w - .0005, -.007), (.205, w - .0020, -.009), (.205, w - .0020, .009), (.150, w - .0005, .007)], [[0, 1, 2, 3]], [M['brake']], smooth=None); c.rotation_euler.y = a; (k % 2 == 0) and W.append(c)
    W.append(lathe('hub', [(.046, w - .05), (.046, w - .004), (.038, w + .002), (0, w + .002)], 48, 'y', M['spoke'])); bpy.context.view_layer.update(); wheel = join(W, 'CAR_wheel')
    print('body', len(body.data.polygons), 'wheel', len(wheel.data.polygons)); return body, wheel, M

if __name__ == '__main__':
    build(); bpy.ops.wm.save_as_mainfile(filepath=ROOT + '/assets/car.blend'); print('saved')
