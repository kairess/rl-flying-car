import mlx.core as mx, numpy as np, soundfile as sf, os
from mlx_audio.tts.utils import load_model
M = os.environ.get('TTS_MODELS', 'models') + '/'; t = load_model(M + 'qwen3-tts-voicedesign'); OUT = 'voice'
T = '자, 오늘은 자동차한테 하늘을 나는 법을 가르쳐 볼 겁니다. 물론 이 녀석은 아직 아무것도 모릅니다. 솔직히 저도 어떻게 될지 모르겠어요.'
D = {'a': '20대 후반 한국인 남성. 밝고 또렷한 중저음, 친근하고 장난기 있는 과학 유튜버 말투. 자연스러운 서울말, 적당히 빠른 속도, 깨끗한 스튜디오 녹음.',
     'b': '30대 초반 한국인 남성. 따뜻하고 안정적인 중저음, 다큐멘터리처럼 또렷하지만 살짝 웃음기가 있는 목소리. 자연스러운 서울말, 깨끗한 스튜디오 녹음.',
     'c': '20대 후반 한국인 여성. 맑고 또렷한 목소리, 재치 있고 생기 넘치는 유튜브 내레이션. 자연스러운 서울말, 적당히 빠른 속도, 깨끗한 스튜디오 녹음.'}
def pitch(x, sr=24000):
    P = []; n = 1440; m = np.sqrt((x ** 2).mean())
    for i in range(0, len(x) - n, 360):
        s = x[i:i + n].astype(float)
        if np.sqrt((s ** 2).mean()) < m * .5: continue
        F = np.fft.rfft(s - s.mean(), 4096); c = np.fft.irfft(np.abs(F) ** 2)[:n]; c /= c[0] + 1e-9; a = sr // 450; k = a + c[a:sr // 75].argmax()
        if c[k] > .5: P.append((sr / k, c[k]))
    P = np.array(P); return np.median(P[:, 0]), np.std(12 * np.log2(P[:, 0] / np.median(P[:, 0]))), P[:, 1].mean()
for k, d in D.items():
    for s in (1, 2):
        mx.random.seed(s); r = list(t.generate_voice_design(text=T, language='Korean', instruct=d, verbose=False)) if hasattr(t, 'generate_voice_design') else list(t.generate(text=T, instruct=d, lang_code='Korean', verbose=False)); x = np.concatenate([np.array(y.audio) for y in r]).astype(np.float32); sf.write(f'{OUT}/{k}{s}.wav', x, 24000)
        X = np.abs(np.fft.rfft(x)); f = np.fft.rfftfreq(len(x), 1 / 24000); print(k, s, 'dur %.1f' % (len(x) / 24000), 'pitch %.0f spread %.1f st voicing %.2f' % pitch(x), 'hf %.3f' % ((X[f > 6000] ** 2).sum() / (X ** 2).sum()), flush=True)
