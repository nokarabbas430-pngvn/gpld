#!/usr/bin/env python3
"""
YouTube 1280x720 thumbnails — MASTER THUMBNAIL DESIGN SYSTEM
Sherlock Holmes cinematic mystery audiobook series.
Title (exact): Jack the Ripper's Notebook
"""
from __future__ import annotations

from pathlib import Path
import zipfile
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter

OUT = Path("/opt/cursor/artifacts/assets")
FONT = Path("/workspace/output/sherlock_demo_v5/fonts")
DEST = Path("/workspace/output/sherlock_demo_v5/thumbs_yt_master10")
DEST.mkdir(parents=True, exist_ok=True)

W, H = 1280, 720

GV = str(FONT / "GreatVibes-Regular.ttf")
ALLURA = str(FONT / "Allura-Regular.ttf")
ANTON = str(FONT / "Anton-Regular.ttf")
BEBAS = str(FONT / "BebasNeue-Regular.ttf")
OSB = str(FONT / "Oswald-Bold.ttf")
ARCH = str(FONT / "ArchivoBlack-Regular.ttf")
SAB = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
SAR = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"

WHITE = (255, 255, 255, 255)
IVORY = (255, 248, 235, 255)
YELLOW = (255, 214, 70, 255)
GOLD = (232, 196, 110, 255)
CYAN = (180, 220, 235, 255)
ORANGE = (242, 140, 40, 255)

TITLE = "Jack the Ripper's Notebook"  # exact — rendered as stacked caps
BRAND = "Sherlock Holmes"
SERIES_A = "HOLMES INVESTIGATES"
SERIES_B = "A SHERLOCK HOLMES CASE"
SERIES_C = "WHAT HOLMES SAW IN WHITECHAPEL"
SERIES_D = "THE VICTORIAN MURDER MYSTERY"
CREDIT = "A FULL-CAST MYSTERY AUDIOBOOK"
FULL = "FULL AUDIOBOOK"

ARTS = [
    OUT / f"noface_{i:02d}_{s}.jpg"
    for i, s in [
        (1, "notebook_alley"),
        (2, "closed_journal"),
        (3, "map_clues"),
        (4, "newspaper_desk"),
        (5, "lamp_empty_street"),
        (6, "gloves_notebook"),
        (7, "apothecary_book"),
        (8, "rain_pages"),
        (9, "magnifier_clues"),
        (10, "fog_doorway"),
    ]
]


def F(path, size):
    return ImageFont.truetype(path, size)


def bb(font, text):
    d = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    return d.textbbox((0, 0), text, font=font)


def wh(font, text):
    b = bb(font, text)
    return b[2] - b[0], b[3] - b[1]


def bot(font, text):
    return bb(font, text)[3]


def adv(font, text, gap):
    return bot(font, text) + gap


def fit(path, text, max_w, start, min_size=36):
    s = start
    while s > min_size:
        f = F(path, s)
        if wh(f, text)[0] <= max_w:
            return f
        s -= 2
    return F(path, min_size)


def ink(d, xy, text, font, fill, off=3):
    x, y = xy
    for dx, dy in [(off, off), (off + 1, off), (off, off + 1)]:
        d.text((x + dx, y + dy), text, font=font, fill=(0, 0, 0, 230))
    d.text((x, y), text, font=font, fill=fill)


def crop_16x9(im: Image.Image, focus: str) -> Image.Image:
    """Different crops of square art into 16:9 for uniqueness."""
    im = im.convert("RGB")
    sw, sh = im.size
    target_ratio = W / H
    # source square -> pick a horizontal band / side preference
    # First scale so height or width covers
    # We'll take a 16:9 window from an upscaled square with focus bias
    scale = max(W / sw, H / sh) * 1.15  # slight overscale for crop room
    nw, nh = int(sw * scale), int(sh * scale)
    big = im.resize((nw, nh), Image.Resampling.LANCZOS)
    # focus windows
    if focus == "left":
        x0 = 0
        y0 = (nh - H) // 3
    elif focus == "right":
        x0 = nw - W
        y0 = (nh - H) // 4
    elif focus == "top":
        x0 = (nw - W) // 2
        y0 = 0
    elif focus == "bottom":
        x0 = (nw - W) // 2
        y0 = nh - H
    elif focus == "center_low":
        x0 = (nw - W) // 2
        y0 = min(nh - H, int((nh - H) * 0.55))
    elif focus == "center_high":
        x0 = (nw - W) // 2
        y0 = max(0, int((nh - H) * 0.15))
    elif focus == "left_low":
        x0 = 0
        y0 = min(nh - H, int((nh - H) * 0.5))
    elif focus == "right_low":
        x0 = nw - W
        y0 = min(nh - H, int((nh - H) * 0.45))
    else:  # center
        x0 = (nw - W) // 2
        y0 = (nh - H) // 2
    x0 = max(0, min(x0, nw - W))
    y0 = max(0, min(y0, nh - H))
    return big.crop((x0, y0, x0 + W, y0 + H))


