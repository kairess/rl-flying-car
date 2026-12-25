"""Window interiors drawn with skia, slightly out of focus: assets/tex/rooms.png (4x4 rooms) and shops.png (2x4 shop fronts)"""
import skia, random, os, math
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); rnd = random.Random(7)
def P(c, a=1.0, blur=0, st=None, sh=None):
    p = skia.Paint(AntiAlias=True, Color=skia.Color4f(*[v / 255 for v in c], a))
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    if st: p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(st)
    if sh: p.setShader(sh)
    return p
def glow(c, x, y, r, col, a): c.drawCircle(x, y, r, P(col, 1, sh=skia.GradientShader.MakeRadial((x, y), r, [skia.Color4f(*[v / 255 for v in col], a), skia.Color4f(*[v / 255 for v in col], 0)])))
def mute():
    g = rnd.randint(60, 215); return [min(255, max(20, g + rnd.randint(-48, 48))) for _ in range(3)]
def person(c, x, y, h, col):
    c.drawCircle(x, y - h * .90, h * .075, P((70, 48, 38), 1, 1.5)); c.drawRoundRect(skia.Rect.MakeLTRB(x - h * .12, y - h * .81, x + h * .12, y - h * .40), h * .05, h * .05, P(col, 1, 1.5)); c.drawRect(skia.Rect.MakeLTRB(x - h * .085, y - h * .42, x + h * .085, y), P((25, 25, 32), 1, 1.5))
