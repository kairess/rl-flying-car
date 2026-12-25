"""Paint masks for the car body. Channels: R = glass, G = black trim, B = panel gap. Plus an RGB emission map."""
import skia, numpy as np, os
from PIL import Image
OUT = os.path.join(os.path.dirname(__file__), '..', 'assets', 'tex'); os.makedirs(OUT, exist_ok=True)
X0, X1, W = -2.1, 2.8, 8192          # metres covered along the car
S = W / (X1 - X0)

def canvas(h): s = skia.Surface(W, h); c = s.getCanvas(); c.clear(skia.ColorBLACK); return s, c
def fill(c, pts, f, soft=0):
    p = skia.Path(); p.moveTo(*f(*pts[0])); [p.lineTo(*f(*q)) for q in pts[1:]]; p.close()
    c.drawPath(p, skia.Paint(Color=skia.ColorWHITE, AntiAlias=True))
def smooth(pts, f, close=False):
    P = [f(*q) for q in pts]; p = skia.Path(); p.moveTo(*P[0]); n = len(P)
    for i in range(n - (0 if close else 1)):
        a, b, cc, d = P[(i - 1) % n if close or i else 0], P[i], P[(i + 1) % n], P[(i + 2) % n if close or i + 2 < n else n - 1]
        p.cubicTo(b[0] + (cc[0] - a[0]) / 6, b[1] + (cc[1] - a[1]) / 6, cc[0] - (d[0] - b[0]) / 6, cc[1] - (d[1] - b[1]) / 6, *cc)
    return p
def line(c, pts, f, mm=4.5, curve=False):
    p = smooth(pts, f) if curve else skia.Path()
    if not curve: p.moveTo(*f(*pts[0])); [p.lineTo(*f(*q)) for q in pts[1:]]
    c.drawPath(p, skia.Paint(Color=skia.ColorWHITE, AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=mm / 1000 * S, StrokeJoin=skia.Paint.kRound_Join, StrokeCap=skia.Paint.kRound_Cap))
def save(name, chans):
    a = np.stack([c.toarray()[..., 0] for c in chans], -1); Image.fromarray(a[..., :3]).save(f'{OUT}/{name}.png', compress_level=3)

# ---------------- side (x, height above ground)
H = 2048; f = lambda x, z: ((x - X0) * S, H - z * S)
gl, g = canvas(H); bl, b = canvas(H); gp, l = canvas(H); em, e = canvas(H)
DLO = [(1.50, .782), (1.24, .872), (1.00, .955), (.79, 1.008), (.636, 1.048), (.522, 1.066), (.336, 1.084), (.113, 1.086), (-.11, 1.076), (-.442, 1.042), (-.775, .985)]
LOW = [(-.735, .944), (-.60, .915), (-.30, .884), (0, .855), (.30, .831), (.55, .814), (.90, .800), (1.30, .782)]
p = smooth(DLO, f); [p.lineTo(*f(*q)) for q in LOW]; p.close()
white = skia.Paint(Color=skia.ColorWHITE, AntiAlias=True); g.drawPath(p, white)
b.drawPath(p, skia.Paint(Color=skia.ColorWHITE, AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=.011 * S, StrokeJoin=skia.Paint.kRound_Join))
for a_, w_ in [([(.60, 1.10), (1.08, .785)], 14), ([(.72, 1.08), (1.17, .785)], 9), ([(-.02, 1.12), (.12, .84)], 16), ([(-.15, 1.11), (-.02, .85)], 9)]: line(b, a_, f, w_)
sill = [(2.9, .272), (2.41, .268), (2.05, .258), (1.32, .246), (.80, .262), (.40, .280), (.016, .302), (-.35, .345), (-.75, .418), (-1.13, .55), (-1.55, .675), (-1.70, .735), (-1.85, .768), (-2.1, .768)]
q = smooth(sill, f); q.lineTo(0, H); q.lineTo(W, H); q.close(); b.drawPath(q, white)
line(l, [(.60, 1.10), (1.17, .657), (1.085, .24)], f, 4.5); line(l, [(-.085, 1.12), (-.045, .79), (.10, .285)], f, 4.5)
line(l, [(-1.48, .965), (-1.555, .885), (-1.66, .69)], f, 4); line(l, [(2.9, .1), (2.91, .1)], f, 3.0)
fill(b, [(1.185, .672), (1.185, .628), (1.33, .612), (1.44, .655), (1.36, .672)], f)      # camera / marker pod
fill(e, [(1.29, .652), (1.29, .630), (1.36, .628), (1.40, .650)], f)
fill(e, [(-1.60, .722), (-1.60, .706), (-1.76, .757), (-1.76, .768)], f)
for x in np.arange(-.6, 1.2, .3): line(l, [(x, .235 if x > .2 else .30), (x + .02, .12)], f, 2.5)
line(l, [(1.3, .150), (-.7, .150)], f, 5)
save('side', [gl, bl, gp]); Image.fromarray(em.toarray()[..., 0]).save(f'{OUT}/side_em.png')

