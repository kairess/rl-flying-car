"""Voice + score + effects -> out/mix.wav. mix.py [q]"""
from music import *; import subprocess, soundfile as sf; sys.path.insert(0, ROOT + '/edit'); from timeline import RATE, build
q = sys.argv[1] if len(sys.argv) > 1 else 'tiny'; cut, _ = build(); T = cut[-1]['t0'] + cut[-1]['dur']; N = int((T + 1.5) * SR); R = np.random.default_rng(5); W = json.load(open(ROOT + '/audio/lines/words.json')); vo = {k: (o['t0'] + t, d) for o in cut for k, t, d in o['vo']}; at = {o['shot']: o for o in cut}
def track(n): z = np.load(f'{ROOT}/out/{q}/{n}/track.npz'); return {k: z[k] for k in z.files}
# ---- voice
V = np.zeros((2, N), np.float32)
AF = 'highpass=f=75,equalizer=f=180:t=q:w=1:g=1,equalizer=f=330:t=q:w=1.2:g=-1.5,equalizer=f=800:t=q:w=.9:g=-2.5,equalizer=f=3600:t=q:w=.8:g=3.5,highshelf=f=6500:g=6,deesser=i=.25,acompressor=threshold=-20dB:ratio=3:attack=6:release=90:makeup=4dB,aresample=48000'      # tuned to the maker's own voice: thinner around 800 Hz, more air
LEVEL = dict(i2=.80)                               # said under the breath, and it stays that way
def dry(k, af): return np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', f'{ROOT}/audio/lines/{k}.wav', '-af', (f'atempo={RATE},' if RATE != 1 else '') + af, '-f', 'f32le', '-ac', '1', '-'], capture_output=True, check=True).stdout, np.float32).copy()
def rms(x): x = x[np.abs(x) > .003]; return float(np.sqrt((x ** 2).mean())) if len(x) else 1e-6
def line(k):
    """one narration line: equal loudness of the words; a sigh, a breath or a laugh around them keeps its recorded distance to the words"""
    x, o = dry(k, AF), dry(k, 'aresample=48000'); n = min(len(x), len(o)); x, o = x[:n], o[:n]; w_ = W[k]['words']; a, b = max(0, int((w_[0][1] / RATE - .04) * SR)), min(n, int((w_[-1][2] / RATE + .04) * SR)); rx, ro = rms(x[a:b]), rms(o[a:b]); g = np.ones(n, np.float32)
    for i, j in ((0, a), (b, n)):
        if j - i > .25 * SR: g[i:j] = min(1, (rms(o[i:j]) / ro) / (rms(x[i:j]) / rx))
    x = x * np.convolve(np.pad(g, 480, 'edge'), np.ones(961) / 961, 'valid')[:n]; m = 240; x[:m] *= np.linspace(0, 1, m); x[-m * 3:] *= np.linspace(1, 0, m * 3); return x * (.135 / rx) * LEVEL.get(k, 1)
