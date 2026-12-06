"""Обложка серии и плашка для сторис-анонса. Запуск из папки проекта в песочнице (нужен assets/Lora-Variable.ttf).
  python3 cover.py cover clips/e1_c4.mp4 3.2 "1 СЕРИЯ" "Долгая дорога" pub/cover1.jpg
  python3 cover.py story pub/st_ru.png "НОВЫЙ МУЛЬТСЕРИАЛ" "«Номад и Тулпар»" "3 серии уже в нашей ленте"
Плашка стоит на высоте 1075–1500 из 1920: попадает и в сетку профиля (3:4), и в квадрат.
Сторис: слой st_*.png накладывается на clips/e1_c1.mp4 (overlay с 0,8 с), 6 секунд, музыка серии."""
import sys, subprocess
from PIL import Image, ImageDraw, ImageFont
W, H = 1080, 1920
GOLD, WHITE = (0xD9, 0xB3, 0x6A), (0xF2, 0xF0, 0xEC)
def serif(s):
    f = ImageFont.truetype("assets/Lora-Variable.ttf", s); f.set_variation_by_axes([700]); return f
def sans(s): return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", s)
def frame(clip, t):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", clip, "-frames:v", "1", "-vf",
                    "scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d" % (W, H, W, H), "/tmp/_f.png"], check=True)
    return Image.open("/tmp/_f.png").convert("RGBA")
def plate(lines, y0):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    hs = [f.size * 1.22 for _, f, _ in lines]
    mw = max(d.textlength(t, font=f) for t, f, _ in lines)
    d.rounded_rectangle([(W - mw) / 2 - 56, y0 - 36, (W + mw) / 2 + 56, y0 + sum(hs) + 30], radius=40,
                        fill=(11, 10, 8, 205), outline=(0xB9, 0x8F, 0x49, 255), width=3)
    y = y0
    for (t, f, c), h in zip(lines, hs):
        d.text(((W - d.textlength(t, font=f)) / 2, y), t, font=f, fill=c + (255,)); y += h
    return im
if sys.argv[1] == "cover":
    clip, t, big, sub, out = sys.argv[2:7]
    lay = plate([("НОМАД И ТУЛПАР", serif(74), WHITE), (big, serif(138), GOLD), (sub, sans(46), WHITE)], 1075)
    Image.alpha_composite(frame(clip, t), lay).convert("RGB").save(out, quality=93)
else:
    out, l1, l2, l3 = sys.argv[2:6]
    plate([(l1, sans(44), GOLD), (l2, serif(92), WHITE), (l3, sans(46), WHITE)], 1250).save(out)
print("ok", out)