def room(c, w, h, k):
    warm = k % 4 != 3; wall = [(214, 160, 100), (226, 188, 140), (190, 130, 82), (150, 180, 205)][k % 4]; c.drawRect(skia.Rect.MakeWH(w, h), P([v * .62 for v in wall])); lx, ly = w * rnd.uniform(.25, .75), h * rnd.uniform(.05, .22); glow(c, lx, ly, w * .95, (255, 226, 178) if warm else (214, 234, 255), .95); c.drawRect(skia.Rect.MakeLTRB(0, h * .78, w, h), P([v * .35 for v in wall], .85, 6))
    c.drawRect(skia.Rect.MakeXYWH(w * rnd.uniform(.05, .3), h * .35, w * .22, h * .45), P((70, 45, 30), .8, 2)); c.drawRect(skia.Rect.MakeXYWH(w * rnd.uniform(.5, .7), h * .28, w * .2, h * .16), P([rnd.randint(40, 160) for _ in range(3)], .8, 2)); c.drawLine(lx, 0, lx, ly, P((40, 30, 25), 1, 1, 3)); c.drawCircle(lx, ly, w * .05, P((255, 248, 226), 1, 3))
    if k == 5: person(c, w * .6, h * 1.05, h * .72, (44, 40, 52))
    if k % 2 == 0:
        cc = [(236, 222, 196), (178, 60, 50), (96, 116, 96), (222, 222, 226)][k // 2 % 4]
        for s in (0, 1):
            cw = w * rnd.uniform(.14, .34)
            for j in range(7): x = (cw / 7 * j) if s == 0 else w - cw + cw / 7 * j; c.drawRect(skia.Rect.MakeXYWH(x, 0, cw / 7 + 1, h), P([v * (.62 + .26 * (j % 2)) for v in cc], .96, 2))
    elif k % 5 == 1:
        for j in range(18): c.drawRect(skia.Rect.MakeXYWH(0, j * h / 34, w, h / 60), P((235, 228, 210), .8, .6))
def shop(c, w, h, k):
    base = [(236, 214, 176), (222, 234, 240), (238, 200, 150), (210, 226, 214), (196, 206, 240), (240, 226, 206), (238, 190, 170), (226, 230, 236)][k]; c.drawRect(skia.Rect.MakeWH(w, h), P([v * .66 for v in base])); c.drawRect(skia.Rect.MakeLTRB(0, 0, w, h * .16), P([v * .82 for v in base], 1, 8)); c.drawRect(skia.Rect.MakeLTRB(0, h * .80, w, h), P([v * .40 for v in base], 1, 10))
    for i in range(6): x = (i + .5) * w / 6; glow(c, x, h * .09, w * .15, (255, 250, 236), .95); c.drawRoundRect(skia.Rect.MakeXYWH(x - w * .045, h * .07, w * .09, h * .02), 4, 4, P((255, 255, 250), 1, 2))
    kind = k % 4
    if kind == 0:      # shelves
        for i in range(5):
            x0 = w * (.03 + i * .195); wd = w * .165; top = h * rnd.uniform(.24, .34)
            for r in range(4):
                y = top + r * h * .125; c.drawRect(skia.Rect.MakeXYWH(x0, y + h * .10, wd, h * .012), P((92, 72, 54), 1, 1)); x = x0
                while x < x0 + wd - 8:
                    bw = rnd.uniform(9, 26); bh = h * rnd.uniform(.045, .092)
                    if rnd.random() < .88: c.drawRoundRect(skia.Rect.MakeXYWH(x, y + h * .10 - bh, bw, bh), 3, 3, P(mute(), .92, 1.2))
                    x += bw + 4
    elif kind == 1:    # rows of screens
        c.drawRect(skia.Rect.MakeWH(w, h), P((22, 24, 40), .90)); [c.drawRect(skia.Rect.MakeXYWH(0, h * z, w, h * .012), P(q, .9, 5)) for z, q in ((.12, (120, 90, 255)), (.33, (60, 190, 255)))]
        for r, y in enumerate((.46, .60, .78)):
            for i in range(9): x = w * (.04 + i * .108 + .03 * (r % 2)); sw = w * (.060 + .012 * r); col = [(90, 170, 255), (120, 255, 190), (255, 120, 190), (170, 150, 255)][(i * 3 + r) % 4]; glow(c, x + sw / 2, h * y, sw * 1.1, col, .30); c.drawRoundRect(skia.Rect.MakeXYWH(x, h * (y - .055), sw, h * .10), 4, 4, P([v * .85 for v in col], .95, 2)); c.drawRoundRect(skia.Rect.MakeXYWH(x + sw * .1, h * (y + .06), sw * .8, h * .16), 10, 10, P((34, 34, 42), .95, 3))
    elif kind == 2:    # tables under hanging lamps
        for i in range(7): x = w * (.07 + i * .143); glow(c, x, h * .36, w * .07, (255, 214, 150), .95); c.drawLine(x, 0, x, h * .30, P((50, 40, 34), 1, 1, 3)); c.drawRoundRect(skia.Rect.MakeXYWH(x - w * .018, h * .29, w * .036, h * .07), 6, 6, P((255, 238, 200), 1, 2)); c.drawRect(skia.Rect.MakeXYWH(x - w * .045, h * .72, w * .09, h * .025), P((112, 74, 46), 1, 2)); c.drawRect(skia.Rect.MakeXYWH(x - w * .004, h * .74, w * .008, h * .20), P((60, 44, 34), 1, 2)); [c.drawRoundRect(skia.Rect.MakeXYWH(x + d * w * .055 - w * .014, h * .66, w * .028, h * .28), 6, 6, P((74, 60, 52), 1, 3)) for d in (-1, 1)]
        c.drawRect(skia.Rect.MakeLTRB(w * .05, h * .44, w * .95, h * .50), P((140, 96, 62), .7, 5))
    else:              # reception with plants
        c.drawRoundRect(skia.Rect.MakeXYWH(w * .34, h * .60, w * .34, h * .34), 12, 12, P((214, 206, 196), 1, 3)); c.drawRect(skia.Rect.MakeXYWH(w * .34, h * .58, w * .34, h * .03), P((120, 88, 62), 1, 2)); c.drawRoundRect(skia.Rect.MakeXYWH(w * .42, h * .28, w * .18, h * .14), 8, 8, P(mute(), .7, 4))
        for x in (.10, .25, .78, .92):
            c.drawRoundRect(skia.Rect.MakeXYWH(w * x - w * .018, h * .80, w * .036, h * .14), 5, 5, P((150, 120, 96), 1, 2))
            for _ in range(16): a = rnd.uniform(-2.5, -.6); q = h * rnd.uniform(.12, .34); c.drawLine(w * x, h * .80, w * x + math.cos(a) * q, h * .80 + math.sin(a) * q, P((52, 104 + rnd.randint(-20, 30), 58), .95, 1, 9))
    if k in (2, 7): person(c, w * (.80 if k == 2 else .5), h * 1.02, h * .62, (44, 40, 52))
    glow(c, w * .5, h * .5, w * .6, (255, 240, 214), .12)
for name, f, C, N, W, H in (('rooms', room, 4, 16, 384, 384), ('shops', shop, 2, 8, 1536, 512)):
    s = skia.Surface(W * C, H * (N // C)); c = s.getCanvas()
    for k in range(N): c.save(); c.translate(k % C * W, k // C * H); c.clipRect(skia.Rect.MakeWH(W, H)); f(c, W, H, k); c.restore()
    s.makeImageSnapshot().save(f'{R}/assets/tex/{name}.png', skia.kPNG)
    from PIL import Image, ImageFilter
    im = Image.open(f'{R}/assets/tex/{name}.png').convert('RGB'); out = Image.new('RGB', im.size)     # behind glass and out of focus
    for k in range(N): b = (k % C * W, k // C * H, k % C * W + W, k // C * H + H); out.paste(im.crop(b).filter(ImageFilter.GaussianBlur(5.5 if name == 'shops' else 2.2)), b[:2])
    out.save(f'{R}/assets/tex/{name}.png')
