"""Numbers about the mix: speech clarity per line, loudness curve, spectrum."""
import soundfile as sf, numpy as np, json, sys, os; from scipy.signal import butter, sosfiltfilt, welch
R = os.path.dirname(os.path.abspath(__file__)) + '/..'; S = {k: sf.read(f'{R}/out/stem_{k}.wav', dtype='float32')[0].mean(1) for k in ('voice', 'music', 'fx')}; SR = 48000; sos = butter(4, [300 / 24000, 3800 / 24000], 'band', output='sos'); B = {k: sosfiltfilt(sos, v) for k, v in S.items()}; db = lambda x: 10 * np.log10((x ** 2).mean() + 1e-12)
L = []
for o in json.load(open(R + '/edit/cut.json')):
    for k, t, d in o['vo']:
        a, b = int((o['t0'] + t) * SR), int((o['t0'] + t + d) * SR); v = B['voice'][a:b]; L.append((db(v) - db(B['music'][a:b] + B['fx'][a:b]), k, o['shot'], db(v) - db(B['music'][a:b]), db(v) - db(B['fx'][a:b])))
L.sort(); print('speech-band voice minus bed: median %.1f dB' % np.median([l[0] for l in L])); [print('  %-4s %-4s total %.1f  vs music %.1f  vs fx %.1f' % (l[1], l[2], l[0], l[3], l[4])) for l in L[:14]]
m = sf.read(R + '/out/mix.wav', dtype='float32')[0]
for k, x in list(S.items()) + [('mix', m.mean(1))]:
    f, p = welch(x, SR, nperseg=8192); E = [(20, 60), (60, 120), (120, 250), (250, 500), (500, 1000), (1000, 2000), (2000, 4000), (4000, 8000), (8000, 16000)]; q = [10 * np.log10(p[(f >= a) & (f < b)].sum() + 1e-15) for a, b in E]; print('%-6s' % k, ' '.join('%5.0f:%5.1f' % (a, v - max(q)) for (a, _), v in zip(E, q)))
g = m.mean(1); w = int(.4 * SR); r = np.array([db(g[i:i + w]) for i in range(0, len(g) - w, w)]); 
for o in json.load(open(R + '/edit/cut.json')): a, b = int(o['t0'] / .4), max(int(o['t0'] / .4) + 1, int((o['t0'] + o['dur']) / .4)); o['l'] = 10 * np.log10(np.mean(10 ** (r[a:b] / 10)))
print('shot loudness', ' '.join(f"{o['shot']}:{o['l']:.0f}" for o in json.load(open(R + '/edit/cut.json')) for o in [dict(o, l=10 * np.log10(np.mean(10 ** (r[int(o['t0'] / .4):max(int(o['t0'] / .4) + 1, int((o['t0'] + o['dur']) / .4))] / 10))))]))
print('clipped samples', int((np.abs(m) > .985).sum()), 'stereo corr', float(np.corrcoef(m[:, 0], m[:, 1])[0, 1]), 'dc', m.mean(0))
