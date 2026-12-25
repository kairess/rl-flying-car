"""Line-up and street vehicles. Same section-curve loft as the hero car, simpler detailing."""
import sys; sys.path.insert(0, __file__.rsplit('/', 1)[0]); import car as C; from car import *
P0 = ['L0', 'LH', 'LP', 'LB', 'LC', 'LM', 'LS', 'LF']
def lines(x, tz, ph, bh, ch, lz, py, by, cy, my, sy, r=(.2, .15, .05, .05, .02, .1, .03, .03), crown=.035):
    n = len(x); f = lambda y, z, r: dict(x=x, y=y, z=z, r=r)
    return {'L0': f([0] * n, tz, r[0]), 'LH': f([p * .62 for p in py], [t - crown * .4 for t in tz], r[1]), 'LP': f(py, ph, r[2]), 'LB': f(by, bh, r[3]), 'LC': f(cy, ch, r[4]), 'LM': f(my, [(a + b) / 2 for a, b in zip(ch, lz)], r[5]), 'LS': f(sy, lz, r[6]), 'LF': f([s * .96 for s in sy], [z - .08 for z in lz], r[7])}
def decal(o, rows, axis, mat, off=.005):
    """rows = grid of (u, v) points; shot along `axis` ('+x' = seen from the front ...) on to the body, so lamps and seams follow the surface"""
    from mathutils import Vector
    D = {'+x': (Vector((9, 0, 0)), Vector((-1, 0, 0)), lambda u, v: Vector((0, u, v))), '-x': (Vector((-9, 0, 0)), Vector((1, 0, 0)), lambda u, v: Vector((0, u, v))), '+y': (Vector((0, 9, 0)), Vector((0, -1, 0)), lambda u, v: Vector((u, 0, v))), '-y': (Vector((0, -9, 0)), Vector((0, 1, 0)), lambda u, v: Vector((u, 0, v)))}[axis]
    V, ok, n = [], [], len(rows[0])
    for r in rows:
        for u, v in r: h, p, nn, _ = o.ray_cast(D[2](u, v) + D[0], D[1]); V.append(tuple(p + nn * off if h else Vector((0, 0, 0)))); ok.append(h)
    F = [(i * n + j, i * n + j + 1, i * n + n + j + 1, i * n + n + j) for i in range(len(rows) - 1) for j in range(n - 1)]; F = [f for f in F if all(ok[a] for a in f)]
    d_ = mesh_obj('dc', V, F, [mat], smooth=None)
    if off > .01: d_.data.shade_smooth()      # curved glass: no facets in the reflections
    return d_
def grid(u0, u1, z0, z1, nu=18, nz=5, dz0=0, dz1=0): return [[(u0 + (u1 - u0) * i / (nu - 1), a + (b - a) * j / (nz - 1)) for i in range(nu)] for j in range(nz) for a, b in [(0, 0)] ] if False else [[(u0 + (u1 - u0) * i / (nu - 1), (z0 + dz0 * i / (nu - 1)) + ((z1 + dz1 * i / (nu - 1)) - (z0 + dz0 * i / (nu - 1))) * j / (nz - 1)) for i in range(nu)] for j in range(nz)]
def seam(pts, w=.012):
    out = []
    for i, (u, v) in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]; d = np.array([b[0] - a[0], b[1] - a[1]]); d = d / (np.linalg.norm(d) + 1e-9); n = np.array([-d[1], d[0]]) * w / 2; out.append([(u - n[0], v - n[1]), (u + n[0], v + n[1])])
    return out
