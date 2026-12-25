"""Original score, synthesised. Sections follow the cut; every section's tempo is nudged so that its end falls on a bar line."""
from sfx import *
def mtof(m): return 440 * 2 ** ((m - 69) / 12)
def saw(f, n, det=0.0, ph=0): t = np.arange(n) / SR; p = (f * (1 + det) * t + ph) % 1; dt = f / SR; y = 2 * p - 1; a = p < dt; y[a] -= (2 * p[a] / dt - (p[a] / dt) ** 2 - 1); b = p > 1 - dt; q = (p[b] - 1) / dt; y[b] -= q * q + 2 * q + 1; return y
def lpenv(x, f0, f1, dec, res=.4):
    """low-pass with an exponential cutoff sweep (biquad, coefficients renewed every 192 samples)"""
    from scipy.signal import lfilter
    n = len(x); y = np.empty(n); zi = np.zeros(2); Q = .55 + 2.2 * res
    for i in range(0, n, 192): w = 2 * np.pi * min(.45 * SR, f1 + (f0 - f1) * np.exp(-i / SR / dec)) / SR; al = np.sin(w) / (2 * Q); c = np.cos(w); a0 = 1 + al; y[i:i + 192], zi = lfilter([(1 - c) / 2 / a0, (1 - c) / a0, (1 - c) / 2 / a0], [1, -2 * c / a0, (1 - al) / a0], x[i:i + 192], zi=zi)
    return y
C_ = {}
def cached(fn):
    def g(*a, **k):
        key = (fn.__name__, a, tuple(sorted(k.items())))
        if key not in C_: C_[key] = fn(*a, **k).astype(np.float32)
        return C_[key]
    return g
@cached
def pluck(m, d=.35, br=2600, res=.45): n = int(SR * min(1.6, d * 4)); x = saw(mtof(m), n, .003) + saw(mtof(m), n, -.004, .3) + .5 * saw(mtof(m - 12), n); return lpenv(x * .33, br, 260, d * .45, res) * env(n, .002, d)
@cached
def pizz(m, d=.16): n = int(SR * .8); t = np.arange(n) / SR; f = mtof(m); y = sum(np.sin(2 * np.pi * f * k * t) * np.exp(-t / (d / k ** .8)) / k ** 1.25 for k in range(1, 9)); r = np.random.default_rng(m); return (y * .5 + bp(noise(n, r), 700, 3200) * np.exp(-t / .006) * .35) * np.minimum(1, t / .0015)
@cached
def bass(m, d=.3, br=900): n = int(SR * d * 1.25); x = saw(mtof(m), n) * .6 + np.sign(np.sin(2 * np.pi * mtof(m) * np.arange(n) / SR)) * .25 + np.sin(2 * np.pi * mtof(m) * np.arange(n) / SR) * .7; e = np.minimum(1, np.arange(n) / SR / .004) * np.minimum(1, (n - np.arange(n)) / SR / .05); return lpenv(x, br, 170, d * .5, .35) * e
@cached
def pad(m, d, br=1400, seed=0): n = int(SR * (d + 1.0)); r = np.random.default_rng(seed + m); x = sum(saw(mtof(m), n, dt, r.random()) for dt in (-.006, -.0025, .0018, .0055)) / 4; x = bp(x, 90, br); t = np.arange(n) / SR; return x * np.minimum(1, t / .5) * np.minimum(1, np.maximum(0, (d + .9 - t)) / .9)
@cached
def brass(m, d=.35): n = int(SR * (d + .15)); t = np.arange(n) / SR; x = sum(saw(mtof(m), n, dt, .2 * i) for i, dt in enumerate((-.004, 0, .005))) / 3; return lpenv(x, 600, 3400, .05, .15) * np.minimum(1, t / .02) * np.minimum(1, np.maximum(0, d + .12 - t) / .1)
@cached
def bell(m, d=.9): n = int(SR * d * 3); t = np.arange(n) / SR; f = mtof(m); return sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t / (d * q)) for k, a, q in ((1, .5, 1), (2.0, .25, .6), (3.01, .14, .35), (5.4, .08, .15))) * np.minimum(1, t / .002)
@cached
def whistle(m, d=.5): n = int(SR * (d + .1)); t = np.arange(n) / SR; v = 1 + .006 * np.sin(2 * np.pi * 5.6 * t) * np.minimum(1, t / .25); ph = np.cumsum(mtof(m) * v) / SR; r = np.random.default_rng(m); return (np.sin(2 * np.pi * ph) * .5 + bp(noise(n, r), mtof(m) * .9, mtof(m) * 1.1, 1) * .22) * np.minimum(1, t / .04) * np.minimum(1, np.maximum(0, d + .06 - t) / .07)
@cached
def kick(k=1.0): n = int(SR * .42); t = np.arange(n) / SR; return np.tanh(1.5 * np.sin(2 * np.pi * (47 * t + 13.5 * (1 - np.exp(-t * 34)) / 3.4 * .34 * 1.0)) * np.exp(-t / .13)) * .95 + bp(noise(n, np.random.default_rng(1)), 2500, 7000) * np.exp(-t / .003) * .25
@cached
def snare(k=1.0): n = int(SR * .3); t = np.arange(n) / SR; r = np.random.default_rng(2); return (np.sin(2 * np.pi * 188 * t) * np.exp(-t / .045) * .5 + bp(noise(n, r), 1100, 8200) * np.exp(-t / .075) * .75) * .8
@cached
def clap(): 
    n = int(SR * .3); r = np.random.default_rng(3); y = np.zeros(n)
    for d in (0, .011, .023): i = int(d * SR); y[i:] += bp(noise(n - i, r), 900, 3600) * np.exp(-np.arange(n - i) / SR / (.008 if d < .02 else .085))
    return y * .9
