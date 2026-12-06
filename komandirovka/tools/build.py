#!/usr/bin/env python3
"""Сборка серии мультика Nomad («Номад и Тулпар», «Снеговик») из клипов Higgsfield.
Сцена может иметь titles — титры без голоса: [{t0, t1, y, lines:[[текст, размер, white|gold]]}].

  python3 build.py spec.json [--frames]   # --frames: только контрольные кадры

Сцена = клип (подгоняется под длину реплики) или карточка (рисуется PIL).
Каждая сцена кодируется в свой mp4, затем concat -c copy и звук с -c:v copy.
"""
import json, os, subprocess, sys, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 25
ENC = ["-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", str(FPS)]
GOLD, WHITE, GREY = (0xB9, 0x8F, 0x49), (0xF2, 0xF0, 0xEC), (0xA8, 0xA4, 0x9C)
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FONT_SERIF = os.path.join(ROOT, "assets", "Lora-Variable.ttf")
FONT_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("FAILED: %s\n%s" % (" ".join(cmd)[:400], r.stderr[-1500:]))
    return r.stdout


def dur_of(path):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).strip())


def serif(size, weight=700):
    f = ImageFont.truetype(FONT_SERIF, size)
    try:
        f.set_variation_by_axes([weight])
    except Exception:
        pass
    return f


def sans(size):
    return ImageFont.truetype(FONT_SANS, size)