for k, (t, d) in vo.items(): add(V, line(k), t)
V = verb(V, .5, .045, 300, 6000, 5)
# ---- effects
X = np.zeros((2, N), np.float32); JB = np.zeros(N, np.float32); QUIET = {'c1', 'n3', 'h1', 'h4', 'h5', 'r1', 'f1', 'g1', 'g2', 'p1', 'p2', 's1', 'c3', 'c4'} - {'c1'}; GJ = dict(c5=.9, n1=.35, n2=.7, o1=.8, h7=.8, z3=.8, z4=.7, ttl=.5, g5=.8, o4a=.9, o4b=.9, o4c=.9)
POOL = [impact(R, R.uniform(.8, 1.5), 1.0) for _ in range(16)]; LOUD = dict(h2=2.8, h3=3.3, z4=3.6, o1=1.0, f2=2.0)      # hundreds of cars coming down must be felt
JL = dict(o1=.15, c1=.10, c6=.10, c7=.10, c7b=.09, r4=.06, r5=.11, f6=.12, f7=.11, g4=.10, s4=.10, p4=.08, h2=.07, h3=.07, h8=.07, n1=.055, n2=.075, z3=.08, z4=.09, ttl=.05, c2a=.09, c2b=.09); LAND = {'r5', 'f7', 'g4', 's4', 'p4'}; SUB = dict(h3=1.5, h2=1.0, z4=1.9, f2=1.1, f4=.8); HV = dict(f3=1.45, o3b=1.15, o4a=1.1, o4c=1.1)
for o in cut:
    n, t0, d = o['shot'], o['t0'], o['dur']; tr = track(n)
    if n not in QUIET: J = jets(tr, d + .5, R, GJ.get(n, 1.0)); m = int(.05 * SR); J[:, :m] *= np.linspace(0, 1, m); m = int(.46 * SR); J[:, -m:] *= np.linspace(1, 0, m) ** 1.6; e = np.sqrt(np.convolve((J ** 2).mean(0), np.ones(4800) / 4800, 'same')); pk = np.quantile(e, .93); J = J * float(np.clip(JL.get(n, .085) / max(pk, 1e-5), .5, 40)) if pk > 2e-4 else J; e = np.clip(e / max(pk, 1e-5), 0, 1) * (pk > 2e-4) * min(1, JL.get(n, .085) / .085); i = int(t0 * SR); e = e[:max(0, N - i)]; JB[i:i + len(e)] = np.maximum(JB[i:i + len(e)], e); add(X, verb(J, .9, .12, 200, 5000, 6), t0, 1)      # a burn has the same weight in every shot, however far away the camera is
    if n in LAND:         # wheels back on the ground: a soft, low thump
        s_ = tr['car'] if tr['car'].ndim == 2 else tr['car'][:, 0]; z = s_[:, 2]; air = np.maximum.accumulate(z) > 1.4; k = np.flatnonzero(air & (z < .56))
        if len(k): Y = boom(R, .5); add(X, pan(Y, 0), t0 + k[0] / FPS - .02, .34); add(X, verb(pan(bp(noise(int(SR * .25), R), 200, 1800) * np.exp(-np.arange(int(SR * .25)) / SR / .05), 0), .8, .2), t0 + k[0] / FPS, .22)
    if n in QUIET or n in ('c5', 'n1'): continue
    big = ('sw' in tr) and tr['sw'].shape[1] > 100; K, S = hits(tr, 26 if big else 14, 3.0, .03 if big else .06)
    if big:            # every single impact, out of a pool of crunches
        c_ = (tr['sw'][:, :, 28] == 1).sum(1).astype(float); c_ = np.convolve(np.maximum(0, np.diff(c_, prepend=c_[0])), np.hanning(9) / 4, 'same'); m = int(d * SR); sub = bp(noise(m, R), 26, 78) * np.interp(np.arange(m) / SR * FPS, np.arange(len(c_)), np.minimum(1, c_ / 14)) ** .6; add(X, pan(sub.astype(np.float32), 0), t0, SUB.get(n, .5))      # the ground shakes with them
        S_ = tr['sw']; m = min(len(S_), len(tr['cam_p'])); dk = np.diff(S_[:m, :, 29], axis=0, prepend=S_[:1, :, 29]); cam = tr['cam_p'][:m]; E_ = np.argwhere(dk > 3.0)
        for f, i in E_[R.permutation(len(E_))[:420]]: D_ = np.linalg.norm(S_[f, i, :3] - cam[f]); add(X, pan(POOL[R.integers(16)], R.uniform(-.9, .9)), t0 + (f + R.random()) / FPS, LOUD.get(n, 1) * .16 * min(1.2, 22 / max(D_, 9)) * min(1, dk[f, i] / 11))
    for t, g in (tr['hits'][:5] if 'hits' in tr and len(tr['hits']) else []):      # the hero's own wreck: weight, then glass
        if -.02 <= t < d: g = min(1.0, float(g)) * HV.get(n, 1); add(X, verb(pan(impact(R, 1.8, 1.2), 0), 1.3, .22), t0 + t, .95 * g); add(X, pan(boom(R, .8), 0), t0 + t, .42 * g); add(X, verb(pan(tinkle(R, 1.8), .1), 1.0, .2), t0 + t + .06, .55 * g)
    for t, g, p, wet in K:
        if not wet: Y = impact(R, .7 + g, 1.0); add(X, verb(pan(Y, p), 1.1, .16), t0 + t, .85 * g ** .8 * (.6 * LOUD.get(n, 1) if big else 1)); (add(X, pan(tinkle(R), p), t0 + t + .05, .5 * g) if R.random() < .6 else 0)
    for t, g, p in S: add(X, verb(pan(splash(R, g), p), 1.2, .2), t0 + t, .9 * g * (.55 if n == 's2b' else 1))