@cached
def hat(o=0): n = int(SR * (.25 if o else .06)); r = np.random.default_rng(4 + o); return bp(noise(n, r), 7200, 15000) * np.exp(-np.arange(n) / SR / (.075 if o else .014)) * .42
@cached
def tom(m=45): n = int(SR * .5); t = np.arange(n) / SR; f = mtof(m); return np.sin(2 * np.pi * (f * t + f * .025 * (1 - np.exp(-t * 30)))) * np.exp(-t / .16) * .9
def riser(sec, rng): n = int(sec * SR); u = np.linspace(0, 1, n); x = noise(n, rng); y = sum(bp(x, 300 * 2 ** k, 640 * 2 ** k) * np.exp(-((u * 5 - k) / 1.4) ** 2) for k in range(6)); s = saw(110, n) * 0; ph = np.cumsum(110 * 2 ** (u * 2)) / SR; return ((y * .8 + .25 * bp(np.sin(2 * np.pi * ph) + .4 * np.sin(4 * np.pi * ph), 100, 4000)) * u ** 2.2).astype(np.float32)
def boom(rng, d=1.4): n = int(SR * 3.2); t = np.arange(n) / SR; return (np.tanh(1.6 * np.sin(2 * np.pi * (36 * t + 9 * (1 - np.exp(-t * 9)) / 3)) * np.exp(-t / (d * .55))) + bp(noise(n, rng), 60, 1300) * np.exp(-t / .16) * .5).astype(np.float32)
@cached
def cymbal(d=.7): n = int(SR * d * 3.2); r = np.random.default_rng(12); t = np.arange(n) / SR; return bp(noise(n, r), 3200, 13000) * np.exp(-t / d) * np.minimum(1, t / .004) * .5
class Song:
    def __init__(s, T): s.n = int(T * SR); s.dry, s.wet, s.dr = (np.zeros((2, s.n), np.float32) for _ in range(3)); s.duck = np.ones(s.n, np.float32); s.r = np.random.default_rng(8)
    def put(s, x, t, g=1, p=0, wet=.3, drum=False): add(s.dr if drum else s.dry, pan(x, p), t, g); (add(s.wet, pan(x, -p * .5), t, g * wet) if wet else 0)
    def k(s, t, g=1): s.put(kick(), t, g, 0, 0, True); i = int(t * SR); m = int(.26 * SR); e = s.duck[i:i + m]; e[:] = np.minimum(e, .42 + .58 * (np.arange(len(e)) / m) ** 1.2)
    def out(s): w = verb(s.wet, 2.1, 1.0, 260, 5600) - s.wet; return (s.dry + w * .8) * s.duck + s.dr + s.wet * 0
