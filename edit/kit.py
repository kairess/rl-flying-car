"""Drawing kit for the overlay pass (skia) and the grade (numpy/cv2). All coordinates are 1920 x 1080."""
import numpy as np, skia, cv2, math, json, os, re, glob, functools
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); FM = skia.FontMgr()
RED, ICE, WHITE, GOLD, GREEN = 0xFFFF4B3E, 0xFF9AD4FF, 0xFFFFFFFF, 0xFFFFC35A, 0xFF5BE3B0
@functools.lru_cache(None)
def face(fam, w): return FM.matchFamilyStyle(fam, skia.FontStyle(w, 5, skia.FontStyle.kUpright_Slant))
@functools.lru_cache(None)
def font(size, w=700, fam='Apple SD Gothic Neo'): f = skia.Font(face(fam, w), size); f.setSubpixel(True); f.setEdging(skia.Font.Edging.kAntiAlias); return f
def num(size): return font(size, 700, 'DIN Condensed')
def alpha(col, a): return (int(((col >> 24) & 255) * max(0, min(1, a))) << 24) | (col & 0xFFFFFF)
def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
def out3(x): x = min(1, max(0, x)); return 1 - (1 - x) ** 3
def window(t, a, b, i=.22, o=.22): return ease((t - a) / i) * ease((b - t) / o)
def lerp(a, b, k): return a + (b - a) * k
def paint(col=WHITE, a=1, stroke=0, blur=0, cap=True):
    p = skia.Paint(AntiAlias=True, Color=alpha(col, a))
    if stroke: p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(stroke); p.setStrokeCap(skia.Paint.kRound_Cap if cap else skia.Paint.kButt_Cap); p.setStrokeJoin(skia.Paint.kRound_Join)
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p
def width(s, f): return f.measureText(s)
def text(c, s, x, y, f, col=WHITE, a=1, align='l', shadow=1.0):
    if a <= .003 or not s: return 0
    w = f.measureText(s); x -= dict(l=0, c=w / 2, r=w)[align]
    if shadow: c.drawString(s, x, y + 2, f, paint(0xFF000000, .75 * a * shadow, blur=9)); c.drawString(s, x, y + 1, f, paint(0xFF000000, .8 * a * shadow, blur=2.2))
    c.drawString(s, x, y, f, paint(col, a)); return w
def runs(c, parts, x, y, a=1, align='l', shadow=1.0):
    """mixed fonts on one baseline: [(string, font, colour), ...]"""
    W = sum(f.measureText(s) for s, f, _ in parts); x -= dict(l=0, c=W / 2, r=W)[align]
    for s, f, k in parts: text(c, s, x, y, f, k, a, 'l', shadow); x += f.measureText(s)
    return W
def line(c, p, q, col=WHITE, a=1, w=3, shadow=True):
    if shadow: c.drawLine(p[0], p[1] + 1.5, q[0], q[1] + 1.5, paint(0xFF000000, .55 * a, w + 2, 3))
    c.drawLine(p[0], p[1], q[0], q[1], paint(col, a, w))
def rect(c, x, y, w, h, col, a=1, r=0): c.drawRoundRect(skia.Rect.MakeXYWH(x, y, w, h), r, r, paint(col, a))
def shade(c, x, y, w, h, a=.5, blur=60): c.drawRect(skia.Rect.MakeXYWH(x, y, w, h), paint(0xFF02040A, a, blur=blur))
def arrow(c, p, q, col=WHITE, a=1, w=4, head=16):
    """dimension line with a head at both ends"""
    line(c, p, q, col, a, w); d = np.subtract(q, p); d = d / (np.linalg.norm(d) + 1e-6); n = np.array([-d[1], d[0]])
    for e, s in ((p, 1), (q, -1)):
        for k in (1, -1): line(c, e, tuple(np.add(e, d * s * head + n * k * head * .6)), col, a, w)
def grade(im, bloom=1.0, seed=0, vig=.16, gain=1.0):
    """im: uint8/uint16 RGB -> float32 0..1 display values; bloom, halation, soft contrast, vignette, grain"""
    x = im.astype(np.float32) / (65535 if im.dtype == np.uint16 else 255); H, W = x.shape[:2]; k = W / 1920; l = x ** 2.2 * gain
    if bloom:
        hi = np.clip(l - .55, 0, None) * 1.6; s = cv2.resize(hi, (W // 4, H // 4), interpolation=cv2.INTER_AREA); b1 = cv2.GaussianBlur(s, (0, 0), max(.6, 3.2 * k)); b2 = cv2.GaussianBlur(s, (0, 0), 11 * k); b3 = cv2.GaussianBlur(s, (0, 0), 34 * k); g = b1 * .16 + b2 * np.array([.26, .19, .17], np.float32) + b3 * np.array([.26, .17, .17], np.float32); l = l + cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR) * bloom
    x = np.clip(l, 0, None) ** (1 / 2.2); x = np.where(x > .82, .82 + .18 * np.tanh((x - .82) / .18), x); x = x + .055 * np.sin(np.clip(x, 0, 1) * 2 * np.pi) * -1 * .55; x = x + np.array([-.002, .001, .006], np.float32) * (1 - x) ** 3; m = x.mean(-1, keepdims=True); x = m + (x - m) * 1.06
    v = _vig(H, W); x = x * (1 - vig * v)[..., None]; rng = np.random.default_rng(seed); n = rng.standard_normal((H, W), np.float32); n = cv2.GaussianBlur(n, (0, 0), .7 * max(.6, k)) * 1.9; return np.clip(x + (n * (.0021 + .0015 * (1 - np.clip(m[..., 0], 0, 1))))[..., None], 0, 1)
@functools.lru_cache(4)
def _vig(H, W): y, x = np.mgrid[0:H, 0:W].astype(np.float32); return np.clip(((x / W - .5) ** 2 * 1.1 + (y / H - .5) ** 2 * 1.5) / .55, 0, 1) ** 1.3
class Track:
    """tracking data of one rendered shot"""
    def __init__(s, path): z = np.load(path); s.z = {k: z[k] for k in z.files}
    def __contains__(s, k): return k in s.z
    def __getitem__(s, k): return s.z[k]
    def px(s, f, P):
        """world points -> 1920 x 1080 pixels + depth"""
        f = min(max(0, f), len(s.z['cam_p']) - 1); w, x, y, z = s.z['cam_q'][f]; R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]]); q = (np.atleast_2d(P) - s.z['cam_p'][f]) @ R; k = s.z['lens'][f] / 36 * 1920; d = np.maximum(-q[:, 2], 1e-3); return np.stack([960 + k * q[:, 0] / d, 540 - k * q[:, 1] / d, -q[:, 2]], 1)