r = R
def fx(x, t, g, p=0): add(X, pan(x, p) if x.ndim == 1 else x, t, g)
n_ = int(SR * .9); blast = np.stack([(bp(noise(n_, r), 60, 5200) * 1.1 + bp(noise(n_, r), 30, 160) * 2.2) * np.minimum(1, np.arange(n_) / 90) * np.exp(-np.arange(n_) / SR / .22) for _ in (0, 1)]).astype(np.float32); fx(verb(blast, 1.2, .22), 0, 1.0); fx(boom(r, .8), 0, .5)      # frame one: the valves open
for a in ('o2', 'ttl', 'c1', 'c3', 'n1', 'h1', 'r1', 'f1', 'g1', 's1', 'p1', 'z1'): fx(verb(pan(whoosh(r, .6), 0), .8, .2), at[a]['t0'] - .38, .32)
from captions import nth
def w(k, i): return vo[k][0] + W[k]['words'][nth(W[k]['words'], i)][1] / RATE
for t in (w('b3', '싶은데') + .15, w('b3', '직접') - .20): fx(whoosh(r, .95, 500, 7000), t, .30)
for t in (w('b4', 1), *(at['c5']['t0'] + track('c5')['fire'][:, 0]), w('g2', '일'), w('g2', '차'), w('i3', 0), w('i3', '일'), w('d1', '사'), w('d1', '이'), w('i2', 0), w('e1', '테슬라')): fx(blip(1180, .05), t, .22); fx(blip(1770, .07), t + .06, .18)
for n, sec in (('o5', .5), ('h3', .45), ('h7', .6), ('h8', .5), ('r4', .8), ('r5', .4), ('f5', 1.6), ('g4', .8), ('s4', .8), ('p4', .8), ('z1', at['z1']['dur'] - 1.2)):
    k = int(sec * 22); [fx(tick(r), at[n]['t0'] + .1 + sec * (1 - (1 - i / k) ** 1.6), .20) for i in range(k)]
z = np.load(ROOT + '/data/fl/n2.npz'); rw = z['rew'][:, 0] * 100
for i in range(0, len(rw), 7):
    v = rw[i:i + 7].sum(); t = at['n2']['t0'] + ((i + 7) / 30) / .72
    if abs(v) >= 1 and t < at['n3']['t0'] - .1: (fx(blip(700 + 7 * min(100, v), .07), t, .30) if v > 0 else fx(blip(300, .10, -300), t, .34)) if v > -60 else fx(verb(pan(brass(41, .9) + brass(42, .9) * .8, 0), 1, .3), t, .5)
fx(verb(pan(blip(180, .30, -120) * 1.4 + bp(noise(int(SR * 1.5), r), 150, 2000) * np.exp(-np.arange(int(SR * 1.5)) / SR / .04) * .8, 0), .8, .3), w('d8', 9) - .02 if len(W['d8']['words']) > 9 else vo['d8'][0] + vo['d8'][1] - .4, .55)
po = np.sort(track('n3')['pop']); po = po[po > 0]
for k in range(9):                                 # 1, 2, 4 ... 512
    i = min(len(po) - 1, 2 ** k - 1); t = at['n3']['t0'] + float(po[i]); fx(blip(330 * 2 ** (k * 2 / 12), .10), t, .30); fx(whoosh(r, .22, 900, 6000), t - .10, .10 + .02 * k)
fx(verb(pan(boom(r, .5) + .9 * np.pad(POOL[3], (0, len(boom(r, .5)) - len(POOL[3]))) * .5, 0), .9, .25), w('d7', 1) - .05, .75)       # 0 / 512
S_ = track('f4')['sw'][:, ::4, 28] == 1
for i in np.flatnonzero(S_.any(0)): t = at['f4']['t0'] + S_[:, i].argmax() / FPS; fx(blip(1047, .06), t, .20); fx(blip(1568, .10), t + .07, .20)
for a in ('s1a', 's1b', 's1c'): fx(verb(pan(whoosh(r, .5, 400, 6000), 0), .8, .25), at[a]['t0'] - .10, .45)
def cheer(t, sec, g, mood='cheer'): c = crowd(r, sec, mood); n = c.shape[1]; e = np.minimum(1, np.arange(n) / SR / .25) * np.minimum(1, (n - np.arange(n)) / SR / 1.0); add(X, c * e, t, g)
s4 = at['s4']; cheer(at['c1']['t0'] + .1, 3.6, .40); cheer(at['s1']['t0'], 6.5, .30); cheer(at['s2a']['t0'] + 1.0, 2.0, .55, 'ooh'); cheer(at['s2b']['t0'] + .5, 2.2, .55, 'ooh'); cheer(vo['h2b'][0] + 1.0, 2.2, .45, 'aww'); cheer(s4['t0'] + s4['dur'] - 2.6, 3.4, .75); cheer(s4['t0'] + 2.2, 2.2, .35, 'ooh')
def creak(r, sec, f0, f1, lo=500, hi=2600):         # stick-slip: a slow pulse train ringing through sheet metal
    n = int(SR * sec); t = np.arange(n) / SR; f = f0 + (f1 - f0) * t / sec + 9 * np.sin(2 * np.pi * 3.1 * t) + np.interp(t, np.linspace(0, sec, 12), r.normal(0, 7, 12)); ph = np.cumsum(f) / SR; x = (ph % 1) ** 10 - .09
    return (bp(x.astype(np.float32), lo, hi, 2) * np.hanning(n) ** .4 * 1.6).astype(np.float32)
