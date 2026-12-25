"""Overlay + grade + encode, one clip per shot.  comp.py QUALITY [shots...] [still=sec,sec] [raw=dir]  ->  out/QUALITY/clips/<shot>.mp4"""
import sys, subprocess, multiprocessing as mp; sys.path[:0] = [__file__.rsplit('/', 1)[0], __file__.rsplit('/', 2)[0] + '/audio']
from kit import *; from captions import chunks, nth; from script import L; from timeline import RATE
CUT = json.load(open(ROOT + '/edit/cut.json')); SH = {o['shot']: o for o in CUT}; WJ = json.load(open(ROOT + '/audio/lines/words.json')); FPS = 30
LOG = lambda n: [json.loads(x) for x in open(f'{ROOT}/data/{n}/log.jsonl')]
STAT = json.load(open(ROOT + '/edit/stats.json')); FL = lambda n: np.load(f'{ROOT}/data/fl/{n}.npz'); OV = {}
def ov(*names): return lambda f: [OV.__setitem__(n, f) for n in names] and f
def all_lines():
    """captions live on the film's clock, so a sentence survives the cuts it runs across"""
    A = []; seen = set()
    for o in CUT:
        for a, b, t, k in chunks(o, WJ, L, RATE):
            if (k, t) not in seen: seen.add((k, t)); A.append([o['t0'] + a, o['t0'] + b, t, k])
    A.sort()
    for p, q in zip(A, A[1:]): p[1] = min(p[1], q[0])
    return A
LINES = all_lines()
class X:
    """everything an overlay may ask about the current frame"""
    def __init__(s, o, tr): s.o, s.tr, s.dur, s.name = o, tr, o['dur'], o['shot']; s.n = round(o['dur'] * FPS); s.ch = LINES
    def w(s, k, i, end=False): v = next(q for q in s.o['vo'] if q[0] == k); return v[1] + WJ[k]['words'][nth(WJ[k]['words'], i)][2 if end else 1] / RATE
    def st(s, key='car'): z = s.tr[key]; return z[min(s.f, len(z) - 1)]
    def ft(s): return float(s.tr['time'][min(s.f, len(s.tr['time']) - 1)])
# ------------------------------------------------------------------ elements
BIG = {'d6': 1, 'i2': 1, 'h2b': 1}; OWN = {'e5', 'd2'}     # lines set large / covered by the generation read-out
HIDE = {('h1', '똑바로')}                                   # spelled out by the picture itself
def captions(c, x):
    T = x.o['t0'] + x.t
    for a, b, s, k in x.ch:
        if not a <= T < b or k in OWN or any(k == q and s.startswith(z) for q, z in HIDE): continue
        q = ease((T - a) / .10) * ease((b - T) / .08)
        if k in BIG: g = 1 + .05 * (1 - out3((T - a) / .25)); c.save(); c.translate(960, 850 if k == 'h2b' else 560); c.scale(g, g); text(c, s, 0, 0, font(118, 800), WHITE, q, 'c', 1.2); c.restore(); continue
        W = width(s, font(56, 800)); rect(c, 960 - W / 2 - 26, 926, W + 52, 78, 0xFF04060B, .42 * q, 14); text(c, s, 960, 984, font(56, 800), WHITE, q, 'c', 1.0)
def tag(c, s, x, y, size, col, q):
    """a measurement on its own dark label, centred on (x, y)"""
    f = font(size, 800); w = width(s, f); rect(c, x - w / 2 - 22, y - size * .62, w + 44, size * 1.24, 0xFF07090E, .86 * q, 14); text(c, s, x, y + size * .35, f, col, q, 'c', 0)
def plate(c, x, y, w, h, q, a=.60): rect(c, x, y, w, h, 0xFF05080E, a * q, 16)
TASK = dict(h2='호버링', h3='호버링', h4='호버링', h6='호버링', h7='호버링', h8='호버링', r3='벽 타기', r4='벽 타기', r5='벽 타기', o4a='킥플립', o4b='킥플립', o4c='킥플립', o5='킥플립', f2='킥플립', f3='킥플립', f4='킥플립', f5='킥플립', f6='킥플립', g3='건물 틈', g4='건물 틈', s2a='구멍 찾기', s2b='구멍 찾기', s2c='구멍 찾기', s4='구멍 찾기', p3='평행주차', p4='평행주차')
def chip(c, x, n, title, a=.2, b=3.2, sub='0세대부터 다시 훈련'):
    """task card: a new task always starts from an untrained network, which is why the counter falls back"""
    q = window(x.t, a, b, .3, .3); s = 1 - out3((x.t - a) / .5)
    if q <= 0: return
    W = max(width(title, font(78, 800)), width(n, font(32, 700)), width(sub or '', font(30, 600)) + 10) + 90; c.save(); c.translate(-26 * s, 0); plate(c, 72, 76, W, 218 if sub else 170, q); rect(c, 96, 100, 6, (168 if sub else 122) * out3((x.t - a) / .45), RED, q, 3); text(c, n, 124, 132, font(32, 700), RED, q, 'l', 0); text(c, title, 122, 214, font(78, 800), WHITE, q, 'l', 0); text(c, sub or '', 124, 266, font(30, 600), ICE, q, 'l', 0); c.restore()
def roll(x, g0, g1, a, sec): return int(round(lerp(g0, g1, ease((x.t - a) / sec))))      # one clock for a counter and its curve
def genread(c, x, g, a=.0, b=99, sub=None, roll=None, y=0):
    """task and generation number, top left. roll = (from, seconds): count up"""
    q = window(x.t, a, b, .18, .2)
    if q <= 0: return
    v = g if not roll else int(round(lerp(roll[0], g, out3((x.t - a) / roll[1])))); W = width(f'{v:,}', num(150)); Wm = max(width(f'{g:,}', num(150)), W); lab = TASK.get(x.name); plate(c, 72, 60 + y, max(Wm + 150, width(sub or '', font(42, 600)) + 60), (170 if not sub else 228) + (0 if lab else -8), q)
    if lab: text(c, lab, 96, 98 + y, font(30, 800), RED, q, 'l', 0)
    text(c, f'{v:,}', 94, 214 + y, num(150), WHITE, q, 'l', 0); text(c, '세대', 94 + W + 14, 212 + y, font(50, 800), WHITE, q, 'l', 0)
    if sub: text(c, sub, 96, 266 + y, font(42, 600), ICE, q, 'l', 0)