AM = {'Am': (57, 60, 64), 'F': (53, 57, 60), 'C': (48 + 12, 64, 67), 'G': (55, 59, 62), 'Dm': (50 + 12, 65, 69), 'Em': (52 + 12, 67, 71), 'E': (52, 56, 59), 'Bb': (58, 62, 65), 'D': (50, 54, 57), 'A': (57, 61, 64), 'Bm': (59, 62, 66), 'F#m': (54, 57, 61), 'Gm': (55, 58, 62), 'Cm': (60, 63, 67), 'Ab': (56, 60, 63), 'Eb': (51, 55, 58), 'Fm': (53, 56, 60)}
def bars(t0, t1, bpm):
    n = max(1, round((t1 - t0) * bpm / 240)); return n, (t1 - t0) / n
def compose(cut):
    at = {o['shot']: o['t0'] for o in cut}; end = cut[-1]['t0'] + cut[-1]['dur']; vo = {k: (o['t0'] + t, d) for o in cut for k, t, d in o['vo']}; s = Song(end + 1.5); R = s.r
    def groove(t0, t1, bpm, prog, level=1.0, arp=True, drums=2, padg=.10, lead=None, basspat=(0, 3, 6, 8, 11, 14), br=2400, start=0, swing=0):
        n, B = bars(t0, t1, bpm); st = B / 16; z = AM[prog[0]]; [s.put(pluck(m + 12, .55, 1700), t1, .085 * level, p, 1.0) for m, p in zip(z, (-.5, .5, 0))]; s.put(cymbal(), t1, .13 * level, .15, .6)      # rings on over the cut
        for b in range(n):
            ch = AM[prog[b % len(prog)]]; t = t0 + b * B; g = level * (min(1, (b + 1 + start) / 2) if start is not None else 1)
            for j, m in enumerate(ch): s.put(pad(m + 0, B, 1500, j), t, padg * level, (-.5, .5, 0)[j], .7)
            for k in basspat: s.put(bass(ch[0] - 24 if ch[0] > 52 else ch[0] - 12, st * 1.7, 800), t + k * st, .26 * g, 0, 0)
            if arp:
                seq = [ch[0], ch[1], ch[2], ch[0] + 12, ch[1] + 12, ch[2], ch[0] + 12, ch[1]]
                for k in range(16): s.put(pluck(seq[(k * 3 + b) % 8] + 12, .17, br * (.7 + .1 * int(5 * R.random()))), t + (k + (swing if k % 2 else 0)) * st, .105 * g * (1.15 if k % 4 == 0 else .8), .55 * np.sin(k * 1.3 + b), .45)
            if drums >= 1:
                for k in ((0, 8) if drums == 1 else (0, 4, 8, 12)): s.k(t + k * st, .50 * level)
                for k in range(2, 16, 4): s.put(hat(1 if drums > 2 else 0), t + k * st, .26 * level, .2, .05, True)
                if drums >= 2: [s.put(clap(), t + k * st, .34 * level, 0, .25, True) for k in (4, 12)]; [s.put(hat(), t + k * st, .16 * level * R.uniform(.6, 1), -.25, 0, True) for k in range(16) if k % 4 != 2]
            if lead:
                for (k, m, d) in lead[b % len(lead)]: s.put(brass(m, d * st), t + k * st, .15 * level, .1, .5)
        return B
    def comic(t0, t1, bpm, prog, g=1.0):
        """pizzicato tip-toe"""
        n, B = bars(t0, t1, bpm); st = B / 8
        for b in range(n):
            ch = AM[prog[b % len(prog)]]; t = t0 + b * B; root = ch[0] - 12
            for k, m in ((0, root), (2, ch[1]), (3, ch[2]), (4, root + 7 - 12), (6, ch[1]), (7, ch[2] + (1 if b % 2 else 0))): s.put(pizz(m, .2), t + k * st, .40 * g, (-.2, .3)[k % 2], .22)
            for k in (1, 5): s.put(tick(R), t + k * st, .10 * g, .4, .2, True)
            if b % 2 == 1: [s.put(pizz(m + 12, .12), t + k * st, .24 * g, .4, .3) for k, m in ((5, ch[2]), (5.5, ch[1]), (6, ch[0]), (6.5, ch[0] - 1))]
    # ---- cold open: pulse under the hover, chaos, held breath, title
    for i in range(int((at['o2'] - 0) / .5)): s.put(bass(33, .26, 420 + 60 * i), i * .5, .30, 0, .05)
    [s.put(pad(m, at['o2'], 900, i), 0, .12, p, .8) for i, (m, p) in enumerate(((45, -.4), (52, .4), (57, 0)))]; s.put(riser(1.2, R), at['o2'] - 1.2, .22, 0, .3); s.put(boom(R), at['o2'], .5)
    groove(at['o2'], at['o4a'], 136, ['Am', 'F'], .95, True, 3, .08, start=None); s.put(riser(at['o5'] - at['o4a'], R), at['o4a'], .28, 0, .3); [s.put(pad(m, at['ttl'] - at['o4a'], 1300, 7 + i), at['o4a'], .12, p, .9) for i, (m, p) in enumerate(((53, -.4), (60, .4), (64, 0), (69, .2)))]
    s.put(boom(R), at['ttl'], .75, 0, .4); groove(at['ttl'], at['c1'], 124, ['Am', 'F'], 1.0, True, 3, .10, [[(0, 69, 6), (6, 72, 2), (8, 76, 7)], [(0, 77, 6), (6, 76, 2), (8, 72, 7)]], start=None)
    # ---- the car
    groove(at['c1'], at['c3'], 104, ['Am', 'C', 'F', 'G'], .72, True, 1); groove(at['c3'], at['c6'], 104, ['F', 'G', 'Am', 'C'], .62, True, 1, br=1700); t = at['c6']; groove(at['c6'], at['c7'] - 1.6, 96, ['Am', 'E'], .55, False, 0, .14, basspat=(0, 4, 8, 12)); L_ = (at['c7'] - 1.6 - at['c6']); [s.put(tick(R), at['c6'] + k * .5, .22 * (1 + k / 16), .2, .25, True) for k in range(int(L_ / .5))]
    comic(at['c7'], vo['b7'][0] + vo['b7'][1] + .2, 112, ['Am', 'E'], .8); comic(at['c7b'] + .2, at['n1'], 112, ['Am'], .7)
    # ---- the brain
    groove(at['n1'], at['n3'], 92, ['Dm', 'Bb', 'F', 'C'], .52, True, 0, .13, basspat=(0, 8), br=1500); t0, t1 = at['n3'], at['h1']; groove(t0, t1, 108, ['Dm', 'Bb', 'C'], .72, True, 1, .13, br=2200, start=None); s.put(riser(1.4, R), t1 - 1.4, .20, 0, .3)
    # ---- hover school
    comic(at['h1'], at['h2'], 108, ['C', 'G'], .85); s.put(boom(R), at['h2'], .45); s.put(boom(R), at['h3'], .5); groove(at['h2'] + .0, at['h4'], 132, ['Am', 'F', 'Dm', 'E'], .55, True, 2, .05, start=None)
    a = vo['d6'][0] - .2; [s.put(pad(m, a - at['h4'] - .6, 800, 3 + i), at['h4'], .07, p, .8) for i, (m, p) in enumerate(((45, -.4), (52, .4)))]; groove(at['h5'], at['h6'], 120, ['Am', 'F'], .5, True, 1, .08, start=None)
    comic(vo['d10'][0] - .1, at['h7'], 100, ['C', 'E', 'Am', 'G'], .9); s.put(riser(at['h8'] - at['h7'], R), at['h7'], .26, 0, .3); groove(at['h7'], at['h8'], 124, ['F', 'G'], .55, True, 1, .10, start=0); s.put(boom(R), at['h8'], .5)
    HERO = [[(0, 67, 3), (4, 72, 3), (8, 76, 4), (12, 79, 4)], [(0, 77, 6), (8, 76, 3), (12, 74, 4)], [(0, 76, 3), (4, 72, 3), (8, 69, 6)], [(0, 74, 7), (8, 79, 7)]]
    groove(at['h8'], at['r1'], 122, ['C', 'G', 'Am'], .9, True, 3, .10, HERO, start=None)
    # ---- ramp
    groove(at['r1'], at['r3'], 116, ['Dm', 'Bb', 'Gm', 'A'], .66, True, 1, .12); b = vo['e3'][0] + vo['e3'][1] + .25; s.put(boom(R), b + .0, .45); comic(b + .4, at['r4'], 108, ['Dm', 'A'], .6); groove(at['r4'], at['r5'], 120, ['Bb', 'C', 'Dm'], .68, True, 2, .1, start=0); s.put(riser(1.3, R), at['r5'] - 1.3, .24, 0, .3); s.put(boom(R), at['r5'], .6, 0, .3)
    LD = [[(0, 74, 3), (4, 77, 3), (8, 81, 7)], [(0, 82, 5), (6, 81, 2), (8, 77, 7)], [(0, 79, 3), (4, 77, 3), (8, 74, 7)], [(0, 76, 7), (8, 81, 7)]]; groove(at['r5'], at['f1'], 120, ['Dm', 'Bb', 'F', 'C'], .92, True, 3, .11, LD, start=None)
    # ---- kickflip
    groove(at['f1'], at['f2'], 112, ['Am', 'F'], .6, True, 1, .12); groove(at['f2'], at['f3'], 128, ['Am', 'E'], .62, True, 2, .05, start=None); x = vo['f3'][0] + vo['f3'][1] - .15; groove(at['f3'], x, 112, ['F', 'G', 'Am'], .55, True, 1, .12, start=0); comic(at['f4'] + .1, vo['f5'][0] - .15, 108, ['Am', 'E'], .85); s.put(riser(at['f6'] - at['f5'], R), at['f5'], .26, 0, .3); groove(at['f5'], at['f6'], 124, ['F', 'G'], .6, True, 1, .10, start=0); s.put(boom(R), at['f6'], .7, 0, .3)
    LF = [[(0, 69, 3), (4, 72, 3), (8, 76, 7)], [(0, 77, 5), (6, 76, 2), (8, 72, 7)], [(0, 76, 3), (4, 79, 3), (8, 84, 7)], [(0, 83, 7), (8, 79, 7)]]; groove(at['f6'], at['g1'], 126, ['Am', 'F', 'C', 'G'], 1.0, True, 3, .11, LF, start=None)
    # ---- gap: dusk synthwave
    groove(at['g1'], vo['g3'][0] - .1, 100, ['F#m', 'D', 'A', 'E'], .62, True, 1, .15, br=1800); s.put(boom(R), vo['g3'][0] + vo['g3'][1] + .1, .3); [s.put(pad(m, at['g4'] - vo['g4'][0] + .3, 1000, 5), vo['g4'][0] - .2, .12, p, .9) for m, p in ((54, -.4), (61, .4), (66, 0))]; s.put(riser(1.0, R), at['g4'] - 1.0, .22, 0, .3); s.put(boom(R), at['g4'], .55, 0, .3)
    LG = [[(0, 73, 3), (4, 76, 3), (8, 81, 7)], [(0, 78, 6), (8, 76, 3), (12, 74, 4)], [(0, 76, 7), (8, 73, 7)], [(0, 71, 7), (8, 76, 7)]]; groove(at['g4'], at['s1'], 112, ['F#m', 'D', 'A', 'E'], .92, True, 3, .14, LG, start=None)
    # ---- game show
    SH_ = [[(0, 72, 1), (2, 72, 1), (3, 76, 2), (6, 79, 2), (10, 76, 1), (12, 79, 3)], [(0, 77, 1), (2, 77, 1), (3, 81, 2), (6, 84, 2), (10, 81, 1), (12, 77, 3)]]; groove(at['s1'], at['s2a'], 128, ['C', 'F', 'C', 'G'], .62, True, 3, .07, SH_, start=None, br=3200); groove(at['s2a'], at['s2c'], 128, ['Am', 'F'], .55, True, 2, .05, start=None); comic(vo['h2b'][0] - .2, at['s3'], 100, ['C', 'G'], .7); comic(at['s3'], at['s4'], 92, ['Am', 'E'], .75); s.put(riser(.9, R), at['s4'] - .5, .22, 0, .3); b = vo['h4'][0] + vo['h4'][1] + .1; s.put(boom(R), b, .5); groove(b, at['p1'], 128, ['C', 'F', 'G'], .95, True, 3, .09, SH_, start=None, br=3200)
    # ---- parking: spaghetti western
    n, B = bars(at['p1'], at['p4'], 84); st = B / 8
    WL = [[(0, 69, 1.5), (2, 74, 1), (3, 69, 1), (4, 74, 3)], [(0, 69, 1), (2, 74, 1), (3, 77, 1), (4, 76, 3)], [(0, 74, 1.5), (2, 72, 1), (3, 70, 1), (4, 69, 3)], [(0, 67, 1.5), (2, 65, 1), (3, 64, 1), (4, 62, 3)]]
    for b in range(n):
        t = at['p1'] + b * B; ch = AM[('Dm', 'Dm', 'Bb', 'A')[b % 4]]; [s.put(pizz(m, .32), t + k * st, .32, (-.3, .3)[k % 2], .35) for k, m in ((0, ch[0] - 24), (1, ch[0] - 12), (2, ch[1] - 12), (3, ch[2] - 12), (4, ch[0] - 24), (5, ch[2] - 12), (6, ch[1] - 12), (7, ch[0] - 12))]; [s.put(tom(38), t + k * st, .32, 0, .3, True) for k in (0, 3)]
        if b * B + at['p1'] < vo['i4'][0] - 2.2 or True: [s.put(whistle(m, d * st), t + k * st, .115, .15, .7) for k, m, d in WL[b % 4]]
    groove(at['p4'], vo['i5'][0] - .2, 116, ['Dm', 'Bb', 'C', 'A'], .72, True, 2, .1, start=None); e = vo['i5'][0] - .15; [s.put(brass(m, .8), e, .13, p, .6) for m, p in ((62, -.3), (66, .3), (69, 0), (74, .1))]; s.put(boom(R), e, .35); comic(e + .6, at['z1'], 104, ['D', 'A'], .5)
    # ---- finale
    groove(at['z1'], at['z2a'], 88, ['Am', 'F'], .5, False, 0, .20, basspat=(0, 8)); groove(at['z2a'], at['z3'], 118, ['F', 'G', 'Am', 'C'], .72, True, 2, .14, start=0); s.put(boom(R), at['z3'], .4); up = vo['j3'][0] + vo['j3'][1]; groove(at['z3'], up, 118, ['F', 'C'], .62, True, 1, .16, start=None); s.put(riser(1.6, R), up - .2, .24, 0, .3); hit = up + 1.4; s.put(boom(R), hit, .7, 0, .3)
    HF = [[(0, 72, 3), (4, 76, 3), (8, 79, 7)], [(0, 81, 6), (8, 79, 7)], [(0, 77, 3), (4, 76, 3), (8, 72, 7)], [(0, 74, 7), (8, 79, 7)]]; fall = vo['j4'][0] + vo['j4'][1] + .15; groove(hit, fall, 122, ['C', 'F', 'Am', 'G'], 1.05, True, 3, .15, HF, start=None)
    # after the collapse: a small, warm coda under the end screen
    co = fall + 4.6; n, B = bars(co, end - 1.0, 92); st = B / 16
    for b in range(n):
        ch = AM[('C', 'Am', 'F', 'G')[b % 4]]; t = co + b * B; [s.put(pad(m, B, 1300, 9 + i), t, .15, p, .8) for i, (m, p) in enumerate(zip(ch, (-.5, .5, 0)))]; s.put(bass(ch[0] - 24 if ch[0] > 52 else ch[0] - 12, B * .5, 600), t, .26, 0, 0); [s.put(pizz(ch[(k * 2 + b) % 3] + 12, .24), t + k * 2 * st, .30, (-.3, .3)[k % 2], .4) for k in range(8)]; [s.put(bell(m, .7), t + k * st, .13, .1, .6) for k, m, d in HF[b % 4]]
    [s.put(bell(m, .8), end - 1.0 + i * .13, .18, (-.4, 0, .4, 0)[i], .6) for i, m in enumerate((72, 76, 79, 84))]; [s.put(pad(m, .4, 1200, 9), end - 1.1, .12, p, .9) for m, p in ((48, 0), (55, -.4), (64, .4))]
    M = s.out(); i, j = int(fall * SR), int((fall + 1.25) * SR)   # tape stop when the cars run dry
    seg = M[:, int((fall - 2.5) * SR):i]; n = j - i; sp = np.cumsum(np.linspace(1, .05, n)); M[:, i:j] += np.stack([np.interp(sp, np.arange(seg.shape[1]), seg[c]) for c in (0, 1)]) * np.linspace(1, .0, n) ** .7; return M