c = at['s2c']['t0']
for t, sec, a0, a1, g in ((.80, .34, 210, 330, .34), (1.18, .42, 260, 170, .36), (2.55, .55, 95, 60, .30), (3.25, .60, 62, 98, .26)): fx(verb(pan(creak(r, sec, a0, a1), -.1), .9, .22), c + t, g)
for t, sec, a0, a1, g in ((1.55, .40, 230, 140, .40), (2.05, .50, 90, 60, .30)): fx(verb(pan(creak(r, sec, a0, a1), 0), .9, .25), at['g3']['t0'] + t, g)
a = vo['d6'][0] + 1.7                              # the strike: silence and crickets, from just before the line until the next one
for i in range(int((vo['d7'][0] + .5 - a + 2.2) / .42) + 1): n = int(SR * .035); [fx(np.sin(2 * np.pi * 4350 * np.arange(n) / SR).astype(np.float32) * np.hanning(n), a - 2.2 + i * .42 + j * .055, .035, .5) for j in range(3)]
# ---- balance
M = compose(cut)[:, :N]; zp = lambda x, lo, hi, n=2: sosfiltfilt(butter(n, [v / (SR / 2) for v in (lo, hi) if v] if lo and hi else (lo or hi) / (SR / 2), 'band' if lo and hi else 'high' if lo else 'low', output='sos'), x, axis=-1); low = zp(M, None, 105); M = zp(M, 30, None) - .66 * low + .9 * zp(M, 260, 3200, 1) + 1.5 * zp(np.tanh(low * 5) / 5, 130, 900); mid, side = M.mean(0), (M[0] - M[1]) / 2; side = bp(side, 160, None) * 1.9; M = np.stack([mid + side, mid - side]) * .82
hero = np.ones(N)                                  # the score steps forward when a trick is shown
for n, g in dict(o5=1.9, ttl=1.85, c2a=1.3, c2b=1.3, h8=1.5, r5=1.9, f6=2.0, f7=2.0, g4=1.9, g5=1.5, s4=1.6, p4=2.1, z2a=1.2, z2b=1.2, z2c=1.2, z2d=1.2, z3=1.5).items(): hero[int(at[n]['t0'] * SR):int((at[n]['t0'] + at[n]['dur']) * SR)] = g
hero = np.convolve(hero, np.ones(16800) / 16800, 'same');  e = np.convolve(np.abs(V).max(0), np.ones(4800) / 4800, 'same'); act = np.clip(e / .03, 0, 1); act = np.convolve(act, np.ones(9600) / 9600, 'same'); jb = np.convolve(JB, np.ones(9600) / 9600, 'same'); M = M * (1 - .30 * act) * (1 + (hero - 1) * (1 - act)) * (1 - .40 * jb * (1 - act)); X = X * (1 - .70 * act); X = np.tanh(X * .9) / .9
sp = lambda x: zp(x.mean(0), 300, 3800, 4); vb, mb, xb = sp(V), sp(M * .56), sp(X * .62); K = np.ones(N)      # no line may sit closer than 8.5 dB to its bed
for k, (t, d) in vo.items():
    a, b = int(t * SR), int((t + d) * SR); need = 8.5 - 10 * np.log10((vb[a:b] ** 2).mean() / ((mb[a:b] + xb[a:b]) ** 2).mean())
    if need > 0: K[max(0, a - 7000):b + 5000] = 10 ** (-min(need, 7) / 20)
K = np.convolve(K, np.hanning(9601) / np.hanning(9601).sum(), 'same'); M = M * K; X = X * K
stems = dict(voice=V, music=M * .56, fx=X * .62); out = sum(stems.values())
def lim(x, c=.89):
    g = np.minimum(1, c / np.maximum(1e-6, np.abs(x).max(0))); k = int(.004 * SR); from scipy.ndimage import minimum_filter1d, uniform_filter1d; return x * uniform_filter1d(minimum_filter1d(g, k * 2 + 1), k * 2 + 1)
fade = np.ones(N); m = int(1.2 * SR); e_ = int(T * SR); fade[e_ - m:e_] = np.linspace(1, 0, m); fade[e_:] = 0; out = lim(out * 1.35 * fade)[:, :int(T * SR)]; os.makedirs(ROOT + '/out', exist_ok=True); sf.write(ROOT + '/out/mix.wav', out.T, SR, subtype='PCM_24')
for k, v in stems.items(): sf.write(f'{ROOT}/out/stem_{k}.wav', v[:, :int(T * SR)].T, SR, subtype='PCM_16')
print('mix', round(T, 1), 's  rms', {k: round(float(20 * np.log10(np.sqrt((v ** 2).mean()) + 1e-9)), 1) for k, v in stems.items()}, 'peak', float(np.abs(out).max()))
