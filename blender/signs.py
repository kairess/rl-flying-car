"""Shop signs drawn with skia: assets/tex/signs.png (atlas) — a few reinforcement-learning jokes hidden in a Korean street"""
import skia, json, os
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); fm = skia.FontMgr()
def tf(w): return fm.matchFamilyStyle('Apple SD Gothic Neo', skia.FontStyle(w, skia.FontStyle.kNormal_Width, skia.FontStyle.kUpright_Slant))
S = [('질소 커피', '#0e6b5c', '#f4f1e6'), ('보상함수 한의원', '#f2efe6', '#1d6b3a'), ('512 PC방', '#141a52', '#7fe3ff'), ('경사하강 등산', '#c9401f', '#fff4d8'), ('정책망 부동산', '#ffd21c', '#1b1b1b'), ('에피소드 노래방', '#5a1477', '#ffd7f7'), ('과적합 양복점', '#1c2433', '#e9d7a8'), ('탐험 여행사', '#0a72c2', '#ffffff'),
     ('감가율 전당포', '#8a1420', '#ffe9b0'), ('시행착오 정비소', '#f07a13', '#161616'), ('할머니 국밥', '#fbf4e4', '#b3201b'), ('추락 외과', '#ffffff', '#0b59a8'), ('미용실 배치', '#f6b7c8', '#5a1030'), ('엡실론 분식', '#f7d74a', '#c0231a'), ('수렴 독서실', '#24452f', '#f3efdc'), ('편의점 24', '#0d8a4a', '#ffffff')]
W, H = 1024, 256; C, N = 2, len(S); sf = skia.Surface(W * C, H * (N // C)); c = sf.getCanvas()
for i, (t, bg, fg) in enumerate(S):
    x, y = (i % C) * W, (i // C) * H; c.save(); c.translate(x, y); c.clipRect(skia.Rect.MakeWH(W, H)); c.drawColor(skia.Color(*bytes.fromhex(bg[1:])))
    p = skia.Paint(AntiAlias=True, Color=skia.Color(*bytes.fromhex(fg[1:]))); f = skia.Font(tf(800 if i % 3 else 900), 150); w = f.measureText(t); f.setSize(min(150, 150 * (W - 110) / w)); w = f.measureText(t); m = f.getMetrics(); c.drawString(t, (W - w) / 2, H / 2 - (m.fAscent + m.fDescent) / 2, f, p)
    q = skia.Paint(AntiAlias=True, Color=skia.Color(*bytes.fromhex(fg[1:])), Style=skia.Paint.kStroke_Style, StrokeWidth=7); (c.drawRect(skia.Rect.MakeXYWH(14, 14, W - 28, H - 28), q) if i % 2 else None); c.restore()
sf.makeImageSnapshot().save(R + '/assets/tex/signs.png', skia.kPNG); json.dump([s[0] for s in S], open(R + '/assets/tex/signs.json', 'w'), ensure_ascii=False); print(N)
