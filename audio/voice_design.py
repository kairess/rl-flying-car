"""Invent a narrator (nobody real): design an English clip, then carry that voice into Korean."""
import sys, os; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'voice'); R = os.environ['FIREREDTTS']; sys.path.insert(0, R); os.chdir(R)      # FIREREDTTS: folder of a FireRedTTS3 checkout
import soundfile as sf, torch, numpy as np, gc
from fireredtts3.core import FireRedTTS3Instruct, FireRedTTS3
EN = "Okay, so here is the plan. We are going to teach a car how to fly. It has no idea what it is doing yet, and honestly, neither do we."
D = {'m1': 'A young adult male narrator in his late twenties, warm and clear mid-low voice, friendly, lively and slightly amused, natural conversational pace, studio quality recording.',
     'f1': 'A young adult female narrator in her late twenties, bright and clear voice, witty, confident and energetic, natural conversational pace, studio quality recording.',
     'm2': 'A male science documentary narrator in his thirties, deep resonant smooth voice, calm but enthusiastic, crisp articulation, studio quality recording.'}
KO = "자, 오늘은 자동차에게 하늘을 나는 법을 가르쳐 보겠습니다. 물론 이 녀석은 아직 아무것도 모릅니다. 과연 어떻게 될까요?"
t = FireRedTTS3Instruct('pretrained_models', use_fasttext=False, use_wetext=True, use_llm_tn=False)
for k, d in D.items():
    a, sr, _ = t.generate_voice_design(instruction=d, text=EN, language='English', seed=3); sf.write(f'{OUT}/{k}_en.wav', a.detach().cpu().float().numpy().reshape(-1), sr); print(k, a.shape[-1] / sr, flush=True)
del t; gc.collect(); torch.mps.empty_cache()
b = FireRedTTS3('pretrained_models', use_fasttext=False, use_wetext=False, use_llm_tn=False)
for k in D:
    x, sr = sf.read(f'{OUT}/{k}_en.wav', dtype='float32')
    for s in (1, 2):
        g, gs = b.generate(text=KO, language='Korean', prompt_text=EN, prompt_audio=torch.from_numpy(x[None]), prompt_audio_sr=sr, do_tn=False, inference_cfg=1.5, seed=s); y = g.detach().cpu().float().numpy().reshape(-1); sf.write(f'{OUT}/{k}_ko{s}.wav', y, gs); print(k, s, len(y) / gs, flush=True)
from faster_whisper import WhisperModel
w = WhisperModel('large-v3-turbo', device='cpu', compute_type='int8')
for k in D:
    for s in (1, 2): seg, _ = w.transcribe(f'{OUT}/{k}_ko{s}.wav', language='ko'); print(k, s, ''.join(q.text for q in seg), flush=True)
