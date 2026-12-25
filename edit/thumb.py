"""thumb.py RAW.png -> out/thumbnail.png (1280x720, under 2 MB) and a tiny phone-size preview"""
import sys; sys.path[:0] = [__file__.rsplit('/', 1)[0]]
from kit import *
im = cv2.imread(sys.argv[1], cv2.IMREAD_UNCHANGED); im = cv2.cvtColor(im[..., :3], cv2.COLOR_BGR2RGB); im = grade(im, 1.0, seed=1, gain=1.12)
W, H = 1920, 1080; im = np.clip(cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA if im.shape[1] > W else cv2.INTER_CUBIC), 0, 1); a = np.ascontiguousarray(np.dstack([(im * 255 + .5).astype(np.uint8), np.full((H, W), 255, np.uint8)]))
s = skia.Surface.MakeRasterDirect(skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), a); c = s.getCanvas()
def big(t, x, y, size, col):
    f = font(size, 900); b = skia.TextBlob.MakeFromString(t, f); p = skia.Paint(AntiAlias=True, Color=0xFF05070B, Style=skia.Paint.kStroke_Style, StrokeWidth=size * .13, StrokeJoin=skia.Paint.kRound_Join); c.drawTextBlob(b, x + 5, y + 9, p); c.drawTextBlob(b, x, y, p); c.drawTextBlob(b, x, y, skia.Paint(AntiAlias=True, Color=col))
big('700만 번', 64, 262, 250, 0xFFFF4B3E); big('추락한 AI', 70, 486, 200, 0xFFFFFFFF); s.flushAndSubmit()
o = cv2.resize(a[..., 2::-1], (1280, 720), interpolation=cv2.INTER_AREA); cv2.imwrite(ROOT + '/out/thumbnail.png', o); cv2.imwrite(ROOT + '/out/still/thumb_small.png', cv2.resize(o, (320, 180), interpolation=cv2.INTER_AREA)); import os; print(os.path.getsize(ROOT + '/out/thumbnail.png') // 1024, 'KB')