def line_(a, b, n=14): return [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]
def vehicle(name, L, arches, wr, paint, glass_side, glass_top, decals, pillars=(), rough=.3, metal=0, coat=1):
    C.LINES.clear(); C.LINES.update(L); x0, x1 = L['L0']['x'][0], L['L0']['x'][-1]
    src = C.loft.__code__; xs = np.linspace(x0, x1, 200); ip = {k: (Akima1DInterpolator(np.array(v['x'])[::-1], np.array(v['y'], float)[::-1], method='makima'), Akima1DInterpolator(np.array(v['x'])[::-1], np.array(v['z'], float)[::-1], method='makima')) for k, v in L.items()}
    secs, own = [], None
    for x in xs:
        P = [np.array([float(ip[k][0](x)), float(ip[k][1](x))]) for k in P0]; pts, ow = [], []; n = len(P); cut = []
        for i in range(n):
            if i in (0, n - 1): cut.append((P[i], P[i])); continue
            a, b = P[i - 1] - P[i], P[i + 1] - P[i]; la, lb = np.linalg.norm(a) + 1e-9, np.linalg.norm(b) + 1e-9; d = min(L[P0[i]]['r'], .42 * la, .42 * lb); cut.append((P[i] + a / la * d, P[i] + b / lb * d))
        for i in range(n):
            if 0 < i < n - 1:
                for t in np.linspace(0, 1, 5): pts.append((1 - t) ** 2 * cut[i][0] + 2 * t * (1 - t) * P[i] + t * t * cut[i][1]); ow.append(i - 1 if t < .5 else i)
            else: pts.append(P[i]); ow.append(min(i, n - 2))
            if i < n - 1:
                for t in np.linspace(0, 1, 6)[1:-1]: pts.append(cut[i][1] * (1 - t) + cut[i + 1][0] * t); ow.append(i)
        secs.append([(x, *p) for p in pts]); own = ow
    M = [simple(name + '_paint', paint, rough, metal, coat), simple(name + '_glass', (.008, .009, .012), .04, 0, 1), simple('v_black', (.012, .012, .013), .5)]
    V, F, I = [], [], []; k = len(secs[0]); ns = len(secs)
    for sg in (1, -1):
        b = len(V); V += [(x, sg * y, z) for s in secs for x, y, z in s]
        for i in range(ns - 1):
            for j in range(k - 1):
                q = [b + i * k + j, b + i * k + j + 1, b + (i + 1) * k + j + 1, b + (i + 1) * k + j]; F.append(q[::-1] if sg > 0 else q); X = xs[i]; m = 0; s = own[j]
                zf = L['LF']
                if s == 2 and any(a > X > c for a, c in glass_side) and not any(abs(X - p) < .035 for p in pillars): m = 1
                elif s < 2 and any(a > X > c for a, c in glass_top): m = 1
                elif s >= 5: m = 2
                I.append(m)
        for t, fl in ((0, 0), (ns - 1, 1)):
            c = len(V); V += [(xs[t], 0, p[2]) for p in secs[t]]; base = b + t * k
            for j in range(k - 1): q = [base + j, base + j + 1, c + j + 1, c + j]; F.append(q if (sg > 0) != bool(fl) else q[::-1]); I.append(0 if own[j] < 5 else 2)
        c = len(V); V += [(s[-1][0], 0, s[-1][2]) for s in secs]
        for i in range(ns - 1): q = [b + i * k + k - 1, c + i, c + i + 1, b + (i + 1) * k + k - 1]; F.append(q[::-1] if sg > 0 else q); I.append(2)
    o = mesh_obj(name, V, F, M, I, smooth=None); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-4); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); cut = []
    for ax, w, ww in arches:
        for sg in (1, -1): c = lathe('c', [(0, sg * (w - ww)), (wr * 1.13, sg * (w - ww)), (wr * 1.13, sg * 2), (0, sg * 2)], 64, 'y', M[2], None); c.location = (ax, 0, wr + .01); bm = bmesh.new(); bm.from_mesh(c.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(c.data); bm.free(); cut.append(c); d = o.modifiers.new('b', 'BOOLEAN'); d.object = c; d.operation = 'DIFFERENCE'; d.solver = 'EXACT'; d.material_mode = 'TRANSFER'
    apply_all([o]); [bpy.data.objects.remove(c) for c in cut]; o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(35)); parts = [o]
    hl = simple('v_head', (.1, .1, .1), .2, 0, 1, (.85, .93, 1), 12); tl = simple('v_tail', (.1, 0, 0), .3, 0, 1, (1, .01, .005), 5)
    bpy.context.view_layer.update(); sm = simple('v_seam', (.004, .004, .004), .7); pl = simple('v_plate', (.62, .62, .60), .5)
    for (ax, mt, rows) in decals(dict(hl=hl, tl=tl, sm=sm, bk=M[2], pl=pl, gl=M[1], ch=simple('v_chrome', (.5, .5, .52), .2, 1))): parts.append(decal(o, rows, ax, mt, .016 if mt.name.startswith('V_cabglass') and ax == '+x' else .005))
    W = wr; tyre = [(.72 * W, -.10), (.86 * W, -.115), (.97 * W, -.10), (W, -.07), (W, .07), (.97 * W, .10), (.86 * W, .115), (.72 * W, .10)]; rub = simple('v_rubber', (.012, .012, .012), .8); rim = simple('v_rim', (.22, .22, .24), .3, .9)
    for ax, w, ww in arches:
        for sg in (1, -1):
            for q in range(2 if ww > .45 else 1):
                y = sg * (w - .125 - q * .30); t = lathe('t', tyre, 48, 'y', rub, 50); t.location = (ax, y, W); parts.append(t); d = lathe('d', [(.73 * W, sg * .095), (.70 * W, sg * .06), (.20 * W, sg * .085), (0, sg * .085)], 48, 'y', rim, 40); d.location = (ax, y, W); parts.append(d)
                for a in range(5): e = mesh_obj('s', [(.18 * W, sg * .10, -.05), (.72 * W, sg * .085, -.03), (.72 * W, sg * .085, .03), (.18 * W, sg * .10, .05)], [[0, 1, 2, 3]], [rub], smooth=None); e.location = (ax, y, W); e.rotation_euler.y = a * 2 * math.pi / 5; parts.append(e)
    bpy.context.view_layer.update(); return join(parts, name)