def dots(c, x, key='sw', a=.3, b=99, y=292, cols=32, done='착륙'):
    """one dot per car, coloured by its recorded state at this very moment"""
    q = window(x.t, a, b, .25, .2)
    if q <= 0: return
    st = x.st(key)[:, 28].round().astype(int); n = len(st); p = 11; r = 3.5; pts = {0: [], 1: [], 2: []}
    for i, s in enumerate(st): pts[int(s)].append(skia.Point(98 + (i % cols) * p, y + (i // cols) * p))
    plate(c, 72, y - 24, cols * p + 40, math.ceil(n / cols) * p + 88, q)
    for s, k in ((0, WHITE), (1, RED), (2, GREEN)):
        if pts[s]: P = paint(k, q * (.95 if s else .85), r * 2); c.drawPoints(skia.Canvas.PointMode.kPoints_PointMode, pts[s], P)
    yy = y + math.ceil(n / cols) * p + 34; dead, ok = len(pts[1]), len(pts[2]); parts = [('추락 ', font(32, 700), RED), (str(dead), num(46), RED)] + ([(f'   {done} ', font(32, 700), GREEN), (str(ok), num(46), GREEN)] if ok else []) + [(f'  / {n}', num(36), 0xFFB9C0CC)]; runs(c, parts, 94, yy + 4, q)
def crashes(c, x, v, a=.1, b=99):
    q = window(x.t, a, b, .2, .2); W = max(width(f'{int(v):,}', num(84)), 130) + 50; plate(c, 1850 - W, 76, W, 140, q); text(c, '누적 추락', 1826, 118, font(30, 700), 0xFFD5DAE4, q, 'r', 0); text(c, f'{int(v):,}', 1826, 196, num(84), RED, q, 'r', 0)
def base(run, g): return STAT['before'][run] + STAT['cum'][run][min(g, len(STAT['cum'][run])) - 1] * 512 if g > 0 else STAT['before'][run]
def live(x, run, g, key='sw', real=512): st = x.st(key)[:, 28]; return base(run, g - 1) + (st == 1).mean() * real
def tele(c, x, a=.2, b=99, key='car', fuel=True, top=False):
    """speed, height and nitrogen of the filmed car"""
    q = window(x.t, a, b, .25, .25)
    if q <= 0: return
    s = x.st(key); s = s if s.ndim == 1 else s[0]; f0, f1 = max(0, x.f - 2), min(len(x.tr[key]) - 1, x.f + 2); X0, y = 96, 164 if top else 856; plate(c, 72, y - 100, 400, 202 if fuel else 126, q); v = s[31] * 3.6; W = text(c, f'{v:.0f}', X0, y, num(104), WHITE, q); text(c, 'km/h', X0 + W + 10, y - 2, font(28, 700), 0xFFD5DAE4, q); W = 200; w2 = text(c, f'{max(0, s[2] - .42):.1f}', X0 + W, y, num(104), WHITE, q); text(c, 'm', X0 + W + w2 + 8, y - 2, font(28, 700), 0xFFD5DAE4, q)
    if fuel: k = float(np.clip(s[25] / 300, 0, 1)); rect(c, X0, y + 24, 320, 10, WHITE, .22 * q, 5); rect(c, X0, y + 24, 320 * k, 10, ICE if k > .2 else RED, q, 5); text(c, f'질소 {s[25]:.0f} kg', X0, y + 78, font(39, 700), ICE if k > .2 else RED, q)
def curve(c, x, run, g1, a=.2, b=99, dur=2.0, X0=1400, Y0=130, W=420, H=170, title='성공률', g0=0, m=None):
    q = window(x.t, a, b, .25, .25)
    if q <= 0: return
    S = np.array(STAT['succ'][run][g0:g1]); n = len(S); k = ease((x.t - a) / dur); m = min(n, m) if m else max(2, int(n * k)); plate(c, X0 - 30, Y0 - 66, W + 60, H + 144, q); text(c, title, X0, Y0 - 8, font(40, 700), 0xFFD5DAE4, q); line(c, (X0, Y0 + H + 14), (X0 + W, Y0 + H + 14), WHITE, .35 * q, 2, False)
    S = np.convolve(np.pad(S, 1, 'edge'), [.25, .5, .25], 'valid'); P = [(X0 + W * i / (n - 1), Y0 + 14 + H * (1 - S[i])) for i in range(m)]; p = skia.Path(); p.moveTo(*P[0]); [p.lineTo(*e) for e in P[1:]]; c.drawPath(p, paint(0xFF000000, .5 * q, 9, 4)); c.drawPath(p, paint(GREEN, q, 5)); c.drawCircle(*P[-1], 8, paint(WHITE, q)); text(c, f'{S[m - 1] * 100:.0f}%', X0 + W, Y0 - 4, num(64), GREEN, q, 'r'); text(c, f'{g0 + m:,}세대', X0 + W, Y0 + H + 58, font(38, 700), 0xFFD5DAE4, q, 'r')
def callout(c, x, P, head, sub=None, dx=120, dy=-90, a=0, b=99, col=ICE, al=None, size=44):
    """label tied to a point in the scene"""
    q = window(x.t, a, b, .2, .2); al = al or ('l' if dx >= 0 else 'r')
    if q <= 0: return
    p = x.tr.px(x.f, P)[0]; k = out3((x.t - a) / .35); W0 = max(width(head, font(size, 800)), width(sub, font(40, 600)) if sub else 0) + 24; ex = p[0] + dx; ex = min(1856 - W0, max(64, ex)) if al == 'l' else max(64 + W0, min(1856, ex)); e = (lerp(p[0], ex, k), p[1] + dy * k); c.drawCircle(p[0], p[1], 7, paint(col, q)); c.drawCircle(p[0], p[1], 15, paint(col, .6 * q, 2.5)); line(c, (p[0], p[1]), e, col, q, 3); s = 1 if al == 'l' else -1; ww = max(width(head, font(size, 800)), width(sub, font(40, 600)) if sub else 0) * k; line(c, e, (e[0] + s * (ww + 14), e[1]), col, q, 3); q2 = q * ease((x.t - a - .15) / .2); text(c, head, e[0] + s * 10, e[1] - 14, font(size, 800), WHITE, q2, al); text(c, sub or '', e[0] + s * 10, e[1] + 48, font(40, 600), col, q2, al)
def note(c, x, s, a=.1, b=99): q = window(x.t, a, b, .3, .3); W = width(s, font(34, 700)); plate(c, 1850 - W - 24, 1010, W + 48, 54, q, .5); text(c, s, 1850, 1048, font(34, 700), 0xFFE7EAF0, q, 'r', 0)
# ------------------------------------------------------------------ shots
@ov('ttl')
def _(c, x):
    q = window(x.t, .12, 2.95, .25, .2); shade(c, 360, 380, 1200, 300, .50 * q, 90); g = 1.06 - .06 * out3(x.t / 1.2) ; c.save(); c.translate(960, 540); c.scale(g, g); text(c, '하늘을 나는 자동차를', 0, -34, font(104, 800), WHITE, q, 'c', 1.2); q2 = window(x.t, .55, 2.95, .25, .2); text(c, 'AI에게 맡겨봤다', 0, 104, font(134, 800), WHITE, q2, 'c', 1.2); c.restore()
@ov('o2')
def _(c, x): genread(c, x, 1, .05)
@ov('o4a', 'o4b', 'o4c')
def _(c, x): genread(c, x, dict(o4a=3, o4b=20, o4c=25)[x.name], -.3, 99)
@ov('o5')
def _(c, x): genread(c, x, STAT['gens']['flip'], .0, 3.2, '훈련 누적', roll=(25, .9))
def _(c, x): genread(c, x, STAT['gens']['flip'], .55, 3.2, '킥플립 훈련 누적', roll=(4000, .5))
@ov('c1', 'c2a', 'c2b')
def _(c, x): note(c, x, '시뮬레이션 재현 · 테슬라와 무관한 개인 제작', -.5 if x.name != 'c1' else .3)
def _(c, x): note(c, x, '시뮬레이션 재현 · 테슬라와 무관한 개인 제작', 0 if x.name != 'c1' else .3)
@ov('c4')
def _(c, x):
    callout(c, x, (-.55, -.12, .82), '압축 질소 300 kg', '탱크 600 L · 약 700기압', 60, -190, x.w('b4', '압축'))
NZ = dict(r=[(-1.95, y, 1.555) for y in (.37, .125, -.125, -.37)], b=[(1.215, .80, 1.1), (1.215, -.80, 1.1), (-1.6, .80, 1.12), (-1.6, -.80, 1.12)], f=[(2.13, .95, 1.42), (2.13, -.95, 1.42)])
@ov('c5')
def _(c, x):
    F = x.tr['fire']
    for k, (a, b), P, n, s, d in (('r', F[0], (-1.95, -.25, 1.56), '뒤 4개', '합쳐서 8톤 힘으로 밀기', (60, -250)), ('b', F[1], (-1.6, -.80, 1.10), '바닥 4개', '하나에 1.2톤씩 들기 (추정)', (120, 150)), ('f', F[2], (2.13, -.95, 1.42), '앞 옆구리 2개', '방향 틀기 (추정)', (40, -230))):
        callout(c, x, P, n, s, d[0], d[1], a - .05, b + .35 if k != 'f' else 99, ICE)
@ov('c6')
def _(c, x):
    s = x.st(); fu = float(s[25]); R = FL('fuel')['rec'][:, 0, 25]; hz = 240; empty = float(np.argmax(R < 1.0)) / hz if (R < 1).any() else 9; left = max(0, empty - x.ft()); k = np.clip(fu / 300, 0, 1); a = .15; tm = x.tr['time']; rate = (tm[min(len(tm) - 1, x.f + 2)] - tm[max(0, x.f - 2)]) * 30 / 4; k = min(1, left / 8); qq = ease((rate - 1.35) / .3) * window(x.t, a, 99, .3, .2); plate(c, 1388, 62, 170, 96, qq); text(c, '2배속', 1473, 126, font(48, 800), GOLD, qq, 'c', 0); q = window(x.t, a, 99, .3, .2); X0, Y0, W = 610, 120, 700; col = ICE if left > 2 else RED; plate(c, X0 - 34, Y0 - 58, W + 68, 134, q); text(c, '남은 질소', X0, Y0, font(32, 700), 0xFFD5DAE4, q); text(c, f'{left:.1f}초', X0 + W, Y0 + 4, num(76) if False else font(64, 800), col, q, 'r'); rect(c, X0, Y0 + 26, W, 26, WHITE, .18 * q, 13); rect(c, X0, Y0 + 26, max(4, W * k), 26, col, q, 13)
@ov('c7', 'c7b')
def _(c, x):
    if x.name == 'c7': s = x.st(); P = s[:3] + rotv(s[3:7], (1.215, .80, -.37)); callout(c, x, P, '노즐 1개, 최대 출력', None, 120, 130, x.dur - 3.05, x.dur - 1.1, ICE)
def rotv(q, v): w, a = q[0], np.asarray(q[1:4]); v = np.asarray(v, float); t = 2 * np.cross(a, v); return v + w * t + np.cross(a, t)
def quat_apply(q, v): w, x, y, z = q; u = np.array([x, y, z]); v = np.asarray(v, float); return v + 2 * np.cross(u, np.cross(u, v) + w * v)
def carplan(c, X, Y, S, q):
    """the car from above, nose up; S = pixels per metre"""
    half = [(2.52, .0), (2.50, .42), (2.36, .70), (1.9, .92), (1.2, .985), (.2, .95), (-.9, .985), (-1.5, .97), (-1.92, .86), (-1.95, 0)]; P = skia.Path(); pts = [(X - y * S, Y - x_ * S) for x_, y in half] + [(X + y * S, Y - x_ * S) for x_, y in half[::-1]]; P.moveTo(*pts[0]); [P.lineTo(*e) for e in pts[1:]]; P.close(); pe = paint(0xFF1A2331, q); c.drawPath(P, pe); pp = paint(WHITE, .85 * q, 4); pp.setPathEffect(skia.CornerPathEffect.Make(18)); c.drawPath(P, pp); g = [(1.72, .55), (1.0, .72), (-.4, .62), (-1.2, .50), (-1.2, -.50), (-.4, -.62), (1.0, -.72), (1.72, -.55)]; G = skia.Path(); G.moveTo(X - g[0][1] * S, Y - g[0][0] * S); [G.lineTo(X - y * S, Y - x_ * S) for x_, y in g[1:]]; G.close(); c.drawPath(G, paint(0xFF0A0E15, q)); c.drawPath(G, paint(WHITE, .35 * q, 2.5))
@ov('n1')
def _(c, x):
    """see - think - act, all of it read from the same recorded flight"""
    s = x.st(); f0, f1 = max(0, x.f - 3), min(len(x.tr['car']) - 1, len(x.tr['time']) - 1, x.f + 3); vel = (x.tr['car'][f1][:3] - x.tr['car'][f0][:3]) / max(1e-3, float(x.tr['time'][f1] - x.tr['time'][f0])); w, qx, qy, qz = s[3:7]; tilt = math.degrees(math.acos(min(1, 1 - 2 * (qx * qx + qy * qy)))); q = window(x.t, .35, 99, .3, .25); X0, W_ = 1130, 720; plate(c, X0, 76, W_, 838, q, .72)
    A, B, C_ = x.w('c1', 3) - .1, x.w('c2', 0) - .15, x.w('c2', '이거') - .12; T_ = x.w('c2', '노즐') + .30; beat = 0 if x.t < C_ else (1 if x.t < T_ else 2)
    for k, n in enumerate(('본다', '생각한다', '움직인다')): on = ease((x.t - (A, C_, T_)[k]) / .2) * (1 if beat == k else .0); xx = X0 + 24 + k * 226; rect(c, xx, 98, 214, 62, RED, q * on, 12); rect(c, xx, 98, 214, 62, WHITE, q * .10 * (1 - on), 12); text(c, f'{k + 1}  {n}', xx + 107, 142, font(36, 800), WHITE, q * (.45 + .55 * on), 'c', 0)
    # 1a: the sixty numbers themselves, live
    qa = q * window(x.t, A, B, .2, .2)
    if qa > .003:
        Z = FL('fuel_net')['obs']; o = Z[min(len(Z) - 1, int(x.ft() * 30))][:60]
        for i, v in enumerate(o): r, k = divmod(i, 6); qi = qa * ease((x.t - A - .012 * i) / .12); text(c, f'{np.clip(v, -9.99, 9.99):+.2f}', X0 + 124 + k * 112, 338 + r * 56, font(32, 600, 'Menlo'), ICE if abs(v) > .02 else 0xFF6F7C8E, qi, 'r', 0)
        runs(c, [('숫자 ', font(44, 800), WHITE), ('60', num(92), GOLD), ('개  ·  1초에 ', font(44, 800), WHITE), ('30', num(92), GOLD), ('번', font(44, 800), WHITE)], X0 + W_ / 2, 256, qa, 'c', 0)
    # 1b: the four that matter most
    qb = q * window(x.t, B, C_, .15, .2); cw, ch = 330, 330
    for k, (n, val, un, col) in enumerate((('위치', f'{s[2] - .42:.1f}', 'm', 0xFF9AD4FF), ('속도', f'{np.linalg.norm(vel):.1f}', 'm/s', 0xFF5BE3B0), ('기울기', f'{tilt:.1f}', '°', 0xFFC3B4FF), ('남은 연료', f'{s[25]:.0f}', 'kg', 0xFFFFC35A))):
        t0 = x.w('c2', k) - .12; qk = qb * ease((x.t - t0) / .14); g = 1 + .10 * (1 - out3((x.t - t0) / .25)); cx, cy = X0 + 24 + cw / 2 + (k % 2) * (cw + 12), 192 + ch / 2 + (k // 2) * (ch + 12)
        if qk <= .003: continue
        c.save(); c.translate(cx, cy); c.scale(g, g); rect(c, -cw / 2, -ch / 2, cw, ch, 0xFF16202E, qk, 18); I = paint(col, qk, 9); iy = -62
        if k == 0: h = min(1, (s[2] - .42) / 12); c.drawLine(-60, iy + 62, 60, iy + 62, paint(WHITE, .5 * qk, 6)); c.drawLine(0, iy + 54, 0, iy + 54 - 112 * h, I); y_ = iy + 54 - 112 * h; c.drawLine(0, y_, -20, y_ + 22, I); c.drawLine(0, y_, 20, y_ + 22, I)
        if k == 1: c.drawArc(skia.Rect.MakeXYWH(-72, iy - 62, 144, 144), 180, 180, False, paint(WHITE, .25 * qk, 12)); c.drawArc(skia.Rect.MakeXYWH(-72, iy - 62, 144, 144), 180, 180 * min(1, np.linalg.norm(vel) / 6), False, paint(col, qk, 12)); a_ = math.pi * (1 - min(1, np.linalg.norm(vel) / 6)); c.drawLine(0, iy + 10, 52 * math.cos(a_), iy + 10 - 52 * math.sin(a_), I)
        if k == 2: c.drawLine(-74, iy + 10, 74, iy + 10, paint(WHITE, .25 * qk, 6)); c.save(); c.translate(0, iy + 10); c.rotate(-math.degrees(math.asin(max(-1, min(1, 2 * (w * qy - qz * qx)))))); c.drawLine(-74, 0, 74, 0, I); rect(c, -34, -26, 68, 22, col, qk, 8); c.restore()
        if k == 3: fr = float(np.clip(s[25] / 300, 0, 1)); c.drawRoundRect(skia.Rect.MakeXYWH(-34, iy - 56, 68, 122), 22, 22, paint(WHITE, .5 * qk, 6)); rect(c, -24, iy - 46 + 102 * (1 - fr), 48, 102 * fr, col, qk, 12)
        text(c, n, 0, 58, font(38, 700), 0xFFD5DAE4, qk, 'c', 0); wv = width(val, num(92)) + 8 + width(un, font(34, 700)); text(c, val, -wv / 2, 138, num(92), col, qk, 'l', 0); text(c, un, -wv / 2 + width(val, num(92)) + 8, 136, font(34, 700), col, qk, 'l', 0); c.restore()
    # 2: a flash through the network
    qn = q * window(x.t, C_, T_ + .1, .15, .2)
    if qn > .003:
        N = FL('fuel_net'); k = min(len(N['obs']) - 1, int(x.ft() * 30)); xs = [X0 + 90, X0 + 270, X0 + 450, X0 + 630]; L_ = [np.abs(N['obs'][k][:60:6]), np.abs(N['h1'][k][::20][:12]), np.abs(N['h2'][k][::20][:12]), np.abs(N['act'][k][:10])]; Y = [np.linspace(240, 850, len(l)) for l in L_]; u = (x.t - C_) / (T_ - C_) * 3.6
        for a in range(3):
            va = np.clip(L_[a] / (L_[a].max() + 1e-6), 0, 1); ga = ease(u - a)
            for i in range(len(Y[a])):
                for j in range(len(Y[a + 1])): c.drawLine(xs[a], Y[a][i], lerp(xs[a], xs[a + 1], ga), lerp(Y[a][i], Y[a + 1][j], ga), paint(ICE, qn * (.05 + .30 * va[i] ** 2) * (ga > 0), 1.2 + 1.6 * va[i]))
        for a in range(4): va = np.clip(L_[a] / (L_[a].max() + 1e-6), 0, 1); on = ease(u - a + .9); [c.drawCircle(xs[a], yy, 13, paint(0xFF0B1420, qn)) or c.drawCircle(xs[a], yy, 11, paint((WHITE, ICE, ICE, GOLD)[a], qn * (.15 + .85 * v * on))) for yy, v in zip(Y[a], va)]
    # 3: ten valves
    qc = q * ease((x.t - T_) / .25)
    if qc > .003:
        th = np.clip(x.tr['car'][max(0, x.f - 5):x.f + 6, 7:17], 0, 1).mean(0); cx, cy, S_ = X0 + W_ / 2, 516, 112; carplan(c, cx, cy, S_, qc)
        for i, (px, py) in enumerate(((-1.95, .37), (-1.95, .125), (-1.95, -.125), (-1.95, -.37), (1.215, .80), (1.215, -.80), (-1.60, .80), (-1.60, -.80), (2.0, .92), (2.0, -.92))):
            qi = qc * ease((x.t - T_ - .06 * i) / .12); X, Y = cx - py * S_, cy - px * S_; v = float(th[i])
            if i < 4: c.drawLine(X, Y + 8, X, Y + 14 + 96 * v, paint(ICE, qi * .9, 13)); c.drawCircle(X, Y + 4, 9, paint(GOLD, qi))
            elif i < 8: c.drawCircle(X, Y, 15 + 32 * v, paint(ICE, qi * (.30 + .5 * v))); c.drawCircle(X, Y, 14, paint(GOLD, qi)); text(c, f'{100 * v:.0f}%', X + (-62 if py > 0 else 62), Y + 14, font(42, 800), WHITE, qi, 'r' if py > 0 else 'l', 0)
            else: d = -1 if py > 0 else 1; c.drawLine(X + 8 * d, Y, X + d * (16 + 90 * v), Y, paint(ICE, qi * .9, 13)); c.drawCircle(X, Y, 9, paint(GOLD, qi))
        runs(c, [('노즐 ', font(44, 800), WHITE), ('10', num(80), GOLD), ('개의 밸브', font(44, 800), WHITE)], cx, 220, qc, 'c', 0)
@ov('n2')
def _(c, x):
    z = FL('n2'); rew, hz = z['rew'], 30; car = int(z['car']); T = x.ft(); tot = 0; ev = []; r = rew[:, car] * 100; W = 7
    for i in range(0, len(r), W):
        v = r[i:i + W].sum(); te = (i + W) / hz
        if abs(v) >= 1: ev.append((te, v))
    s = x.st(); p = x.tr.px(x.f, s[:3] + np.array([0, 0, 1.4]))[0]
    boomt = next((te for te, v in ev if v < -60), 99); hit = [e for e in ev if boomt <= e[0] < boomt + 1.2 and e[1] < 0]; ev = [e for e in ev if e not in hit] + ([(boomt, sum(v for _, v in hit))] if hit else [])
    for i, (te, v) in enumerate(ev):
        d = (T - te) / x.slow
        if d < 0: continue
        tot += v; big = v < -60
        if T >= boomt and not big: continue
        if d < (2.4 if big else 1.0): q = window(d, 0, 2.4 if big else 1.0, .08, .4); text(c, f'{v:+.0f}', p[0] + (0 if big else (-70, 60, -10, 90)[i % 4]), p[1] - 40 - 110 * out3(d / 1.0), font(120 if big else 58, 800), GREEN if v > 0 else RED, q, 'c')
    q = window(x.t, .3, 99, .25, .2); plate(c, 1590, 72, 260, 156, q); text(c, '점수', 1826, 118, font(30, 700), 0xFFD5DAE4, q, 'r', 0); text(c, f'{tot:+.0f}', 1826, 206, num(104), GREEN if tot >= 0 else RED, q, 'r', 0)
@ov('n3')
def _(c, x):
    P = x.tr['pop']; k = int((P <= x.t).sum()); n = 512 if k >= 512 else 2 ** int(math.floor(math.log2(max(1, k)) + 1e-9)); q = window(x.t, .3, 99, .25, .2); b = x.w('c5', '일') - .05; q2 = window(x.t, b, 99, .15, .2); W = width(f'{n}', num(150)); plate(c, 72, 66, W + 110 + (330 * q2), 170, q); text(c, f'{n}', 94, 206, num(150), WHITE, q, 'l', 0); text(c, '대', 94 + W + 14, 204, font(50, 800), WHITE, q, 'l', 0); text(c, '= 1세대', 94 + W + 80, 204, font(76, 800), ICE, q2, 'l', 0)
@ov('h1')
def _(c, x):
    chip(c, x, '과제 1', '호버링', .15, 2.9, '0세대부터 훈련'); P = x.tr['one'] + np.array([0, 0, 0]); a = x.w('d1', '사') - .1; q = window(x.t, a, 99, .25, .2); k = out3((x.t - a) / .6); base_, top = x.tr.px(x.f, P + np.array([0, 0, -.42]))[0], x.tr.px(x.f, P + np.array([0, 0, 4 - .42]))[0]
    if q > 0:
        R = np.array([[2.9 * math.cos(t), 2.0 * math.sin(t), 4 - .42] for t in np.linspace(0, 2 * math.pi, 72)]); pr = x.tr.px(x.f, P + R); m = max(2, int(72 * k)); path = skia.Path(); path.moveTo(*pr[0, :2]); [path.lineTo(*e[:2]) for e in pr[1:m]]; c.drawPath(path, paint(GREEN, .35 * q, 16, 10)); c.drawPath(path, paint(GREEN, q, 5)); e = lerp(np.array(base_[:2]), np.array(top[:2]), k); X_ = -230; line(c, (base_[0] + X_, base_[1]), (e[0] + X_, e[1]), GREEN, q, 4); [line(c, (p[0] + X_ - 16, p[1]), (p[0] + X_ + 16, p[1]), GREEN, q, 4) for p in (base_, e)]; text(c, f'{4 * k:.0f} m', base_[0] + X_ - 30, (base_[1] + top[1]) / 2 + 16, font(52, 800), GREEN, q, 'r')
        b = x.w('d1', '이') - .1; q2 = window(x.t, b, 99, .2, .2); text(c, f'{min(2, max(0, (x.t - b) * 1.4)):.1f}초 유지', top[0], top[1] - 128, font(52, 800), WHITE, q2, 'c')
@ov('h2')
def _(c, x): genread(c, x, 1, .1); dots(c, x, a=.6); crashes(c, x, live(x, 'v5_hover', 1), .6)
@ov('h3')
def _(c, x): genread(c, x, 25, .05, roll=(1, .45)); dots(c, x, a=.3); crashes(c, x, live(x, 'v5_hover', 25), .05)
@ov('h4')
def _(c, x):
    genread(c, x, STAT['gens']['lazy'], .1, 2.9); a = x.w('d7', 1) - .05; q = window(x.t, a, 99, .06, .2)
    if q > 0:        # the stamp
        g = 1 + .9 * (1 - out3((x.t - a) / .16)); c.save(); c.translate(960, 330); c.rotate(-5); c.scale(g, g); rect(c, -330, -132, 660, 250, 0xFF05080E, .74 * q, 18); c.drawRoundRect(skia.Rect.MakeXYWH(-330, -132, 660, 250), 18, 18, paint(RED, q, 9)); text(c, '비행 중', 0, -60, font(48, 800), RED, q, 'c', 0); runs(c, [('0', num(190), RED), (' / 512', num(130), WHITE)], 0, 92, q, 'c', 0); c.restore()
def _(c, x): genread(c, x, STAT['gens']['lazy'], .1, x.dur - 3.2); a = x.w('d7', 0); dots(c, x, a=a, done='착륙', y=130)
@ov('h5')
def _(c, x):
    a = x.w('d8', 0) + .3; q = window(x.t, a, 99, .2, .2); g = 1.05 - .05 * out3((x.t - a) / .3)
    b = x.w('d8', 9 if len(WJ['d8']['words']) > 9 else -1) - .05; hh = 210 + 120 * out3((x.t - b + .08) / .22)
    if q > 0: c.save(); c.translate(960, 470); c.scale(g, g); rect(c, -520, -190, 1040, hh, 0xFF0A0F18, .86 * q, 22); c.drawRoundRect(skia.Rect.MakeXYWH(-520, -190, 1040, hh), 22, 22, paint(RED, q, 4)); text(c, '규칙 추가', 0, -112, font(40, 800), RED, q, 'c', 0); text(c, '바퀴 세 개가 땅에 닿아 있으면', 0, -22, font(60, 800), WHITE, q, 'c', 0); q2 = window(x.t, b, 99, .1, .2); text(c, '벌점', 0, 92, font(96, 800), RED, q * q2, 'c', 0); c.restore()
@ov('h6')
def _(c, x):
    genread(c, x, STAT['gens']['wheelie'], .1, 3.0); a = x.w('d10', 0) + .1; s = x.st('sw'); P = s[:, :3]; pr = x.tr.px(x.f, P); d = np.where((pr[:, 2] > 8) & (abs(pr[:, 0] - 960) < 520) & (pr[:, 1] > 250) & (pr[:, 1] < 900), pr[:, 2], 1e9); i = getattr(x, 'pick', None)
    if x.t >= a:
        if i is None: i = x.pick = int(np.argmin(d))
        q = window(x.t, a, a + 2.4, .2, .2); cam = x.tr['cam_p'][min(x.f, len(x.tr['cam_p']) - 1)]; hub = lambda wx, sg, dz=0: s[i, :3] + rotv(s[i, 3:7], (wx, sg * .95, -.105 + dz)); sg = min((1, -1), key=lambda k: np.linalg.norm(hub(0, k) - cam))
        for wx, col, lab, dy in ((1.695, GREEN, '앞바퀴 들기', -1), (-1.13, RED, '뒷바퀴는 땅', 1)):      # one ring per axle, on the wheel that faces us
            p = x.tr.px(x.f, hub(wx, sg))[0]; r = np.linalg.norm(x.tr.px(x.f, hub(wx, sg, .40))[0][:2] - p[:2]); g = 1.25 - .25 * out3((x.t - a) / .3); c.drawCircle(p[0], p[1], r * g, paint(0xFF000000, .5 * q, 10, 4)); c.drawCircle(p[0], p[1], r * g, paint(col, q, 6)); text(c, lab, p[0], p[1] + (r + 56 if dy > 0 else -r - 26), font(44, 800), col, q, 'c')
@ov('h7')
def _(c, x): genread(c, x, 50, .1, roll=(1, .6)); dots(c, x, a=.3); note(c, x, '규칙이 바뀌어 0세대부터 다시 훈련', .2)
@ov('h8')
def _(c, x): g = roll(x, 50, 75, .4, 2.0); genread(c, x, g, .1); dots(c, x, a=.3); curve(c, x, 'v5_hover', 75, .3, m=g)
@ov('r1')
def _(c, x): chip(c, x, '과제 2 · 테슬라 시연 재현', '벽 타기', x.w('e1', '테슬라') - .2, 99)
@ov('r2')
def _(c, x):
    a = x.w('e2', '사쩜칠') - .1; b = x.w('e2', '차를', True) + .4; s = x.st(); up = rotv(s[3:7], (0, 0, 1)); P = s[:3] - up * .3; q = window(x.t, a, b, .2, .25)
    if q > 0:
        for dx in (-1.0, 0, 1.0): f = rotv(s[3:7], (1, 0, 0)); g = .25 * ((x.t * 2.2) % 1); e0 = x.tr.px(x.f, s[:3] + f * dx + up * (2.4 - g))[0]; e1 = x.tr.px(x.f, s[:3] + f * dx + up * (1.15 - g))[0]; line(c, e0[:2], e1[:2], GOLD, q, 6); d = np.subtract(e1[:2], e0[:2]); d = d / (np.linalg.norm(d) + 1e-6); n_ = np.array([-d[1], d[0]]); [line(c, e1[:2], tuple(e1[:2] - d * 22 + n_ * m * 14), GOLD, q, 6) for m in (1, -1)]
        p = x.tr.px(x.f, s[:3] + up * 2.8)[0]; text(c, '4.7톤', p[0] - 40, p[1] - 14, font(56, 800), GOLD, q, 'r')
    callout(c, x, tuple(P), '바닥 팬 4개', '하나에 약 20 kW', 170, 150, .12, x.w('e2', '붙여줘요', True) + .3)
    tele(c, x, .3)
@ov('r3')
def _(c, x): genread(c, x, 12, .1); crashes(c, x, base('v5_ramp', 12), .1)
def _(c, x): genread(c, x, 20, .1); crashes(c, x, base('v5_ramp', 20), .1)
@ov('r4')
def _(c, x): genread(c, x, 150, .1, roll=(12, .8)); note(c, x, '차마다 시간차를 두고 합성', .4)
@ov('r5')
def _(c, x): g = roll(x, 150, 200, .25, 1.3); genread(c, x, g, .1, 3.4); tele(c, x, .9); curve(c, x, 'v5_ramp', 200, .1, 3.4, m=g)
@ov('f1')
def _(c, x): chip(c, x, '과제 3 · 테슬라 시연 재현', '킥플립', .2, 3.4)
@ov('f2')
def _(c, x): genread(c, x, 12, .1, roll=(1, 3.4)); crashes(c, x, base('v5_flip', 1) + (base('v5_flip', 12) - base('v5_flip', 1)) * out3((x.t - .1) / 3.4), .1); note(c, x, '차끼리는 서로 통과하는 분신입니다', .3)
def _(c, x): genread(c, x, 12, .1); crashes(c, x, base('v5_flip', 12), .1); note(c, x, '차끼리는 서로 통과하는 분신입니다', .3)
@ov('f3')
def _(c, x): genread(c, x, 235, .1, 3.0, roll=(12, .7)); tele(c, x, .9, x.w('f3', -1, True) + .05, fuel=False)
def _(c, x):
    tele(c, x, 1.0, x.dur - 1.6, fuel=False)
@ov('f4')
def _(c, x):
    # the target on the ground, and the points that pour in while the distance shrinks
    crashes(c, x, STAT['ram'], .1); note(c, x, '차마다 시간차를 두고 합성 · 점수 표시는 설명용', .4); G = np.array([27., 0, .03]); q = window(x.t, .1, 99, .3, .3); ring = lambda r: x.tr.px(x.f, G + np.array([[r * math.cos(t), r * math.sin(t), 0] for t in np.linspace(0, 2 * math.pi, 49)]))[:, :2]
    for r, k in ((3.0, 1), (1.6, .8), (.4, 1)): p = skia.Path(); R = ring(r); p.moveTo(*R[0]); [p.lineTo(*e) for e in R[1:]]; c.drawPath(p, paint(0xFF000000, .5 * q, 9, 4)); c.drawPath(p, paint(GOLD, q * k, 5))
    S = x.tr['sw']; t = x.tr['time']; hit = getattr(x, 'hit', None)
    if hit is None: z = S[:, :, 28] == 1; x.hit = hit = np.where(z.any(0), z.argmax(0), 10 ** 6)
    k = next((j for j in range(0, S.shape[1], 4) if hit[j] >= x.f), None)
    if k is not None and hit[k] - x.f < 30 and hit[k] < 10 ** 6:
        P = S[x.f, k, :3]; D = float(np.linalg.norm(P - G)); D0 = float(np.linalg.norm(S[max(0, hit[k] - 30), k, :3] - G)); a, b = x.tr.px(x.f, np.array([P, G]))[:, :2]; u = 1 - min(1, D / max(D0, 1)); w = q * ease((30 - (hit[k] - x.f)) / 5); line(c, a, b, GOLD, w, 4); m = (a + b) / 2; w *= min(1, max(0, (D - 2.5) / 3)); text(c, f'{D:.0f} m', m[0], m[1] - 26, font(50, 800), WHITE, w, 'c', 1.2); text(c, f'+{100 * u:.0f}점', a[0], a[1] - 74, font(64, 800), GREEN, w, 'c', 1.2)
    for j in range(0, S.shape[1], 4):
        e = (x.f - hit[j]) / FPS
        if 0 <= e < .8: p = x.tr.px(x.f, G)[0]; text(c, '+100점', p[0], p[1] - 90 - 120 * out3(e / .8), font(84, 800), GREEN, 1 - ease((e - .45) / .35), 'c', 1.2)
    q2 = window(x.t, .2, 4.9, .25, .25); plate(c, 72, 66, 560, 124, q2); text(c, '점수 규칙', 98, 112, font(32, 700), GOLD, q2, 'l', 0); text(c, '목표에 가까워지면 +', 98, 166, font(46, 800), WHITE, q2, 'l', 0)
def _(c, x): crashes(c, x, STAT['ram'] + 4 * x.t, .1); note(c, x, '차마다 시간차를 두고 합성', .4)
@ov('f5')
def _(c, x): genread(c, x, STAT['gens']['flip'], .1, sub='훈련 누적', roll=(235, 1.6))
@ov('f6')
def _(c, x):
    tele(c, x, .4, top=True); s = x.tr['car'][:, 3:7]; w, a, b, d = s.T; phi = np.degrees(np.unwrap(np.arctan2(2 * (w * a + b * d), 1 - 2 * (a * a + b * b)))); v = abs(phi[min(x.f, len(phi) - 1)] - phi[0]); k = min(1, v / 360); q = window(x.t, .9, 99, .3, .2); X0, Y0, R = 1716, 210, 84
    c.drawCircle(X0, Y0, R, paint(WHITE, .20 * q, 10)); c.drawArc(skia.Rect.MakeLTRB(X0 - R, Y0 - R, X0 + R, Y0 + R), -90, 360 * k, False, paint(GOLD if v < 352 else GREEN, q, 10)); text(c, f'{min(360, v):.0f}°', X0 + 6, Y0 + 24, num(72), WHITE, q, 'c')
@ov('f7')
def _(c, x): tele(c, x, .0)
@ov('g1')
def _(c, x): chip(c, x, '과제 4', '건물 틈', .3, 99)
@ov('g2')
def _(c, x):
    a = x.w('g2', '일') - .1; q = window(x.t, a, 99, .2, .2); k = out3((x.t - a) / .45); z = 3.4; L_, R_ = x.tr.px(x.f, [(-3.05, .86, z), (-3.05, -.86, z)])[:, :2]; m = (L_ + R_) / 2
    if q > 0: arrow(c, tuple(lerp(m, L_, k)), tuple(lerp(m, R_, k)), RED, q, 7, 20); tag(c, '1.72 m', m[0], m[1] - 62, 74, RED, q)
    b = x.w('g2', '차') - .1; q = window(x.t, b, 99, .2, .2); k = out3((x.t - b) / .45)
    if q > 0:      # the car's own outline, laid flat on the gap at the same distance as the red arrow
        z0 = 1.55; H = [(-.93, .10), (-.98, .30), (-1.0, .62), (-.95, .82), (-.62, 1.10), (-.42, 1.17), (.42, 1.17), (.62, 1.10), (.95, .82), (1.0, .62), (.98, .30), (.93, .10)]; px = lambda Q: x.tr.px(x.f, np.array([(-3.05, y * k, z0 + h) for y, h in Q]))[:, :2]
        def poly(Q): R = px(Q); p = skia.Path(); p.moveTo(*R[0]); [p.lineTo(*e) for e in R[1:]]; p.close(); return p
        body = poly(H); c.drawPath(body, paint(WHITE, .20 * q))
        for s in (-1, 1): c.save(); c.clipPath(body, doAntiAlias=True); c.drawPath(poly([(s * .86, 0), (s * 1.1, 0), (s * 1.1, 1.3), (s * .86, 1.3)]), paint(RED, .85 * q)); c.restore()
        c.drawPath(body, paint(0xFF000000, .5 * q, 9, 4)); c.drawPath(body, paint(WHITE, q, 5)); L_, R_ = px([(1.0, -.12), (-1.0, -.12)]); m = (L_ + R_) / 2; arrow(c, tuple(L_), tuple(R_), WHITE, q, 7, 20); tag(c, '2.00 m', m[0], m[1] + 62, 74, WHITE, q)
@ov('g3')
def _(c, x): genread(c, x, 5, .1, 2.7); crashes(c, x, base('v5_gap', 5), .1)
@ov('g4')
def _(c, x): genread(c, x, STAT['gens']['gap'], .1, 2.4, '훈련 누적', roll=(5, .8)); tele(c, x, .4)
@ov('g5')
def _(c, x): note(c, x, '차마다 시간차를 두고 합성', .4)
@ov('s1')
def _(c, x): chip(c, x, '과제 5', '구멍 찾기', .3, 99)
@ov('s1a', 's1b', 's1c')
def _(c, x): q = window(x.t, .02, x.dur + (0 if x.name == 's1c' else 1), .07, .1); g = 1 + .12 * (1 - out3(x.t / .2)); c.save(); c.translate(960, 972); c.scale(g, g); text(c, dict(s1a='똑바로', s1b='옆으로', s1c='거꾸로')[x.name], 0, 0, font(150, 800), WHITE, q, 'c', 1.2); c.restore()
def _(c, x):
    chip(c, x, '추가 과제', '구멍 찾기', .3, 3.0); W = STAT['hole']
    for i, (k, xx, r, lab) in enumerate(((7, 0, 0, '똑바로'), (8, 15, 90, '옆으로'), (9, 30, 180, '거꾸로'))):
        a = x.w('h1', k) - .08; q = window(x.t, a, 99 if i == 2 else x.w('h1', k + 1) - .1, .1, .15); text(c, lab, 960, 320, font(110, 800), WHITE, q, 'c', 1.2)
@ov('s2a')
def _(c, x): genread(c, x, 6, .05, 2.2); crashes(c, x, base('v5_show', 6), .05)
@ov('s2b')
def _(c, x): crashes(c, x, base('v5_show', 8), 0)
@ov('s2c')
def _(c, x): genread(c, x, 45, .05, 1.6)
@ov('s4')
def _(c, x): genread(c, x, STAT['gens']['show'], .1, 1.9, '훈련 누적', roll=(20, .8)); tele(c, x, .4)
@ov('p1')
def _(c, x): chip(c, x, '과제 6', '마지막 과제', .4, x.w('i2', 0) - .15)
@ov('p2')
def _(c, x):
    z = .72; a = x.w('i3', 0) - .1; q = window(x.t, a, 99, .2, .2); k = out3((x.t - a) / .5); s = STAT['slot']
    H = np.array([[-1.887, -1.0], [2.63, -1.0], [2.63, 1.0], [-1.887, 1.0]]); pr = x.tr.px(x.f, np.c_[H + np.array([s['cx'], 0]), np.full(4, .6)])[:, :2]; p = skia.Path(); p.moveTo(*pr[0]); [p.lineTo(*e) for e in pr[1:]]; p.close(); P = paint(ICE, .9 * q, 5); P.setPathEffect(skia.DashPathEffect.Make([18, 12], x.t * 20)); c.drawPath(p, paint(ICE, .12 * q)); c.drawPath(p, P); text(c, '내 차 4.5 m', *(pr.mean(0) + [0, 16]), font(46, 800), WHITE, q, 'c'); b = x.w('i3', '일') - .1; q = window(x.t, b, 99, .2, .2)
    for x0, x1 in ((s['x0'], s['cx'] - 1.887), (s['cx'] + 2.63, s['x1'])): e = x.tr.px(x.f, [(x0, 0, .6), (x1, 0, .6)])[:, :2]; m = e.mean(0); arrow(c, tuple(e[0]), tuple(e[1]), RED, q, 9, 20); c.drawRoundRect(skia.Rect.MakeXYWH(m[0] - 92, m[1] - 210, 184, 76), 14, 14, paint(0xFF14161C, .92 * q)); c.drawLine(m[0], m[1] - 134, m[0], m[1] - 16, paint(0xFF14161C, .92 * q, 4)); text(c, f'{abs(x1 - x0) * 100:.0f} cm', m[0], m[1] - 154, font(54, 800), WHITE, q, 'c')
@ov('p3')
def _(c, x): genread(c, x, 1, .1); crashes(c, x, base('v5_park', 1), .1)
@ov('p4')
def _(c, x): genread(c, x, STAT['gens']['park'], .1, 2.2, '훈련 누적', roll=(1, .8)); tele(c, x, .5, 6.4)
@ov('z1')
def _(c, x):
    T = STAT['total']; k = out3((x.t - .1) / (x.dur - 1.2)); q = window(x.t, .1, 99, .25, .2); shade(c, 380, 330, 1160, 330, .55 * q, 90); text(c, '총 추락', 960, 400, font(46, 800), 0xFFE7EAF0, q, 'c'); text(c, f"{int(T['crashes'] * k):,}", 960, 580, num(230), RED, q, 'c', 1.2); q2 = window(x.t, 1.4, 99, .3, .2); text(c, f"비행 {T['flights'] / 1e4:,.0f}만 번 · {T['gens']:,}세대 · 비행시간 {T['days']:.0f}일", 960, 650, font(38, 700), WHITE, q2, 'c')
@ov('z4')
def _(c, x):
    """end card: room for one video and the subscribe button of the player, drawn so that it also works without them"""
    j = next(v for v in SH['z3']['vo'] if v[0] == 'j4'); a = SH['z3']['t0'] + j[1] + j[2] - x.o['t0'] + 4.9; q = window(x.t, a, 99, .5, .2)
    if q <= 0: return
    g = out3((x.t - a) / .6); X0, Y0, W, H = 300, 96, 800, 450; c.save(); c.translate(0, 24 * (1 - g)); rect(c, X0, Y0, W, H, 0xFF070B14, .72 * q, 22); c.drawRoundRect(skia.Rect.MakeXYWH(X0, Y0, W, H), 22, 22, paint(WHITE, .85 * q, 4)); text(c, '다음 실험', X0 + W / 2, Y0 + 214, font(112, 800), WHITE, q, 'c', 0); text(c, '과제는 댓글에서 고릅니다', X0 + W / 2, Y0 + 300, font(48, 700), ICE, q, 'c', 0)
    cx, cy, r = 1420, Y0 + H / 2, 170; c.drawCircle(cx, cy, r, paint(RED, .92 * q)); c.drawCircle(cx, cy, r, paint(WHITE, .85 * q, 4)); text(c, '구독', cx, cy + 32, font(96, 800), WHITE, q, 'c', 0); c.restore()
# ------------------------------------------------------------------ run
def frames_of(raw, n): return sorted(glob.glob(f'{raw}/{n}/[0-9]*.png'))
def nearest(fs, idx, f): i = max(0, np.searchsorted(idx, f, side='right') - 1); return fs[i]
def load(p): im = cv2.imread(p, cv2.IMREAD_UNCHANGED); return cv2.cvtColor(im[..., :3], cv2.COLOR_BGR2RGB)
def wipe(x, t, raw, q):
    """c3: wireframe -> clay -> paint, wiped along the car"""
    H = {k: frames_of(raw, k) for k in ('c3w', 'c3c', 'c3')}; pick = lambda k: load(nearest(H[k], [int(os.path.basename(p)[:4]) for p in H[k]], x.f)); a, b = x.w('b3', '싶은데') + .15, x.w('b3', '직접') - .20; A = pick('c3w') if t < a + .9 else None; h = None; B = pick('c3c') if a <= t < b + .9 else None; C = pick('c3') if t >= b else None; base_ = A if t < a else (B if t < b else C)
    for s, P, N in ((a, A, B), (b, B, C)):
        if s <= t < s + .9: k = ease((t - s) / .9); hh, ww = P.shape[:2]; e = lerp(-.06, 1.12, k) * ww; xs = np.arange(ww)[None] + (np.arange(hh)[:, None] - hh / 2) * .25; base_ = np.where((xs < e)[..., None], N, P).astype(np.float32); g = np.exp(-((xs - e) / (ww * .004)) ** 2)[..., None]; m = (np.maximum(N, P).max(-1, keepdims=True) > 26 * (257 if P.dtype == np.uint16 else 1)); mx = 65535 if P.dtype == np.uint16 else 255; base_ = np.clip(base_ + g * m * np.array([.35, .75, 1.0], np.float32) * mx * .9, 0, mx).astype(P.dtype)
    return base_
BLOOM = dict(g1=.7, g2=.6, g3=.7, g4=.7, g5=.7, z2c=.7, p1=.35, p2=.3, p3=.35, p4=.35, z2d=.35); GAIN = {}
def frame(x, f, raw, q, fs, idx, W, H, ink=True):
    x.f, x.t = f, f / FPS; im = wipe(x, x.t, raw, q) if x.name == 'c3' else load(nearest(fs, idx, f))
    if W > im.shape[1] >= 1920: im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC); im = cv2.addWeighted(im, 1.25, cv2.GaussianBlur(im, (0, 0), 1.3), -.25, 0)      # .25 gives the amount of detail of a true 4K render; more only makes still surfaces shimmer. 1080p frames enlarged to 1440p before the grade, so that grain and glow stay at full resolution
    elif im.shape[1] > W: im = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA)      # frames drawn in 4K (quality fin4)
    im = grade(im, BLOOM.get(x.name, 1.0), seed=hash((x.name, f)) % 2 ** 31, gain=GAIN.get(x.name, 1.0))
    if (im.shape[1], im.shape[0]) != (W, H): im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
    a = np.dstack([(np.clip(im, 0, 1) * 255 + .5).astype(np.uint8), np.full((H, W), 255, np.uint8)]); a = np.ascontiguousarray(a)
    if ink: s = skia.Surface.MakeRasterDirect(skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), a); c = s.getCanvas(); c.scale(W / 1920, H / 1080); (OV[x.name](c, x) if x.name in OV else None); captions(c, x); s.flushAndSubmit()
    return a[..., :3]
def setup(n, q, raw):
    raw = f'{raw}4' if os.path.isdir(f'{raw}4/{n}') else raw      # out/fin4 holds the shots that were drawn again (crowds in 4K, new gas); they replace those in out/fin
    x = X(SH[n], Track(f'{raw}/{n}/track.npz')); x.slow = .72; fs = frames_of(raw, n); return x, fs, [int(os.path.basename(p)[:4]) for p in fs]
SIZE = dict(tiny=(960, 540), low=(960, 540), mid=(1280, 720), high=(1920, 1080), qhd=(2560, 1440), fin=(2560, 1440), uhd=(3840, 2160))
def clip(job):
    n, q, raw, out = job; cv2.setNumThreads(1); W, H = SIZE[q]
    try:
        x, fs, idx = setup(n, q, raw); os.makedirs(out, exist_ok=True); p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'libx264', '-preset', 'medium' if q in ('high', 'qhd', 'fin') else 'veryfast', '-crf', '13' if q in ('high', 'qhd', 'fin') else '20', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', f'{out}/{n}.mp4'], stdin=subprocess.PIPE)
        for f in range(x.n): p.stdin.write(frame(x, f, raw, q, fs, idx, W, H).tobytes())
        p.stdin.close(); p.wait(); return f'{n} {x.n} frames from {len(fs)}'
    except Exception as e: import traceback; return f'ERROR {n} ' + traceback.format_exc()[-700:]
if __name__ == '__main__':
    q = sys.argv[1]; opt = dict(a.split('=') for a in sys.argv[2:] if '=' in a); names = [a for a in sys.argv[2:] if '=' not in a] or [o['shot'] for o in CUT]; raw = opt.get('raw', f'{ROOT}/out/{q}')
    if 'still' in opt:
        W, H = SIZE[opt.get('size', q)]; os.makedirs(f'{ROOT}/out/still', exist_ok=True)
        for n in names:
            x, fs, idx = setup(n, q, raw)
            for t in opt['still'].split(','): t = float(t); t = t * x.dur if t < 1 else t; f = min(x.n - 1, int(t * FPS)); im = frame(x, f, raw, q, fs, idx, W, H); cv2.imwrite(f'{ROOT}/out/still/{n}_{f:04d}.png', im[..., ::-1]); print(n, f)
    else:
        with mp.Pool(int(opt.get('p', 12))) as P: [print(r, flush=True) for r in P.imap_unordered(clip, [(n, q, raw, opt.get('clips', f'{ROOT}/out/{q}/clips')) for n in names])]