def grade(im: Image.Image, palette: str) -> Image.Image:
    a = np.array(im).astype(np.float32)
    if palette == "london_teal":
        a[..., 0] *= 0.82
        a[..., 1] *= 0.92
        a[..., 2] *= 1.05
        a = a * 0.92 + np.array([4, 12, 18])
    elif palette == "crime_brown":
        a[..., 2] *= 0.78
        a[..., 1] *= 0.9
        a[..., 0] *= 1.05
        a = a * 0.95 + np.array([18, 10, 4])
    elif palette == "murder_crimson":
        a[..., 0] = a[..., 0] * 1.08 + 8
        a[..., 1] *= 0.85
        a[..., 2] *= 0.8
        a = a * 0.9 + np.array([12, 2, 4])
    elif palette == "night_blue":
        a[..., 0] *= 0.75
        a[..., 1] *= 0.85
        a[..., 2] = a[..., 2] * 1.12 + 10
        a = a * 0.88 + np.array([2, 6, 20])
    elif palette == "mansion_green":
        a[..., 0] *= 0.78
        a[..., 1] = a[..., 1] * 1.02 + 6
        a[..., 2] *= 0.8
        a = a * 0.9 + np.array([4, 12, 6])
    elif palette == "amber_fog":
        a[..., 0] = a[..., 0] * 1.08 + 10
        a[..., 1] = a[..., 1] * 1.0 + 6
        a[..., 2] *= 0.72
        a = a * 0.93
    else:
        a = a * 0.95
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    out = ImageEnhance.Contrast(out).enhance(1.12)
    out = ImageEnhance.Color(out).enhance(0.92)
    return out


