"""Кадр 9:16 с серебристым логотипом Nomad: тёмный фон, мягкое холодное свечение, логотип по центру.
python3 mk_logo.py assets/logo_silver.png out.jpg [ширина_логотипа=860]
Логотип Nomad серебристый (Роман, 06.12.2026): цвет берётся из самого файла, не перекрашивается."""
import sys, numpy as np
from PIL import Image

W, H = 1080, 1920
logo = Image.open(sys.argv[1]).convert("RGBA")
logo = logo.crop(logo.getbbox())
out = sys.argv[2]
lw = int(sys.argv[3]) if len(sys.argv) > 3 else 860

y = np.linspace(0, 1, H)[:, None]
x = np.linspace(0, 1, W)[None, :]
top = np.array([0x14, 0x14, 0x16], float)
bot = np.array([0x08, 0x08, 0x09], float)
b = (top[None, None, :] * (1 - y[..., None]) + bot[None, None, :] * y[..., None]) * np.ones((H, W, 1))
d = np.sqrt(((x - 0.5) * W) ** 2 + ((y - 0.40) * H) ** 2)
b = b + np.exp(-(d / 520.0) ** 2)[..., None] * np.array([0xC8, 0xCC, 0xD2], float) * 0.10
bg = Image.fromarray(np.clip(b, 0, 255).astype("uint8")).convert("RGBA")
l = logo.resize((lw, round(logo.height * lw / logo.width)), Image.LANCZOS)
x0, y0 = (W - lw) // 2, int(H * 0.42 - l.height / 2)
bg.alpha_composite(l, (x0, y0))
bg.convert("RGB").save(out, quality=95)
print("saved", out, (x0, y0, lw, l.height))
