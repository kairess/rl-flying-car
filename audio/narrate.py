"""Read every line several times in the designed voice, keep the take that aligns, is on pitch, sounds like the reference and is lively. narrate.py [ids...]"""
import sys, os, json, re, time; import numpy as np, mlx.core as mx, soundfile as sf
from mlx_audio.tts.utils import load_model as load_tts
from mlx_audio.stt.utils import load_model as load_stt
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from script import L
M = os.environ.get('TTS_MODELS', 'models') + '/'; tts = load_tts(M + 'qwen3-tts-base'); al = load_stt(M + 'qwen3-aligner'); SR = 24000; OUT = H + '/lines'; os.makedirs(OUT, exist_ok=True)
REF, RT = H + '/voice/a2.wav', '자, 오늘은 자동차한테 하늘을 나는 법을 가르쳐 볼 겁니다. 물론 이 녀석은 아직 아무것도 모릅니다. 솔직히 저도 어떻게 될지 모르겠어요.'
bare = lambda s: re.sub(r'[^0-9A-Za-z가-힣]', '', s); emb = lambda x: (lambda e: e / np.linalg.norm(e))(np.array(tts.extract_speaker_embedding(mx.array(x.astype(np.float32)))).reshape(-1)); ref = emb(sf.read(REF)[0])
def pitch(x):
    P = []; n = 1440; m = np.sqrt((x ** 2).mean())
    for i in range(0, len(x) - n, 360):
        s = x[i:i + n].astype(float)
        if np.sqrt((s ** 2).mean()) < m * .5: continue
        F = np.fft.rfft(s - s.mean(), 4096); c = np.fft.irfft(np.abs(F) ** 2)[:n]; c /= c[0] + 1e-9; a = SR // 400; k = a + c[a:SR // 70].argmax()
        if c[k] > .5: P.append(SR / k)
    return (float(np.median(P)), float(np.std(12 * np.log2(np.array(P) / np.median(P))))) if len(P) > 4 else (110., 0.)
def align(x, t): n = int(len(x) * 16000 / SR); y = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32); return [(i.text, float(i.start_time), float(i.end_time)) for i in al.generate(audio=mx.array(y), text=t, language='English')]
J = OUT + '/words.json'; R = json.load(open(J)) if os.path.exists(J) else {}; ids = sys.argv[1:] or [k for k in L if k not in R]; TR = int(os.environ.get('TRIES', 6))
for k in ids:
    t = L[k][1]; n = len(bare(t)); toks = t.split(); best = None
    for s in range(TR):
        mx.random.seed(100 * s + sum(map(ord, k)) + int(os.environ.get('SEED', 0))); x = np.concatenate([np.array(y.audio) for y in tts.generate(text=t, ref_audio=REF, ref_text=RT, lang_code='Korean', verbose=False)]).astype(np.float32); q = np.flatnonzero(np.abs(x) > np.abs(x).max() * .02); x = x[max(0, q[0] - 240):q[-1] + 720]; A = align(x, t); ok = [bare(a[0]) for a in A] == [bare(w) for w in toks]; p, v = pitch(x); d = len(x) / SR; pun = sum(c in ',.?' for c in t[:-1]); rate = n / max(.3, d - .28 * pun); sim = float(emb(x) @ ref)
        per = [(a[2] - a[1]) / max(1, len(bare(a[0]))) for a in A]; odd = sum(z < .035 or z > .7 for z in per); gaps = [b[1] - a[2] for a, b in zip(A, A[1:])]; long = sum(max(0, g - .65) for g in gaps); cost = (0 if ok else 60) + odd * 6 + 9 * abs(np.log(rate / 7.6)) * (1 if n > 6 else .5) + 1.2 * abs(12 * np.log2(p / 109)) + 1.0 * max(0, 2.6 - v) + 14 * max(0, .80 - sim) + 12 * long
        if best is None or cost < best[0]: best = (cost, x, A, dict(rate=round(rate, 1), hz=round(p), st=round(v, 1), sim=round(sim, 2), ok=ok, odd=odd, seed=s))
    c, x, A, I = best; x = x / np.sqrt((x[np.abs(x) > .01] ** 2).mean()) * .11; x = np.tanh(x * 1.1) / 1.1; sf.write(f'{OUT}/{k}.wav', x, SR); R[k] = dict(dur=len(x) / SR, words=A, info=I); json.dump(R, open(J, 'w'), ensure_ascii=False); print(k, '%.1fs cost %.1f' % (len(x) / SR, c), I, flush=True)