# ---------------- top (x, y)
H = 4096; f = lambda x, y: ((x - X0) * S, H / 2 - y * S)
gl, g = canvas(H); bl, b = canvas(H); gp, l = canvas(H); em, e = canvas(H)
edge = [(1.300, .716), (1.00, .649), (.76, .594), (.538, .546), (.35, .522), (.15, .511), (-.208, .498), (-.50, .474), (-.88, .425)]
pts = [(1.790, 0), (1.788, .23), (1.775, .466), (1.587, .772)]
e_ = smooth(edge, f); p = skia.Path(); p.moveTo(*f(*pts[0])); [p.lineTo(*f(*q)) for q in pts[1:]]; p.lineTo(*f(*edge[0])); p.addPath(e_, skia.Path.kExtend_AddPathMode)
em_ = smooth([(x, -y) for x, y in edge[::-1]], f); [p.lineTo(*f(*q)) for q in [(-1.42, .262), (-1.42, -.262)]]; p.addPath(em_, skia.Path.kExtend_AddPathMode); [p.lineTo(*f(x, -y)) for x, y in pts[::-1]]; p.close()
g.drawPath(p, white); b.drawPath(p, skia.Paint(Color=skia.ColorWHITE, AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=.012 * S))
for x in (.60, -.27): line(l, [(x, -.62), (x + .03, 0), (x, .62)], f, 6, True)

for s in (1, -1):
    line(l, [(2.47, .603 * s), (2.30, .570 * s), (2.10, .532 * s), (1.90, .490 * s), (1.778, .468 * s)], f, 4.5, True)
    line(l, [(2.20, .553 * s), (2.255, .690 * s)], f, 3.5)
    fill(e, [(2.425, .609 * s), (2.235, .698 * s), (2.198, .563 * s)], f)   # headlamp lens
line(l, [(1.935, -.492), (1.95, 0), (1.935, .492)], f, 3.5, True); line(l, [(-1.50, -.98), (-1.50, .98)], f, 4)
save('top', [gl, bl, gp]); Image.fromarray(em.toarray()[..., 0]).save(f'{OUT}/top_em.png')

# ---------------- underbody (x, y): panels, rivets, fan openings
gl, g = canvas(H); bl, b = canvas(H); gp, l = canvas(H)
for x in (1.35, .75, .15, -.45): line(l, [(x, -.93), (x, .93)], f, 6)
for y in (-.62, 0, .62): line(l, [(1.35, y), (-.45, y)], f, 5)
for x in np.arange(-.45, 1.4, .1):
    for y in (-.90, -.62, 0, .62, .90): b.drawCircle(*f(x + .05, y), .006 * S, white)
for x in (1.35, .75, .15, -.45):
    for y in np.arange(-.88, .9, .11): b.drawCircle(*f(x - .025, y), .006 * S, white)
line(g, [(1.2, .30), (-.40, .30)], f, 26); line(g, [(1.2, -.30), (-.40, -.30)], f, 26)
save('under', [gl, bl, gp]); print('ok')
