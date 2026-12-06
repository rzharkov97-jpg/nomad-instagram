"""asr.py "audio/e*_ru_*.mp3" ru — расшифровка реплик (faster-whisper есть в песочнице Higgsfield).
Проверка слов и ударения: «на мат» вместо «Номад» значит ударение на второй слог — реплику переписать."""
import sys, glob
from faster_whisper import WhisperModel
m = WhisperModel("small", device="cpu", compute_type="int8")
for f in sorted(glob.glob(sys.argv[1])):
    segs, info = m.transcribe(f, language=sys.argv[2], beam_size=3)
    print(f.split("/")[-1], "|", " ".join(s.text.strip() for s in segs), flush=True)
