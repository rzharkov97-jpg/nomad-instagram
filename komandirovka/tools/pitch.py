"""pitch.py "cand/*.mp3" — средняя высота голоса (Гц) и длина записи. Нужен numpy (в песочнице Higgsfield есть).
Помогает вслепую развести голоса героев: рассказчик около 110 Гц, Номад 150+, Тулпар после понижения 90–110."""
import sys, glob, subprocess, numpy as np
def f0(path, sr=16000):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, np.int16).astype(float) / 32768
    n, hop, out = 640, 160, []
    for i in range(0, len(x) - n, hop):
        w = x[i:i + n]
        if np.sqrt((w ** 2).mean()) < 0.03:
            continue
        w = w - w.mean()
        ac = np.correlate(w, w, "full")[n - 1:]
        lo, hi = sr // 400, sr // 60
        k = lo + int(np.argmax(ac[lo:hi]))
        if ac[k] > 0.45 * ac[0]:
            out.append(sr / k)
    return (np.median(out), np.percentile(out, 10), np.percentile(out, 90), len(x) / sr) if out else (0, 0, 0, len(x) / sr)
for p in sorted(glob.glob(sys.argv[1])):
    m, a, b, d = f0(p)
    print("%-14s f0 %5.0f Hz  (%3.0f-%3.0f)  %.1fs" % (p.split("/")[-1], m, a, b, d))
