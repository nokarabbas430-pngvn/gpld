#!/usr/bin/env python3
"""Rebuild competitor-layout covers with LARGE readable type, no overlaps."""
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from pathlib import Path
import zipfile

OUT = Path('/opt/cursor/artifacts/assets')
FONT = Path('/workspace/output/sherlock_demo_v5/fonts')
DEST = Path('/workspace/output/sherlock_demo_v5/covers_comp_text10')
DEST.mkdir(parents=True, exist_ok=True)

arts = [OUT / f'noface_{i:02d}_{s}.jpg' for i, s in [
    (1, 'notebook_alley'), (2, 'closed_journal'), (3, 'map_clues'), (4, 'newspaper_desk'),
    (5, 'lamp_empty_street'), (6, 'gloves_notebook'), (7, 'apothecary_book'), (8, 'rain_pages'),
    (9, 'magnifier_clues'), (10, 'fog_doorway'),
]]

GV = str(FONT / 'GreatVibes-Regular.ttf')
OSB = str(FONT / 'Oswald-Bold.ttf')
PFB = str(FONT / 'PlayfairDisplay-Bold.ttf')
PFR = str(FONT / 'PlayfairDisplay-Regular.ttf')
CIB = str(FONT / 'Cinzel-Bold.ttf')
CIR = str(FONT / 'Cinzel-Regular.ttf')
LSB = '/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf'
LSR = '/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf'
LSI = '/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf'
NSB = '/usr/share/fonts/truetype/noto/NotoSerifDisplay-Bold.ttf'
NSI = '/usr/share/fonts/truetype/noto/NotoSerifDisplay-Italic.ttf'
SAB = '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'
SAR = '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'

GOLD = (220, 185, 95, 255)
GOLD2 = (200, 160, 75, 255)
CREAM = (248, 240, 220, 255)
WHITE = (252, 250, 245, 255)
RED = (190, 45, 45, 255)
TEAL_DARK = (4, 10, 14)

W = H = 1024
TAG = 'What Holmes Saw in Whitechapel'
FULL = 'FULL AUDIOBOOK'


def F(path, size):
    return ImageFont.truetype(path, size)


def bbox(font, text):
    d = ImageDraw.Draw(Image.new('RGBA', (8, 8)))
    return d.textbbox((0, 0), text, font=font)


def size_of(font, text):
    b = bbox(font, text)
    return b[2] - b[0], b[3] - b[1]


def bottom_ext(font, text):
    """How far glyphs extend below the draw origin (PIL bbox bottom)."""
    return bbox(font, text)[3]


def line_advance(font, text, gap):
    """Advance origin so next line cannot collide with this line's glyphs."""
    return bottom_ext(font, text) + gap


def shadow(d, xy, text, font, fill, off=3, scol=(0, 0, 0, 230)):
    x, y = xy
    for dx, dy in [(off, off), (off + 1, off), (off, off + 1), (off + 2, off + 1)]:
        d.text((x + dx, y + dy), text, font=font, fill=scol)
    d.text((x, y), text, font=font, fill=fill)


def fit_font(path, text, max_w, start, min_size=40):
    s = start
    while s > min_size:
        f = F(path, s)
        if size_of(f, text)[0] <= max_w:
            return f, s
        s -= 2
    return F(path, min_size), min_size


def panel(img, box, strength=0.75):
    a = np.array(img.convert('RGBA')).astype(np.float32)
    Hh, Ww = a.shape[:2]
    x0, y0, x1, y1 = box
    yy, xx = np.mgrid[0:Hh, 0:Ww]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    rx, ry = max((x1 - x0) / 2, 1), max((y1 - y0) / 2, 1)
    dist = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    wgt = np.clip(1.25 - dist, 0, 1) ** 1.6
    tint = np.array(TEAL_DARK, np.float32)
    alpha = (wgt * strength)[..., None]
    a[..., :3] = a[..., :3] * (1 - alpha) + tint * alpha
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')