bpy.ops.wm.read_factory_settings(use_empty=True); TOP = {}
def sedan(name, paint, h=1.0, tail=0.0, metal=.3, L=1.0):
    x = [v * L for v in (2.35, 2.22, 1.9, 1.4, 1.0, .45, 0, -.5, -1.0, -1.5, -1.95, -2.24, -2.35)]
    tz = [.60, .72, .82, .92, .985, 1.25, 1.41, 1.45, 1.38 + tail, 1.24 + tail * 1.3, 1.10 + tail, 1.04 + tail * .4, .94]; s = lambda v: [a * h for a in v]
    d = lines(x, s(tz), s([.58, .70, .795, .895, .96, 1.19, 1.355, 1.40, 1.33 + tail, 1.19 + tail * 1.3, 1.07 + tail, 1.02 + tail * .4, .92]), s([.54, .65, .745, .83, .885, .915, .93, .945, .96, .98, .985, .965, .88]), s([.48, .57, .65, .715, .755, .78, .80, .82, .84, .86, .865, .85, .78]), [.27, .25, .24, .24, .24, .24, .24, .24, .24, .24, .25, .30, .36],
              [.52, .68, .765, .80, .785, .64, .57, .555, .565, .60, .655, .66, .62], [.62, .79, .865, .885, .88, .865, .86, .86, .86, .85, .81, .75, .68], [.66, .845, .92, .945, .95, .95, .95, .95, .95, .945, .92, .85, .75], [.67, .85, .925, .95, .95, .945, .94, .94, .945, .95, .925, .86, .77], [.66, .83, .90, .92, .915, .905, .90, .90, .905, .92, .90, .84, .76])
    def dec(m):
        q = []
        for sg in (1, -1):
            q += [('+x', m['hl'], grid(sg * .34, sg * .80, .585 * h, .615 * h, 22, 4, .02, .045)), ('-x', m['tl'], grid(sg * .20, sg * .80, (.86 + tail * .5) * h, (.90 + tail * .5) * h, 22, 4, .0, .012))]
            for pts in (line_((.98 * L, .36), (1.02 * L, .82 * h)), line_((-.30 * L, .33), (-.30 * L, .88 * h)), line_((-1.02 * L, .74), (-1.17 * L, .92 * h)), line_((-1.02 * L, .74), (-.98 * L, .36)), line_((.98 * L, .34), (-.98 * L, .34), 30)): q.append(('+y' if sg > 0 else '-y', m['sm'], seam(pts)))
            q += [('+y' if sg > 0 else '-y', m['ch'], grid(x * L, (x - .20) * L, .775 * h, .795 * h, 5, 2)) for x in (-.02, -.88)]
        q += [('+x', m['hl'], grid(-.34, .34, .588 * h, .598 * h, 16, 2)), ('+x', m['bk'], grid(-.60, .60, .30, .42, 20, 4)), ('+x', m['pl'], grid(-.26, .26, .435, .53, 6, 3)), ('-x', m['pl'], grid(-.26, .26, .52, .62, 6, 3)), ('-x', m['tl'], grid(-.2, .2, (.875 + tail * .5) * h, (.89 + tail * .5) * h, 10, 2))]; return q
    return vehicle(name, d, [(1.44 * L, .93, .26), (-1.44 * L, .93, .26)], .345, paint, [(1.02 * L, -1.52 * L)], [(.98 * L, -1.58 * L)], dec, pillars=(-.30, -1.15), metal=metal)