def wrap(draw, text, font, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if len(lines) == 2:  # выравниваем две строки, чтобы не оставалось одно слово
        a, b = lines[0].split(), lines[1].split()
        while len(a) > 1:
            na, nb = " ".join(a[:-1]), " ".join([a[-1]] + b)
            if draw.textlength(nb, font=font) > maxw:
                break
            if abs(draw.textlength(na, font=font) - draw.textlength(nb, font=font)) >= abs(
                    draw.textlength(" ".join(a), font=font) - draw.textlength(" ".join(b), font=font)):
                break
            b = [a[-1]] + b
            a = a[:-1]
        lines = [" ".join(a), " ".join(b)]
    return lines


def chunks(text, limit=48):
    """Режет реплику на титры: по концам фраз, длинные фразы — на равные части по словам."""
    import re
    parts = [p.strip() for p in re.split(r"(?<=[.!?…])\s+", text) if p.strip()]
    out = []
    for p in parts:
        if len(p) <= limit:
            out.append(p)
            continue
        n = -(-len(p) // limit)
        target = len(p) / n
        cur = ""
        for w in p.split():
            if cur and len(cur) + len(w) / 2 > target and n > 1:
                out.append(cur)
                cur = w
                n -= 1
            else:
                cur = (cur + " " + w).strip()
        if cur:
            out.append(cur)
    merged = []
    for p in out:  # короткие фразы склеиваем с предыдущей
        if merged and len(merged[-1]) + len(p) + 1 <= limit and (len(p) < 14 or len(merged[-1]) < 14):
            merged[-1] += " " + p
        else:
            merged.append(p)
    return merged


def caption_png(text, path):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = sans(54)
    lines = wrap(d, text, f, 920)
    lh = 72
    y0 = 1400 - (len(lines) * lh) // 2
    bw = max(d.textlength(l, font=f) for l in lines) + 72
    box = [(W - bw) / 2, y0 - 22, (W + bw) / 2, y0 + len(lines) * lh + 14]
    d.rounded_rectangle(box, radius=28, fill=(11, 10, 8, 178))
    for i, l in enumerate(lines):
        x = (W - d.textlength(l, font=f)) / 2
        d.text((x, y0 + i * lh), l, font=f, fill=WHITE + (255,), stroke_width=2, stroke_fill=(0, 0, 0, 255))
    im.save(path)


def title_png(t, path):
    """Титр без голоса: строки [текст, размер, 'white'|'gold'], тёмная мягкая полоса под ними."""
    lines = t["lines"]
    heights = [int(sz * 1.28) for _, sz, _ in lines]
    total = sum(heights)
    yc = t.get("y", 1240)
    y0 = yc - total // 2
    band = Image.new("L", (W, H), 0)
    ImageDraw.Draw(band).rectangle([0, y0 - 90, W, y0 + total + 90], fill=t.get("band", 150))
    band = band.filter(ImageFilter.GaussianBlur(60))
    im = Image.new("RGBA", (W, H), (8, 7, 6, 0))
    im.putalpha(band)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    tx = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ds, dt = ImageDraw.Draw(sh), ImageDraw.Draw(tx)
    y = y0
    for (text, sz, col), hh in zip(lines, heights):
        f = serif(sz)
        while dt.textlength(text, font=f) > 960:
            sz -= 4
            f = serif(sz)
        x = (W - dt.textlength(text, font=f)) / 2
        ds.text((x + 3, y + 5), text, font=f, fill=(0, 0, 0, 230))
        dt.text((x, y), text, font=f, fill=(GOLD if col == "gold" else WHITE) + (255,))
        y += hh
    sh = sh.filter(ImageFilter.GaussianBlur(7))
    im.alpha_composite(sh)
    im.alpha_composite(tx)
    im.save(path)


def header_png(tag, path):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = sans(34)
    tw = d.textlength(tag, font=f)
    logo = Image.open(os.path.join(ROOT, "assets", "logo_silver.png")).convert("RGBA")
    lw = 150
    logo = logo.resize((lw, int(logo.height * lw / logo.width)), Image.LANCZOS)
    bw = lw + 28 + tw + 64
    x0 = (W - bw) / 2
    y0 = 150
    bh = logo.height + 28
    d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=26, fill=(11, 10, 8, 170), outline=(0x7C, 0x64, 0x36, 255), width=2)
    im.alpha_composite(logo, (int(x0 + 32), int(y0 + 14)))
    d.text((x0 + 32 + lw + 28, y0 + bh / 2 - 22), tag, font=f, fill=WHITE + (255,))
    im.save(path)


def bg_card():
    im = Image.new("RGB", (W, H))
    px = im.load()
    top, bot = (0x14, 0x12, 0x0F), (0x0B, 0x0A, 0x08)
    for y in range(H):
        t = y / (H - 1)
        c = tuple(int(top[i] * (1 - t) + bot[i] * t) for i in range(3))
        for x in range(W):
            px[x, y] = c
    glow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(glow).ellipse([W * 0.35, -300, W * 1.25, 620], fill=70)
    glow = glow.filter(ImageFilter.GaussianBlur(220))
    im = Image.composite(Image.new("RGB", (W, H), GOLD), im, glow)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([44, 44, W - 44, H - 44], radius=26, outline=(0x7C, 0x64, 0x36), width=2)
    return im


def divider(d, y):
    cx = W // 2
    d.line([cx - 120, y, cx - 18, y], fill=GOLD, width=2)
    d.line([cx + 18, y, cx + 120, y], fill=GOLD, width=2)
    d.polygon([(cx, y - 9), (cx + 9, y), (cx, y + 9), (cx - 9, y)], fill=GOLD)


def end_card(sc, path):
    """Финальная плашка: логотип, 2–3 крупные строки (последняя золотом), подпись, контакты."""
    im = bg_card()
    d = ImageDraw.Draw(im)
    logo = Image.open(os.path.join(ROOT, "assets", "logo_silver.png")).convert("RGBA")
    lw = 520
    logo = logo.resize((lw, int(logo.height * lw / logo.width)), Image.LANCZOS)
    im.paste(logo, ((W - lw) // 2, 250), logo)
    y = 250 + logo.height + 90
    divider(d, y)
    y += 70
    big = sc["big"]
    for i, line in enumerate(big):
        size = 96
        f = serif(size)
        while d.textlength(line, font=f) > 900:
            size -= 4
            f = serif(size)
        col = GOLD if i == len(big) - 1 else WHITE
        d.text(((W - d.textlength(line, font=f)) / 2, y), line, font=f, fill=col)
        y += int(size * 1.22)
    y += 40
    f = sans(40)
    for line in sc.get("small", []):
        for l in wrap(d, line, f, 880):
            d.text(((W - d.textlength(l, font=f)) / 2, y), l, font=f, fill=WHITE)
            y += 58
        y += 12
    # контакты
    f = sans(34)
    box = [110, 1330, W - 110, 1480]
    d.rounded_rectangle(box, radius=24, outline=(0x7C, 0x64, 0x36), width=2)
    for i, line in enumerate(sc.get("contacts", [])):
        d.text(((W - d.textlength(line, font=f)) / 2, 1358 + i * 54), line, font=f, fill=GREY if i else WHITE)
    im.save(path, quality=95)


def sign_frames(sc, n):
    """Табличка на двери, слегка качается. Возвращает генератор кадров RGB."""
    base = bg_card()
    f1 = serif(92)
    plate = Image.new("RGBA", (860, 520), (0, 0, 0, 0))
    d = ImageDraw.Draw(plate)
    d.rounded_rectangle([10, 60, 850, 510], radius=36, fill=(0xEF, 0xE3, 0xC8, 255), outline=GOLD + (255,), width=8)
    d.rounded_rectangle([34, 84, 826, 486], radius=24, outline=(0x7C, 0x64, 0x36, 255), width=2)
    lines = sc["lines"]
    yy = 285 - len(lines) * 58
    for l in lines:
        size = 92
        f = f1
        while d.textlength(l, font=f) > 740:
            size -= 4
            f = serif(size)
        d.text(((860 - d.textlength(l, font=f)) / 2, yy), l, font=f, fill=(0x2A, 0x1E, 0x10, 255))
        yy += 116
    for i in range(n):
        t = i / FPS
        ang = 5.5 * math.exp(-t * 0.9) * math.sin(t * 5.0)
        fr = base.copy()
        d2 = ImageDraw.Draw(fr)
        big = Image.new("RGBA", (1400, 1400), (0, 0, 0, 0))
        db = ImageDraw.Draw(big)
        # шнурок от гвоздя (центр вращения 700,300) к углам таблички
        db.line([(700, 300), (700 - 330, 300 + 260)], fill=GOLD + (255,), width=5)
        db.line([(700, 300), (700 + 330, 300 + 260)], fill=GOLD + (255,), width=5)
        big.alpha_composite(plate, (700 - 430, 300 + 190))
        rot = big.rotate(ang, resample=Image.BICUBIC, center=(700, 300))
        fr.paste(rot, (W // 2 - 700, 520 - 300), rot)
        d2.ellipse([W // 2 - 14, 520 - 14, W // 2 + 14, 520 + 14], fill=GOLD)
        cap = sc.get("under")
        if cap:
            f = sans(44)
            d2.text(((W - d2.textlength(cap, font=f)) / 2, 1470), cap, font=f, fill=GREY)
        yield fr


def say_list(sc):
    """Реплики сцены: либо одна (voice + text), либо список say с разными голосами.
    Возвращает [(файл, текст, пауза_перед, длина)]."""
    if sc.get("say"):
        return [(l["voice"], l.get("text", ""), l.get("gap", 0.0 if k == 0 else 0.3), dur_of(l["voice"]))
                for k, l in enumerate(sc["say"])]
    if sc.get("voice"):
        return [(sc["voice"], sc.get("text", ""), 0.0, dur_of(sc["voice"]))]
    return []


def scene_clip(sc, i, tmp, header):
    pre, post = sc.get("pre", 0.25), sc.get("post", 0.45)
    lines = say_list(sc)
    caps, voices, t = [], [], pre
    for k, (vf, text, gap, vd) in enumerate(lines):
        t += gap
        voices.append((vf, t))
        if text:
            parts = chunks(text)
            total = sum(len(p) for p in parts)
            tt = t
            for j, p in enumerate(parts):
                dt = vd * len(p) / total
                png = os.path.join(tmp, "cap_%02d_%02d_%02d.png" % (i, k, j))
                caption_png(p, png)
                last = j == len(parts) - 1
                caps.append([png, tt, tt + dt + (0.25 if last else 0)])
                tt += dt
        t += vd
    for a, b in zip(caps, caps[1:]):  # титр не висит поверх следующего
        a[2] = min(a[2], b[1])
    for k, tt in enumerate(sc.get("titles", [])):  # титры без голоса, с плавным появлением
        png = os.path.join(tmp, "title_%02d_%02d.png" % (i, k))
        title_png(tt, png)
        caps.append([png, tt["t0"], tt["t1"], tt.get("fade", 0.5)])
    need = max(sc.get("min", 0), t + post)
    ss = sc.get("ss", 0.0)
    src = dur_of(sc["clip"]) - ss - sc.get("cut_end", 0.0)
    if sc.get("fixed"):
        need = sc["fixed"]
    freeze = sc.get("freeze_start", 0.0)  # стоп-кадр в начале (логотип стоит, потом оживает)
    factor = (need - freeze) / src
    factor_c = min(max(factor, 0.72), 1.45)
    hold = max(0.0, need - freeze - src * factor_c)
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", "%.3f" % ss, "-t", "%.3f" % src, "-i", sc["clip"]]
    ov = []
    if header and not sc.get("no_header"):
        ov.append((header, None, None))
    ov += caps
    for o in ov:
        if len(o) > 3:
            cmd += ["-loop", "1", "-framerate", str(FPS), "-t", "%.3f" % (need + 0.5), "-i", o[0]]
        else:
            cmd += ["-i", o[0]]
    fc = "[0:v]setpts=%.5f*PTS,fps=%d,scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,tpad=start_mode=clone:start_duration=%.3f:stop_mode=clone:stop_duration=%.3f[v0]" % (
        factor_c, FPS, W, H, W, H, freeze, hold + 0.2)
    last = "v0"
    for k, o in enumerate(ov):
        png, a, b = o[0], o[1], o[2]
        en = "" if a is None else ":enable='between(t,%.3f,%.3f)'" % (a, b)
        src_lbl = "%d:v" % (k + 1)
        if len(o) > 3:
            fd = o[3]
            fc += ";[%d:v]format=rgba,fade=t=in:st=%.3f:d=%.2f:alpha=1,fade=t=out:st=%.3f:d=%.2f:alpha=1[t%d]" % (
                k + 1, a, fd, b - fd, fd, k + 1)
            src_lbl = "t%d" % (k + 1)
        fc += ";[%s][%s]overlay=0:0%s[v%d]" % (last, src_lbl, en, k + 1)
        last = "v%d" % (k + 1)
    fades = []
    if sc.get("fade_in"):
        fades.append("fade=t=in:st=0:d=%.2f" % sc["fade_in"])
    if sc.get("fade_out"):
        fades.append("fade=t=out:st=%.3f:d=%.2f" % (need - sc["fade_out"], sc["fade_out"]))
    if fades:
        fc += ";[%s]%s[vf]" % (last, ",".join(fades))
        last = "vf"
    out = os.path.join(tmp, "sc_%02d.mp4" % i)
    part = out.replace(".mp4", ".part.mp4")
    cmd += ["-filter_complex", fc, "-map", "[%s]" % last, "-t", "%.3f" % need, "-an"] + ENC + [part]
    run(cmd)
    os.replace(part, out)
    return out, need, voices


def scene_card(sc, i, tmp):
    vdur = dur_of(sc["voice"]) if sc.get("voice") else 0.0
    pre, post = sc.get("pre", 0.35), sc.get("post", 0.8)
    need = max(sc.get("min", 0), pre + vdur + post)
    out = os.path.join(tmp, "sc_%02d.mp4" % i)
    part = out.replace(".mp4", ".part.mp4")
    fin = sc.get("fade_in", 0.35)
    if sc["card"] == "end":
        png = os.path.join(tmp, "card_%02d.jpg" % i)
        end_card(sc, png)
        vf = "format=yuv420p,loop=-1:1,trim=duration=%.3f,fade=t=in:st=0:d=%.2f" % (need, fin)
        if sc.get("fade_out"):
            vf += ",fade=t=out:st=%.3f:d=%.2f" % (need - sc["fade_out"], sc["fade_out"])
        run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", png, "-vf", vf, "-an"] + ENC + [part])
    else:
        n = int(round(need * FPS))
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H),
                              "-framerate", str(FPS), "-i", "-", "-vf", "fade=t=in:st=0:d=%.2f" % fin, "-an"] + ENC + [part],
                             stdin=subprocess.PIPE)
        for fr in sign_frames(sc, n):
            p.stdin.write(fr.tobytes())
        p.stdin.close()
        if p.wait() != 0:
            sys.exit("card encode failed")
    os.replace(part, out)
    return out, need, ([(sc["voice"], pre)] if sc.get("voice") else [])


def main():
    spec = json.load(open(sys.argv[1]))
    only_frames = "--frames" in sys.argv
    os.chdir(ROOT)
    tmp = os.path.join(ROOT, "tmp", spec["id"])
    os.makedirs(tmp, exist_ok=True)
    os.makedirs("out", exist_ok=True)
    header = None
    if spec.get("tag"):
        header = os.path.join(tmp, "header.png")
        header_png(spec["tag"], header)
    files, t, voices = [], 0.0, []
    for i, sc in enumerate(spec["scenes"]):
        if "clip" in sc:
            f, d, vs = scene_clip(sc, i, tmp, header)
        else:
            f, d, vs = scene_card(sc, i, tmp)
        voices += [(v, t + off) for v, off in vs]
        print("scene %d %-28s start %.2f dur %.2f" % (i, os.path.basename(sc.get("clip", sc.get("card", ""))), t, d))
        files.append(f)
        t += d
    total = t
    lst = os.path.join(tmp, "list.txt")
    open(lst, "w").write("".join("file '%s'\n" % f for f in files))
    silent = os.path.join(tmp, "silent.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent])
    if only_frames:
        return
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", silent]
    fc, labels = "", []
    for k, (v, start) in enumerate(voices):
        cmd += ["-i", v]
        ms = int(start * 1000)
        fc += "[%d:a]aresample=48000,aformat=channel_layouts=stereo,volume=%.2f,adelay=%d|%d[a%d];" % (
            k + 1, spec.get("voice_gain", 1.0), ms, ms, k)
        labels.append("[a%d]" % k)
    n = len(voices)
    if spec.get("music"):
        cmd += ["-stream_loop", "-1", "-ss", "%.2f" % spec.get("music_ss", 0), "-i", spec["music"]]
        fc += "[%d:a]aresample=48000,aformat=channel_layouts=stereo,atempo=%.3f,atrim=0:%.3f,volume=%.2f,afade=t=in:st=0:d=0.6,afade=t=out:st=%.3f:d=1.6[m];" % (
            n + 1, spec.get("music_tempo", 1.0), total, spec.get("music_gain", 0.16), total - 1.6)
        labels.append("[m]")
    fc += "%samix=inputs=%d:normalize=0:duration=longest,alimiter=limit=0.89,apad[mix]" % ("".join(labels), len(labels))
    out = os.path.join("out", spec["out"])
    part = out.replace(".mp4", ".part.mp4")
    cmd += ["-filter_complex", fc, "-map", "0:v", "-map", "[mix]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            "-t", "%.3f" % total, "-movflags", "+faststart", part]
    run(cmd)
    os.replace(part, out)
    run(["ffmpeg", "-v", "error", "-i", out, "-f", "null", "-"])
    print("OK %s %.2fs %.1f MB" % (out, dur_of(out), os.path.getsize(out) / 1e6))


if __name__ == "__main__":
    main()