def bottom_banner(img, h=150, strength=0.9):
    a = np.array(img.convert('RGBA')).astype(np.float32)
    Hh, Ww = a.shape[:2]
    yy = np.linspace(0, 1, Hh)[:, None]
    band = np.clip((yy - (1 - h / Hh)) / (h / Hh), 0, 1)[..., None]
    a[..., :3] = a[..., :3] * (1 - band * strength)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')


def rule_with_diamond(d, x0, x1, y, color=GOLD, thick=2):
    mid = (x0 + x1) // 2
    d.line([(x0, y), (mid - 10, y)], fill=color, width=thick)
    d.line([(mid + 10, y), (x1, y)], fill=color, width=thick)
    s = 5
    d.polygon([(mid, y - s), (mid + s, y), (mid, y + s), (mid - s, y)], fill=color)


def ornate_rules(d, cx, y, half=200, color=GOLD, thick=2):
    d.line([(cx - half, y), (cx - 14, y)], fill=color, width=thick)
    d.line([(cx + 14, y), (cx + half, y)], fill=color, width=thick)
    d.ellipse([cx - 6, y - 6, cx + 6, y + 6], outline=color, width=thick)


def audio_crime_box(d, x, y, font_size=22):
    f = F(SAB, font_size)
    text = 'AUDIO CRIME'
    tw, th = size_of(f, text)
    pad_x, pad_y = 16, 10
    box = [x, y, x + tw + pad_x * 2, y + th + pad_y * 2]
    d.rectangle(box, outline=GOLD, width=3)
    d.rectangle([box[0] + 4, box[1] + 4, box[2] - 4, box[3] - 4], outline=GOLD2, width=1)
    d.rectangle([box[0] + 6, box[1] + 6, box[2] - 6, box[3] - 6], fill=(6, 8, 10, 235))
    d.text((x + pad_x, y + pad_y - 2), text, font=f, fill=GOLD)
    return box[3], box[2] - box[0]