sedan('V_sedan_blue', (.012, .035, .20)); sedan('V_sedan_red', (.30, .006, .008), 1.10, .08); sedan('V_sedan_silver', (.42, .43, .45), 1.0, 0, .8); sedan('V_sedan_black', (.008, .008, .009), 1.02, .02, .2); sedan('V_cab_gold', (.62, .40, .10), .93, .05, .75, .94)
# angular pickup: a folded-steel silhouette
st = simple('V_steel', (.55, .56, .58), .30, 1); bk = simple('V_bk', (.012, .012, .013), .5); gl = simple('V_gl', (.008, .009, .012), .05, 0, 1); hl = simple('V_hl', (.1, .1, .1), .2, 0, 0, (.88, .95, 1), 12); tl = simple('V_tl', (.1, 0, 0), .3, 0, 0, (1, .01, .005), 5)
S = [(2.84, .92, .86), (2.80, 1.02, .90), (.35, 1.80, .62), (-2.80, 1.22, .90), (-2.84, 1.12, .92)]; V, F, I = [], [], []
low = [(2.84, .80, 1.0), (2.80, .82, 1.01), (.35, .95, 1.015), (-2.80, 1.0, 1.01), (-2.84, .98, 1.0)]
for sg in (1, -1):
    b = len(V)
    for (x, z, y), (x2, z2, y2) in zip(S, low): V += [(x, 0, z + .012), (x, sg * y, z), (x2, sg * y2, z2), (x2, sg * (y2 - .05), .48)]
    for i in range(4):
        for j in range(3): q = [b + 4 * i + j, b + 4 * i + j + 1, b + 4 * i + 5 + j, b + 4 * i + 4 + j]; F.append(q[::-1] if sg > 0 else q); I.append({0: 1 if i in (1,) else 0, 1: 0, 2: 0}[j])
    for i, fl in ((0, 0), (4, 1)): c = [b + 4 * i + j for j in range(4)]; e = len(V); V.append((S[i][0], 0, .48)); c.append(e); F.append(c if (sg > 0) != bool(fl) else c[::-1]); I.append(0)
o = mesh_obj('V_pickup', V, F, [st, gl], I, smooth=None); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); parts = [o]
for sg in (1, -1):
    w = mesh_obj('win', [(1.95, sg * .952, 1.03), (.40, sg * .690, 1.665), (-.95, sg * .790, 1.46), (-1.15, sg * .985, 1.045)], [[0, 1, 2, 3]], [gl], smooth=None); w.location.y = sg * .022; parts.append(w)
    for x in (1.83, -1.83):
        a = slab('arch', [(sg * .90, .42), (sg * 1.05, .42), (sg * 1.05, 1.02), (sg * .90, 1.02)], x + .56, x - .56, bk, .10); parts.append(a); W = .445; t = lathe('t', [(.6 * W, -.13), (.88 * W, -.15), (.98 * W, -.13), (W, -.09), (W, .09), (.98 * W, .13), (.88 * W, .15), (.6 * W, .13)], 48, 'y', simple('V_rub', (.012, .012, .012), .8), 50); t.location = (x, sg * .93, W); parts.append(t); d = lathe('d', [(.62 * W, sg * .12), (.3 * W, sg * .135), (0, sg * .135)], 7, 'y', bk, None); d.location = (x, sg * .93, W); parts.append(d)
