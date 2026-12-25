import skia, os, math, random
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); fm = skia.FontMgr(); tf = lambda w: fm.matchFamilyStyle('Apple SD Gothic Neo', skia.FontStyle(w, 5, skia.FontStyle.kUpright_Slant)); W, H = 1560, 660
s = skia.Surface(W, H); c = s.getCanvas(); c.drawPaint(skia.Paint(Shader=skia.GradientShader.MakeLinear([(0, 0), (W, H)], [0xFF2B0A5E, 0xFFB5123F]))); cx, cy = W / 2, H * .5
for i in range(36): a = i * math.pi / 18; p = skia.Path(); p.moveTo(cx, cy); p.lineTo(cx + 1400 * math.cos(a), cy + 1400 * math.sin(a)); p.lineTo(cx + 1400 * math.cos(a + .087), cy + 1400 * math.sin(a + .087)); p.close(); c.drawPath(p, skia.Paint(AntiAlias=True, Color=skia.Color(255, 255, 255, 16)))
def t(x, y, st, size, col, w=900, stroke=None): f = skia.Font(tf(w), size); x -= f.measureText(st) / 2; (c.drawString(st, x, y, f, skia.Paint(AntiAlias=True, Color=stroke, Style=skia.Paint.kStroke_Style, StrokeWidth=26, StrokeJoin=skia.Paint.kRound_Join)) if stroke else None); c.drawString(st, x, y, f, skia.Paint(AntiAlias=True, Color=col))
t(cx, 330, '구멍을 찾아라!', 210, 0xFFFFE14A, 900, 0xFF1A0633); t(cx, 480, '못 찾으면 수영', 104, 0xFFFFFFFF, 800)
for i in range(40):
    for x, y in ((20 + i * (W - 40) / 39, 20), (20 + i * (W - 40) / 39, H - 20)): c.drawCircle(x, y, 9, skia.Paint(AntiAlias=True, Color=0xFFFFF2B0 if i % 2 else 0xFFFF7A2E))
s.makeImageSnapshot().save(R + '/assets/tex/show.png', skia.kPNG)