def audio_crime_circle(d, cx, cy, r=62):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(5, 5, 5, 245), outline=WHITE, width=3)
    f1 = F(SAB, 16)
    f2 = F(SAB, 20)
    tw, _ = size_of(f1, 'AUDIO')
    d.text((cx - tw // 2, cy - 28), 'AUDIO', font=f1, fill=WHITE)
    tw2, _ = size_of(f2, 'CRIME')
    d.text((cx - tw2 // 2, cy - 4), 'CRIME', font=f2, fill=RED)
    d.ellipse([cx - 5, cy + r - 2, cx + 5, cy + r + 16], fill=RED)
    return cy + r


def backplate(d, x, y, tw, th, pad=14, fill=(0, 0, 0, 170)):
    """Soft dark plate behind a line for contrast on busy art."""
    d.rectangle([x - pad, y - pad // 2, x + tw + pad, y + th + pad], fill=fill)


def draw_title_stack(d, lines, font_path, x, y, max_w, start_size, fill, align='left', gap=26, min_size=48):
    """Draw stacked title with collision-safe leading; returns next y (clear of glyphs)."""
    for line in lines:
        f, _ = fit_font(font_path, line, max_w, start_size, min_size=min_size)
        tw, _ = size_of(f, line)
        if align == 'left':
            xx = x
        elif align == 'right':
            xx = x - tw
        else:
            xx = x - tw // 2
        shadow(d, (xx, y), line, f, fill, 4)
        y += line_advance(f, line, gap)
    return y


def draw_tag(d, text, font, x, y, fill=WHITE, align='left', plate=True):
    tw, th = size_of(font, text)
    if align == 'center':
        xx = x - tw // 2
    elif align == 'right':
        xx = x - tw
    else:
        xx = x
    if plate:
        backplate(d, xx, y, tw, bottom_ext(font, text), pad=16, fill=(0, 0, 0, 185))
    shadow(d, (xx, y), text, font, fill, 3)
    return y + line_advance(font, text, 0)


# ---------- RECIPES ----------

def recipe_01_ref1_left(base):
    img = panel(base, (0, 0, 620, 820), 0.8)
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    x0 = 40
    y = 32
    yb, bw = audio_crime_box(d, x0, y, 24)
    cx, cy, r = x0 + bw + 52, 56, 34
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=GOLD, width=3)
    d.ellipse([cx - 10, cy - 12, cx + 10, cy + 8], outline=GOLD, width=2)
    y = yb + 26

    f = F(GV, 80)
    shadow(d, (x0, y), 'Sherlock Holmes', f, WHITE, 4)
    y += line_advance(f, 'Sherlock Holmes', 26)

    f = F(CIR, 26)
    t = 'HOLMES INVESTIGATES'
    tw, _ = size_of(f, t)
    rule_with_diamond(d, x0, x0 + max(tw, 340), y, GOLD, 2)
    y += 16
    shadow(d, (x0, y), t, f, GOLD, 2)
    y += line_advance(f, t, 14)
    rule_with_diamond(d, x0, x0 + max(tw, 340), y, GOLD, 2)
    y += 30

    # Keep stack in fog zone (above notebook) — slightly smaller but still large, wider gaps
    y = draw_title_stack(d, ['JACK THE', "RIPPER'S", 'NOTEBOOK'], OSB, x0, y, 540, 108, CREAM, 'left', gap=32, min_size=72)
    y += 22
    f = F(LSB, 36)
    y = draw_tag(d, TAG, f, x0, y, WHITE, 'left', False) + 40

    f = F(CIB, 32)
    tw, _ = size_of(f, FULL)
    ornate_rules(d, x0 + tw // 2, y, half=tw // 2 + 40, color=GOLD, thick=2)
    y += 18
    shadow(d, (x0, y), FULL, f, GOLD, 3)
    y += line_advance(f, FULL, 14)
    ornate_rules(d, x0 + tw // 2, y, half=tw // 2 + 40, color=GOLD, thick=2)
    return Image.alpha_composite(img, ov).convert('RGB'), (
        'Ref1 left: Oswald ~120pt cream, safe gaps, tag 34pt, FULL 32pt — no overlap'
    )


def recipe_02_ref2_maritim(base):
    img = panel(base, (40, 0, 984, 380), 0.68)
    img = panel(img, (680, 280, 1010, 560), 0.52)
    img = panel(img, (140, 850, 884, 1020), 0.82)
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    f = F(CIB, 76)
    t = 'SHERLOCK HOLMES'
    tw, _ = size_of(f, t)
    y = 36
    shadow(d, ((W - tw) // 2, y), t, f, GOLD, 4)
    y += line_advance(f, t, 28)

    # Title as two clear lines (readable size)
    for line, sz in [("JACK THE RIPPER'S", 40), ('NOTEBOOK', 40)]:
        f = F(CIR, sz)
        tw, _ = size_of(f, line)
        shadow(d, ((W - tw) // 2, y), line, f, GOLD2, 3)
        y += line_advance(f, line, 18)
    ornate_rules(d, W // 2, y, half=140, color=GOLD, thick=2)

    f = F(CIB, 92)
    tw, _ = size_of(f, '1888')
    shadow(d, (W - 52 - tw, 360), '1888', f, GOLD, 4)
    f = F(CIB, 30)
    tw2, _ = size_of(f, 'WHITECHAPEL')
    shadow(d, (W - 52 - tw2, 360 + line_advance(F(CIB, 92), '1888', 8)), 'WHITECHAPEL', f, GOLD2, 3)

    cx, cy = W // 2, 888
    d.ellipse([cx - 38, cy - 38, cx + 38, cy + 38], outline=GOLD, width=3)
    f = F(CIB, 32)
    tw, _ = size_of(f, FULL)
    shadow(d, ((W - tw) // 2, 942), FULL, f, GOLD, 3)
    return Image.alpha_composite(img, ov).convert('RGB'), (
        'Ref2 Maritim: Cinzel 76pt brand + 40pt 2-line title, big 1888, FULL 32pt'
    )


def recipe_03_ref3_desk_center(base):
    img = panel(base, (60, 0, 964, 460), 0.78)
    img = panel(img, (160, 870, 864, 1024), 0.82)
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    f = F(PFB, 74)
    t = 'Sherlock Holmes'
    tw, _ = size_of(f, t)
    y = 40
    shadow(d, ((W - tw) // 2, y), t, f, GOLD, 4)
    y += line_advance(f, t, 28)

    for line in ["JACK THE RIPPER'S", 'NOTEBOOK']:
        f, _ = fit_font(OSB, line, 900, 64, min_size=48)
        tw, _ = size_of(f, line)
        rule_with_diamond(d, (W - tw) // 2 - 24, (W + tw) // 2 + 24, y, GOLD, 2)
        y += 18
        shadow(d, ((W - tw) // 2, y), line, f, GOLD, 3)
        y += line_advance(f, line, 22)

    f = F(NSI, 36)
    y = draw_tag(d, TAG, f, W // 2, y + 8, CREAM, 'center', True)

    f = F(LSB, 34)
    tw, _ = size_of(f, FULL)
    yb = 948
    ornate_rules(d, W // 2, yb - 16, half=tw // 2 + 44, color=GOLD, thick=2)
    shadow(d, ((W - tw) // 2, yb), FULL, f, GOLD, 3)
    return Image.alpha_composite(img, ov).convert('RGB'), (
        'Ref3 center: Playfair 74pt + Oswald gold title ~64pt + tag 34pt + FULL 34pt'
    )


def recipe_04_ref4_center_cream(base):
    img = panel(base, (50, 0, 974, 560), 0.74)
    img = panel(img, (140, 870, 884, 1024), 0.84)
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    audio_crime_box(d, 36, 28, 24)

    f = F(GV, 84)
    tw, _ = size_of(f, 'Sherlock Holmes')
    y = 95
    shadow(d, ((W - tw) // 2, y), 'Sherlock Holmes', f, CREAM, 4)
    y += line_advance(f, 'Sherlock Holmes', 24)

    f = F(LSB, 28)
    t = 'WHITECHAPEL 1888'
    tw, _ = size_of(f, t)
    mid = y + bottom_ext(f, t) // 2
    d.line([((W - tw) // 2 - 70, mid), ((W - tw) // 2 - 14, mid)], fill=CREAM, width=2)
    d.line([((W + tw) // 2 + 14, mid), ((W + tw) // 2 + 70, mid)], fill=CREAM, width=2)
    shadow(d, ((W - tw) // 2, y), t, f, GOLD, 2)
    y += line_advance(f, t, 30)

    y = draw_title_stack(
        d, ['JACK THE', "RIPPER'S", 'NOTEBOOK'], PFB, W // 2, y, 780, 82, CREAM, 'center', gap=26, min_size=58
    )
    y += 14
    f = F(LSB, 36)
    y = draw_tag(d, TAG, f, W // 2, y, WHITE, 'center', True)

    f = F(LSB, 36)
    tw, _ = size_of(f, FULL)
    yb = 945
    ornate_rules(d, W // 2, yb - 14, half=tw // 2 + 50, color=CREAM, thick=2)
    shadow(d, ((W - tw) // 2, yb), FULL, f, CREAM, 3)
    return Image.alpha_composite(img, ov).convert('RGB'), (
        'Ref4 cream: script 84pt, Playfair ~82pt stack, tag 34pt, FULL 36pt'
    )


def recipe_05_ref5_split(base):
    img = panel(base, (0, 0, 620, 700), 0.78)
    img = bottom_banner(img, 210, 0.94)
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    f = F(GV, 74)
    tw, _ = size_of(f, 'Sherlock Holmes')
    y = 36
    shadow(d, ((W - tw) // 2, y), 'Sherlock Holmes', f, WHITE, 4)
    mid = y + bottom_ext(f, 'Sherlock Holmes') // 2
    d.line([((W - tw) // 2 - 80, mid), ((W - tw) // 2 - 16, mid)], fill=WHITE, width=2)
    d.line([((W + tw) // 2 + 16, mid), ((W + tw) // 2 + 80, mid)], fill=WHITE, width=2)
    y += line_advance(f, 'Sherlock Holmes', 30)
    x0 = 40

    y = draw_title_stack(d, ['JACK THE', "RIPPER'S", 'NOTEBOOK'], PFB, x0, y, 540, 90, CREAM, 'left', gap=28, min_size=64)
    y += 10
    d.line([(x0, y), (x0 + 140, y)], fill=RED, width=4)
    y += 22
    f = F(LSB, 34)
    y = draw_tag(d, TAG, f, x0, y, WHITE, 'left', True)

    audio_crime_circle(d, 920, 88, 66)
    # keep bottom badge clear of FULL text — shift left lower into banner
    audio_crime_circle(d, 90, 930, 56)

    f = F(LSB, 40)
    tw, _ = size_of(f, FULL)
    shadow(d, ((W - tw) // 2, 860), FULL, f, WHITE, 3)
    f = F(SAB, 22)
    t = 'UNABRIDGED  ·  HISTORICAL  ·  CHILLING'
    tw, _ = size_of(f, t)
    shadow(d, ((W - tw) // 2, 920), t, f, CREAM, 2)
    f = F(SAB, 20)
    shadow(d, (720, 970), 'CASE FILE: 1888', f, WHITE, 2)
    return Image.alpha_composite(img, ov).convert('RGB'), (
        'Ref5 split: Playfair ~90pt left, tag 32pt, banner FULL 40pt on deep black'
    )


def recipe_06_ref1_upper(base):
    img = panel(base, (0, 0, 620, 680), 0.82)
    img = panel(img, (160, 870, 864, 1024), 0.82)
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    x0 = 40
    audio_crime_box(d, x0, 28, 24)
    y = 100
    f = F(GV, 76)
    shadow(d, (x0, y), 'Sherlock Holmes', f, WHITE, 4)
    y += line_advance(f, 'Sherlock Holmes', 22)
    f = F(CIR, 28)
    shadow(d, (x0, y), 'WHITECHAPEL 1888', f, GOLD, 2)
    y += line_advance(f, 'WHITECHAPEL 1888', 28)

    y = draw_title_stack(d, ['JACK THE', "RIPPER'S", 'NOTEBOOK'], OSB, x0, y, 520, 112, WHITE, 'left', gap=28, min_size=72)
    y += 16
    f = F(LSB, 34)
    y = draw_tag(d, TAG, f, x0, y, CREAM, 'left', True)

    f = F(CIB, 34)
    tw, _ = size_of(f, FULL)
    ornate_rules(d, W // 2, 928, half=tw // 2 + 40, color=GOLD, thick=2)
    shadow(d, ((W - tw) // 2, 944), FULL, f, GOLD, 3)
    return Image.alpha_composite(img, ov).convert('RGB'), (
        'Ref1 upper: Oswald ~112pt white left, tag 32pt, FULL 34pt bottom-center'
    )


def recipe_07_right_heavy(base):
    img = panel(base, (440, 0, 1024, 760), 0.8)
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    audio_crime_box(d, W - 48 - 220, 28, 24)

    f = F(CIB, 100)
    shadow(d, (40, 100), '1888', f, GOLD, 4)
    yL = 100 + line_advance(f, '1888', 10)
    f = F(CIR, 30)
    shadow(d, (40, yL), 'WHITECHAPEL', f, GOLD2, 3)

    xr = W - 48
    y = 105
    f = F(GV, 72)
    tw, _ = size_of(f, 'Sherlock Holmes')
    shadow(d, (xr - tw, y), 'Sherlock Holmes', f, CREAM, 4)
    y += line_advance(f, 'Sherlock Holmes', 32)

    y = draw_title_stack(
        d, ['JACK THE', "RIPPER'S", 'NOTEBOOK'], CIB, xr, y, 500, 68, GOLD, 'right', gap=28, min_size=52
    )
    y += 18
    f = F(LSI, 32)
    y = draw_tag(d, TAG, f, xr, y, CREAM, 'right', True)

    f = F(CIR, 30)
    tw, _ = size_of(f, FULL)
    shadow(d, (xr - tw, 945), FULL, f, GOLD, 3)
    return Image.alpha_composite(img, ov).convert('RGB'), (
        'Right-heavy: 1888 left, script+Cinzel title with safe gaps, tag 30pt'
    )


def recipe_08_banner_focus(base):
    img = panel(base, (60, 10, 964, 460), 0.72)
    img = bottom_banner(img, 220, 0.95)
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    audio_crime_circle(d, 78, 78, 62)

    f = F(GV, 78)
    tw, _ = size_of(f, 'Sherlock Holmes')
    y = 60
    shadow(d, ((W - tw) // 2, y), 'Sherlock Holmes', f, WHITE, 4)
    y += line_advance(f, 'Sherlock Holmes', 28)

    for line in ["JACK THE RIPPER'S", 'NOTEBOOK']:
        f, _ = fit_font(PFB, line, 880, 76, min_size=56)
        tw, _ = size_of(f, line)
        shadow(d, ((W - tw) // 2, y), line, f, CREAM, 4)
        y += line_advance(f, line, 22)

    f = F(LSB, 34)
    y = draw_tag(d, TAG, f, W // 2, y + 10, WHITE, 'center', True)

    d.line([(60, 840), (964, 840)], fill=RED, width=4)
    f = F(LSB, 44)
    tw, _ = size_of(f, FULL)
    shadow(d, ((W - tw) // 2, 860), FULL, f, WHITE, 3)
    f = F(SAB, 22)
    t = 'UNABRIDGED  ·  HISTORICAL  ·  CHILLING'
    tw, _ = size_of(f, t)
    shadow(d, ((W - tw) // 2, 925), t, f, CREAM, 2)
    f = F(SAB, 20)
    shadow(d, (700, 975), 'LONDON, ENGLAND', f, WHITE, 2)
    return Image.alpha_composite(img, ov).convert('RGB'), (
        'Banner focus: Playfair ~76pt, tag 32pt, FULL 44pt on deep banner'
    )


def recipe_09_center_badge(base):
    img = panel(base, (50, 0, 974, 480), 0.76)
    img = panel(img, (680, 360, 1010, 600), 0.5)
    img = panel(img, (160, 870, 864, 1024), 0.8)
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    audio_crime_box(d, 32, 26, 24)

    f = F(PFB, 72)
    tw, _ = size_of(f, 'Sherlock Holmes')
    y = 105
    shadow(d, ((W - tw) // 2, y), 'Sherlock Holmes', f, GOLD, 4)
    y += line_advance(f, 'Sherlock Holmes', 28)

    for line in ["JACK THE RIPPER'S", 'NOTEBOOK']:
        f, _ = fit_font(OSB, line, 900, 60, min_size=46)
        tw, _ = size_of(f, line)
        shadow(d, ((W - tw) // 2, y), line, f, GOLD, 3)
        y += line_advance(f, line, 20)

    f = F(NSI, 36)
    y = draw_tag(d, TAG, f, W // 2, y + 12, CREAM, 'center', True)

    f = F(CIB, 60)
    tw, _ = size_of(f, '1888')
    shadow(d, (W - 48 - tw, 440), '1888', f, GOLD, 3)
    f2 = F(CIR, 26)
    tw2, _ = size_of(f2, 'WHITECHAPEL')
    shadow(d, (W - 48 - tw2, 440 + line_advance(f, '1888', 8)), 'WHITECHAPEL', f2, GOLD2, 2)

    f = F(LSB, 34)
    tw, _ = size_of(f, FULL)
    shadow(d, ((W - tw) // 2, 948), FULL, f, GOLD, 3)
    return Image.alpha_composite(img, ov).convert('RGB'), (
        'Center+badge: Playfair 72pt + Oswald gold title ~60pt + tag 34pt + FULL 34pt'
    )


def recipe_10_split_lr(base):
    img = panel(base, (0, 0, 520, 420), 0.76)
    img = panel(img, (460, 40, 1024, 600), 0.68)
    img = panel(img, (140, 870, 884, 1024), 0.82)
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    audio_crime_box(d, 36, 32, 24)

    f = F(GV, 74)
    shadow(d, (36, 100), 'Sherlock Holmes', f, CREAM, 4)
    yL = 100 + line_advance(f, 'Sherlock Holmes', 12)
    f = F(LSB, 26)
    shadow(d, (36, yL), 'WHITECHAPEL 1888', f, GOLD, 2)

    xr = W - 48
    y = 120
    y = draw_title_stack(
        d, ['JACK THE', "RIPPER'S", 'NOTEBOOK'], PFB, xr, y, 520, 78, CREAM, 'right', gap=26, min_size=56
    )
    y += 18
    f = F(LSI, 32)
    y = draw_tag(d, TAG, f, xr, y, WHITE, 'right', True)

    f = F(LSB, 36)
    tw, _ = size_of(f, FULL)
    ornate_rules(d, W // 2, 925, half=tw // 2 + 44, color=CREAM, thick=2)
    shadow(d, ((W - tw) // 2, 942), FULL, f, CREAM, 3)
    return Image.alpha_composite(img, ov).convert('RGB'), (
        'L/R split: left script, right Playfair ~78pt, tag 30pt, FULL 36pt'
    )


recipes = [
    recipe_01_ref1_left,
    recipe_02_ref2_maritim,
    recipe_03_ref3_desk_center,
    recipe_04_ref4_center_cream,
    recipe_05_ref5_split,
    recipe_06_ref1_upper,
    recipe_07_right_heavy,
    recipe_08_banner_focus,
    recipe_09_center_badge,
    recipe_10_split_lr,
]


def main():
    diffs = []
    finals = []
    for i, (art, recipe) in enumerate(zip(arts, recipes), 1):
        base = Image.open(art).convert('RGBA')
        if base.size != (1024, 1024):
            base = base.resize((1024, 1024), Image.Resampling.LANCZOS)
        out, desc = recipe(base)
        name = f'cover_comp_{i:02d}.jpg'
        out.save(OUT / name, quality=95)
        out.save(DEST / name, quality=95)
        finals.append(OUT / name)
        diffs.append((i, desc))
        print('OK', i, desc[:90])

    cols, rows = 5, 2
    thumb = 360
    sheet = Image.new('RGB', (cols * thumb + 20, rows * thumb + 20), (12, 12, 14))
    for idx, p in enumerate(finals):
        r, c = divmod(idx, cols)
        sheet.paste(
            Image.open(p).resize((thumb - 8, thumb - 8), Image.Resampling.LANCZOS),
            (10 + c * thumb + 4, 10 + r * thumb + 4),
        )
    sheet.save(OUT / 'comp_text10_contact_sheet.jpg', quality=92)
    sheet.save(DEST / 'comp_text10_contact_sheet.jpg', quality=92)

    notes = '\n'.join([f'{i}. {d}' for i, d in diffs]) + '\n'
    (OUT / 'comp_text10_DIFFS.txt').write_text(notes)
    (DEST / 'DIFFS.txt').write_text(notes)

    zf = '/workspace/output/sherlock_demo_v5/covers_comp_text10.zip'
    with zipfile.ZipFile(zf, 'w') as z:
        for p in sorted(DEST.glob('cover_comp_*.jpg')):
            z.write(p, p.name)
        z.write(DEST / 'comp_text10_contact_sheet.jpg', 'comp_text10_contact_sheet.jpg')
        z.write(DEST / 'DIFFS.txt', 'DIFFS.txt')
    print('ZIP', zf)
    for i, d in diffs:
        print(f'{i}: {d}')


if __name__ == '__main__':
    main()