parts += [slab('fl', [(-.95, .36), (.95, .36), (.95, .52), (-.95, .52)], 2.72, -2.72, bk, .03), slab('hb', [(-.88, .875), (.88, .875), (.88, .905), (-.88, .905)], 2.80, 2.86, hl, .004), slab('tb', [(-.90, 1.07), (.90, 1.07), (.90, 1.10), (-.90, 1.10)], -2.80, -2.86, tl, .004), slab('bump', [(-.97, .42), (.97, .42), (.95, .70), (-.95, .70)], 2.7, 2.90, bk, .04)]
bpy.context.view_layer.update(); join(parts, 'V_pickup')
# electric semi tractor: bullet nose, central windscreen, one long arc up to a tall fairing, bare frame with two drive axles behind
x = [3.55, 3.50, 3.32, 3.02, 2.66, 2.25, 1.80, 1.25, .60, -.10, -1.00]; tz = [1.20, 1.36, 1.62, 1.98, 2.44, 2.92, 3.34, 3.70, 3.91, 3.99, 4.00]; nn_ = len(x)
d = lines(x, tz, [t - v for t, v in zip(tz, (.05, .07, .09, .11, .12, .13, .13, .13, .13, .13, .13))], [1.08, 1.18, 1.34, 1.50, 1.63, 1.72, 1.80, 1.86, 1.90, 1.90, 1.90], [.92, 1.00, 1.08, 1.16, 1.22, 1.27, 1.30, 1.32, 1.33, 1.33, 1.33], [.52, .48, .46, .45, .45, .45, .45, .45, .45, .45, .45],
          [.62, .74, .85, .93, .99, 1.03, 1.06, 1.08, 1.09, 1.10, 1.10], [.80, .94, 1.04, 1.10, 1.14, 1.165, 1.18, 1.19, 1.20, 1.20, 1.20], [.90, 1.04, 1.13, 1.18, 1.21, 1.23, 1.24, 1.245, 1.25, 1.25, 1.25], [.93, 1.07, 1.155, 1.20, 1.225, 1.24, 1.25, 1.25, 1.25, 1.25, 1.25], [.91, 1.05, 1.14, 1.19, 1.215, 1.23, 1.24, 1.24, 1.24, 1.24, 1.24], crown=.03)
glz = simple('V_cabglass', (.010, .013, .017), .05, 0, 1); amb = simple('V_amb', (.2, .06, 0), .3, 0, 0, (1, .30, .02), 7)
def sdec(m):
    zs = np.linspace(1.98, 3.02, 44); xf = lambda z: float(np.interp(z, tz, x)); wy = lambda z: float(np.interp(z, [1.9, 3.1], [.985, .925]))
    ws = [[(-wy(z) + 2 * wy(z) * i / 69, z - .11 * (1 - (2 * i / 69 - 1) ** 2) * max(0, 1 - k / 22)) for i in range(70)] for k, z in enumerate(zs)]
    q = [('+x', glz, ws), ('+x', m['hl'], grid(-1.02, 1.02, 1.150, 1.192, 34, 3)), ('+x', m['bk'], grid(-1.14, 1.14, .50, .72, 30, 5)), ('+x', m['sm'], grid(-.60, .60, .80, .86, 20, 3)), ('-x', m['bk'], grid(-1.08, 1.08, .9, 3.8, 4, 4))]
    q += [('+x', m['sm'], seam([(a + (b - a) * t, 1.99 + (c - 1.99) * t) for t in np.linspace(0, 1, 12)], .022)) for a, b, c in ((-.55, .10, 2.06), (.62, -.02, 2.10))]
    for sg in (1, -1):
        a = '+y' if sg > 0 else '-y'; q += [('+x', amb, grid(sg * 1.03, sg * 1.12, 1.140, 1.20, 5, 3))]
        fr = [[(1.42 + (xf(z) - .34 - 1.42) * i / 15, z - .03 * i / 15) for i in range(16)] for z in np.linspace(2.12, 2.80, 10)]; q.append((a, glz, fr))
        for pts in (line_((1.36, .60), (1.36, 2.88), 26), line_((.45, .50), (.45, 3.86), 26)): q.append((a, m['sm'], seam(pts, .010)))
        q += [(a, m['sm'], grid(1.42, 1.58, 1.62, 1.65, 5, 3)), (a, m['bk'], grid(-.98, 1.35, .46, .66, 30, 3))]
    return q