def darken_zone(im: Image.Image, mode: str, strength=0.78) -> Image.Image:
    a = np.array(im.convert("RGBA")).astype(np.float32)
    Hh, Ww = a.shape[:2]
    yy, xx = np.mgrid[0:Hh, 0:Ww]
    if mode == "left":
        fade = np.clip(1 - xx / (Ww * 0.55), 0, 1) ** 1.25
    elif mode == "right":
        fade = np.clip((xx - Ww * 0.4) / (Ww * 0.5), 0, 1) ** 1.2
    elif mode == "center":
        dist = np.sqrt(((xx - Ww / 2) / (Ww * 0.38)) ** 2 + ((yy - Hh * 0.4) / (Hh * 0.4)) ** 2)
        fade = np.clip(1.2 - dist, 0, 1) ** 1.4
    elif mode == "bottom_left":
        fade = (np.clip(1 - xx / (Ww * 0.6), 0, 1) * np.clip((yy - Hh * 0.25) / (Hh * 0.6), 0, 1)) ** 1.1
    else:
        fade = np.zeros((Hh, Ww))
    tint = np.array([6, 8, 10], np.float32)
    alpha = (fade * strength)[..., None]
    a[..., :3] = a[..., :3] * (1 - alpha) + tint * alpha
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def bottom_bar(im: Image.Image, h=56) -> Image.Image:
    a = np.array(im.convert("RGBA")).astype(np.float32)
    a[-h:, :, :3] *= 0.06
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def brand_script(d, y=28, size=78, font_path=GV, x=None, fill=IVORY):
    f = F(font_path, size)
    tw, _ = wh(f, BRAND)
    xx = ((W - tw) // 2) if x is None else x
    ink(d, (xx, y), BRAND, f, fill, 4)
    return y + adv(f, BRAND, 0)


def series_line(d, text, x, y, align="left", fill=YELLOW):
    f = F(SAB, 22)
    tw, _ = wh(f, text)
    if align == "center":
        xx = x - tw // 2
    elif align == "right":
        xx = x - tw
    else:
        xx = x
    ink(d, (xx, y), text, f, fill, 2)
    return y + adv(f, text, 0)


def title_stack(d, lines, sizes, font_path, x, y, max_w, align="left", gap=6, fill=WHITE):
    for line, sz in zip(lines, sizes):
        f = fit(font_path, line, max_w, sz, min_size=max(40, sz // 3))
        tw, _ = wh(f, line)
        if align == "left":
            xx = x
        elif align == "right":
            xx = x - tw
        else:
            xx = x - tw // 2
        ink(d, (xx, y), line, f, fill, 4)
        y += adv(f, line, gap)
    return y


def credit_bar(d, y=H - 40):
    f = F(SAB, 16)
    ink(d, (28, y), CREDIT, f, WHITE, 1)
    fr = F(SAB, 16)
    tw, _ = wh(fr, FULL)
    ink(d, (W - 28 - tw, y), FULL, fr, GOLD, 1)


def compose(art_idx, focus, palette, zone, layout_fn, desc):
    art = Image.open(ARTS[art_idx])
    base = crop_16x9(art, focus)
    base = grade(base, palette)
    base = darken_zone(base, zone)
    base = bottom_bar(base, 58)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    layout_fn(d)
    credit_bar(d)
    out = Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")
    # final size assert
    if out.size != (W, H):
        out = out.resize((W, H), Image.Resampling.LANCZOS)
    return out, desc


# ---------- 10 UNIQUE LAYOUTS ----------

def L01(d):
    # Layout A: script top, title left, Anton, JACK hero
    brand_script(d, 22, 82, GV)
    y = 120
    y = series_line(d, SERIES_A, 48, y) + 12
    title_stack(d, ["JACK THE", "RIPPER'S", "NOTEBOOK"], [92, 110, 128], ANTON, 48, y, 620, "left", 8, WHITE)


def L02(d):
    # Layout B: Allura brand, center-left, NOTEBOOK hero, cyan title
    brand_script(d, 18, 88, ALLURA)
    y = 115
    y = series_line(d, SERIES_B, 56, y, fill=GOLD) + 14
    title_stack(d, ["JACK THE", "RIPPER'S", "NOTEBOOK"], [78, 96, 140], ANTON, 56, y, 640, "left", 6, IVORY)


def L03(d):
    # Layout C: title left Bebas, script top-center
    brand_script(d, 20, 76, GV)
    y = 110
    y = series_line(d, SERIES_C, 44, y, fill=YELLOW) + 10
    title_stack(d, ["JACK THE", "RIPPER'S", "NOTEBOOK"], [100, 118, 118], BEBAS, 44, y, 580, "left", 10, WHITE)


def L04(d):
    # Layout D: centered
    brand_script(d, 24, 80, GV)
    y = 130
    y = series_line(d, SERIES_A, W // 2, y, align="center") + 16
    title_stack(d, ["JACK THE RIPPER'S", "NOTEBOOK"], [72, 118], ANTON, W // 2, y, 1100, "center", 10, IVORY)


def L05(d):
    # Right-side title (Layout C variant), Oswald
    brand_script(d, 22, 74, ALLURA, x=40)
    y = 115
    xr = W - 48
    y = series_line(d, SERIES_D, xr, y, align="right", fill=GOLD) + 12
    title_stack(d, ["JACK THE", "RIPPER'S", "NOTEBOOK"], [86, 104, 120], OSB, xr, y, 560, "right", 8, WHITE)


def L06(d):
    # Bottom-left endless-style: huge NOTEBOOK
    brand_script(d, 20, 78, GV)
    y = 340
    y = series_line(d, SERIES_A, 48, y) + 10
    title_stack(d, ["RIPPER'S", "NOTEBOOK"], [96, 150], ANTON, 48, y, 700, "left", 4, WHITE)


def L07(d):
    # Archivo black left, JACK hero word
    brand_script(d, 18, 84, ALLURA)
    y = 118
    y = series_line(d, SERIES_B, 50, y, fill=YELLOW) + 12
    title_stack(d, ["JACK", "THE RIPPER'S", "NOTEBOOK"], [148, 72, 88], ARCH, 50, y, 600, "left", 6, IVORY)


def L08(d):
    # Center alternating cream emphasis on NOTEBOOK
    brand_script(d, 22, 80, GV)
    y = 125
    y = series_line(d, SERIES_C, W // 2, y, align="center", fill=GOLD) + 14
    title_stack(d, ["JACK THE", "RIPPER'S", "NOTEBOOK"], [80, 92, 132], ANTON, W // 2, y, 1000, "center", 8, CYAN)


def L09(d):
    # Wide left stack tight hierarchy, pale yellow title
    brand_script(d, 16, 86, GV)
    y = 112
    y = series_line(d, SERIES_D, 42, y) + 12
    title_stack(d, ["JACK THE RIPPER'S", "NOTEBOOK"], [70, 124], BEBAS, 42, y, 700, "left", 8, YELLOW)


def L10(d):
    # Classic premium: left Anton balanced, ivory
    brand_script(d, 24, 82, ALLURA)
    y = 122
    y = series_line(d, SERIES_A, 52, y, fill=YELLOW) + 14
    title_stack(d, ["JACK THE", "RIPPER'S", "NOTEBOOK"], [96, 108, 130], ANTON, 52, y, 620, "left", 7, IVORY)


RECIPES = [
    # idx, focus, palette, zone, layout, desc
    (0, "left_low", "london_teal", "left", L01, "A: left Anton, JACK/RIPPER/NOTEBOOK, teal London"),
    (1, "center_low", "crime_brown", "left", L02, "B: Allura + NOTEBOOK hero 140pt, brown crime"),
    (2, "right", "murder_crimson", "left", L03, "C: Bebas left, crimson grade, map/clues art"),
    (3, "center", "amber_fog", "center", L04, "D: centered title, newspaper desk, amber fog"),
    (4, "right_low", "night_blue", "right", L05, "C-right: Oswald right stack, night blue street"),
    (5, "bottom", "crime_brown", "bottom_left", L06, "Endless: bottom-left NOTEBOOK 150pt, gloves"),
    (6, "left", "mansion_green", "left", L07, "JACK 148pt Archivo hero, green mansion grade"),
    (7, "center_high", "night_blue", "center", L08, "Center cyan title, rain pages"),
    (8, "left_low", "london_teal", "left", L09, "Yellow Bebas 2-line, magnifier clues"),
    (9, "center_low", "amber_fog", "left", L10, "Classic ivory Anton, fog doorway"),
]


def main():
    finals = []
    diffs = []
    for i, (ai, focus, pal, zone, layout, desc) in enumerate(RECIPES, 1):
        out, _ = compose(ai, focus, pal, zone, layout, desc)
        name = f"thumb_yt_{i:02d}.jpg"
        out.save(OUT / name, quality=95)
        out.save(DEST / name, quality=95)
        finals.append(OUT / name)
        diffs.append(f"{i}. {desc} | {W}x{H}")
        print("OK", i, out.size, desc)

    # contact sheet 5x2 of 16:9 thumbs
    cols, rows = 5, 2
    tw, th = 384, 216
    sheet = Image.new("RGB", (cols * tw + 24, rows * th + 24), (8, 8, 10))
    for idx, p in enumerate(finals):
        r, c = divmod(idx, cols)
        sheet.paste(Image.open(p).resize((tw - 6, th - 6), Image.Resampling.LANCZOS), (12 + c * tw + 3, 12 + r * th + 3))
    sheet.save(OUT / "thumbs_yt_master10_contact.jpg", quality=92)
    sheet.save(DEST / "thumbs_yt_master10_contact.jpg", quality=92)

    (DEST / "DIFFS.txt").write_text("\n".join(diffs) + "\n")
    (OUT / "thumbs_yt_master10_DIFFS.txt").write_text("\n".join(diffs) + "\n")

    # also save master prompt for series reuse
    (DEST / "MASTER_SYSTEM_APPLIED.txt").write_text(
        "Applied MASTER THUMBNAIL DESIGN SYSTEM for Jack the Ripper's Notebook (exact title).\n"
        "1280x720, script brand, condensed title, yellow series, black credit bar, unique crops/grades/layouts.\n"
    )

    zf = "/workspace/output/sherlock_demo_v5/thumbs_yt_master10.zip"
    with zipfile.ZipFile(zf, "w") as z:
        for p in sorted(DEST.glob("thumb_yt_*.jpg")):
            z.write(p, p.name)
        z.write(DEST / "thumbs_yt_master10_contact.jpg", "thumbs_yt_master10_contact.jpg")
        z.write(DEST / "DIFFS.txt", "DIFFS.txt")
        z.write(DEST / "MASTER_SYSTEM_APPLIED.txt", "MASTER_SYSTEM_APPLIED.txt")
    print("ZIP", zf)


if __name__ == "__main__":
    main()