WS = .52; semi = vehicle('V_semi', d, [(2.12, 1.22, .36)], WS, (.80, .80, .79), [], [], sdec, pillars=(), rough=.30, coat=.45); ex = [semi]
from mathutils import Vector as V_
for y in (-.86, -.11, 0, .11, .86): h, p_, n_, _ = semi.ray_cast(V_((9, y, 3.09)), V_((-1, 0, 0))); ex.append(slab('mk', [(y - .05, p_.z - .014), (y + .05, p_.z - .014), (y + .05, p_.z + .014), (y - .05, p_.z + .014)], p_.x + .02, p_.x - .05, amb, .004))
bkm = simple('V_frame', (.030, .031, .034), .45, .4); wht = simple('V_semi_trim', (.80, .80, .79), .30, 0, .45)
for sg in (1, -1):
    ex += [slab('mir', [(sg * 1.36, 2.02), (sg * 1.47, 2.02), (sg * 1.47, 2.60), (sg * 1.36, 2.60)][::sg], 2.62, 2.44, bk, .04), slab('arm', [(sg * 1.0, 2.02), (sg * 1.40, 2.02), (sg * 1.40, 2.08), (sg * 1.0, 2.08)][::sg], 2.58, 2.50, bk, .012), slab('rail', [(sg * .36, .78), (sg * .48, .78), (sg * .48, 1.02), (sg * .36, 1.02)][::sg], -.9, -3.95, bkm, .01)]
    ex += [slab('ext', [(sg * 1.17, .95), (sg * 1.25, .95), (sg * 1.20, 3.86), (sg * 1.12, 3.86)][::sg], -.98, -1.42, wht, .01), slab('tail', [(sg * .78, .80), (sg * 1.10, .80), (sg * 1.10, .88), (sg * .78, .88)][::sg], -3.94, -3.98, tl, .004)]
    for ax in (-1.95, -3.30):      # drive axles with covered discs and quarter fenders
        for k in range(2): y = sg * (1.10 - k * .33); t = lathe('t', [(.72 * WS, -.11), (.88 * WS, -.13), (.97 * WS, -.11), (WS, -.08), (WS, .08), (.97 * WS, .11), (.88 * WS, .13), (.72 * WS, .11)], 48, 'y', simple('V_rub', (.012, .012, .012), .8), 50); t.location = (ax, y, WS); ex.append(t)
        dd = lathe('d', [(.73 * WS, sg * .10), (.60 * WS, sg * .135), (.22 * WS, sg * .15), (0, sg * .15)], 48, 'y', simple('V_disc', (.30, .30, .32), .35, .8), 40); dd.location = (ax, sg * 1.10, WS); ex.append(dd)
        ex += [slab('fender', [(sg * .80, 1.10), (sg * 1.24, 1.10), (sg * 1.24, 1.135), (sg * .80, 1.135)][::sg], ax + .50, ax - .50, bk, .012)]
ex += [slab('fifth', [(-.46, 1.02), (.46, 1.02), (.46, 1.12), (-.46, 1.12)], -2.15, -3.05, bkm, .02), slab('deck', [(-.62, .98), (.62, .98), (.62, 1.03), (-.62, 1.03)], -1.0, -1.75, bkm, .01), slab('beam', [(-1.05, .66), (1.05, .66), (1.05, .92), (-1.05, .92)], -3.90, -3.96, bk, .02)] + [slab('axle', [(-1.0, WS - .09), (1.0, WS - .09), (1.0, WS + .09), (-1.0, WS + .09)], ax + .09, ax - .09, bkm, .03) for ax in (-1.95, -3.30)]
bpy.context.view_layer.update(); join(ex, 'V_semi')
for o in bpy.data.objects: print(o.name, len(o.data.polygons), [round(v, 2) for v in o.dimensions])
bpy.ops.wm.save_as_mainfile(filepath=ROOT + '/assets/vehicles.blend')
