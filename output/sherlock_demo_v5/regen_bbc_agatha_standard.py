#!/usr/bin/env python3
"""
Regenerate 10 no-face covers using Agatha Christie BBC Audio Crime standards
from Drive folder refs (15 square + 15 YouTube pairs):

  - Top: brand chip + CRIME pill
  - Large white script author
  - Small series line (HOLMES INVESTIGATES / etc.)
  - MASSIVE condensed sans title (Anton/Oswald/ArchivoBlack), often last-word bigger
  - Clear tagline; bottom black bar with FULL AUDIOBOOK
  - Collision-safe leading; dark panels for contrast
  - Varied placements; title-related wording only; no faces
"""
from __future__ import annotations

from pathlib import Path
import zipfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path("/opt/cursor/artifacts/assets")
FONT = Path("/workspace/output/sherlock_demo_v5/fonts")
DEST = Path("/workspace/output/sherlock_demo_v5/covers_bbc_agatha10")
DEST.mkdir(parents=True, exist_ok=True)

arts = [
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

GV = str(FONT / "GreatVibes-Regular.ttf")
ALLURA = str(FONT / "Allura-Regular.ttf")
ANTON = str(FONT / "Anton-Regular.ttf")
ARCH = str(FONT / "ArchivoBlack-Regular.ttf")
BEBAS = str(FONT / "BebasNeue-Regular.ttf")
OSB = str(FONT / "Oswald-Bold.ttf")
PFB = str(FONT / "PlayfairDisplay-Bold.ttf")
CIB = str(FONT / "Cinzel-Bold.ttf")
CIR = str(FONT / "Cinzel-Regular.ttf")
LSB = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
LSR = "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"
LSI = "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf"
SAB = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
SAR = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"

GOLD = (220, 185, 95, 255)
GOLD2 = (200, 160, 75, 255)
CREAM = (248, 240, 220, 255)
WHITE = (252, 250, 245, 255)
YELLOW = (236, 210, 110, 255)
ORANGE = (232, 140, 48, 255)
RED = (190, 45, 45, 255)
TEAL_DARK = (4, 10, 14)

W = H = 1024
TAG = "What Holmes Saw in Whitechapel"
FULL = "FULL AUDIOBOOK"
SERIES = "HOLMES INVESTIGATES"
SERIES2 = "A SHERLOCK HOLMES MYSTERY"
CREDIT = "A FULL-CAST MYSTERY AUDIOBOOK"


def F(path, size):
    return ImageFont.truetype(path, size)


def bbox(font, text):
    d = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    return d.textbbox((0, 0), text, font=font)


def size_of(font, text):
    b = bbox(font, text)
    return b[2] - b[0], b[3] - b[1]


def bottom_ext(font, text):
    return bbox(font, text)[3]


def line_advance(font, text, gap):
    return bottom_ext(font, text) + gap


def shadow(d, xy, text, font, fill, off=3, scol=(0, 0, 0, 235)):
    x, y = xy
    for dx, dy in [(off, off), (off + 1, off), (off, off + 1), (off + 2, off + 1), (off + 1, off + 2)]:
        d.text((x + dx, y + dy), text, font=font, fill=scol)
    d.text((x, y), text, font=font, fill=fill)


def fit_font(path, text, max_w, start, min_size=48):
    s = start
    while s > min_size:
        f = F(path, s)
        if size_of(f, text)[0] <= max_w:
            return f, s
        s -= 2
    return F(path, min_size), min_size


def panel(img, box, strength=0.75):
    a = np.array(img.convert("RGBA")).astype(np.float32)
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
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def bottom_bar(img, h=88, strength=0.97):
    a = np.array(img.convert("RGBA")).astype(np.float32)
    Hh, Ww = a.shape[:2]
    yy = np.linspace(0, 1, Hh)[:, None]
    band = np.clip((yy - (1 - h / Hh)) / (h / Hh), 0, 1)[..., None]
    a[..., :3] = a[..., :3] * (1 - band * strength)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def top_strip(img, h=54, strength=0.92):
    a = np.array(img.convert("RGBA")).astype(np.float32)
    Hh, Ww = a.shape[:2]
    yy = np.linspace(0, 1, Hh)[:, None]
    band = np.clip(1 - yy / (h / Hh), 0, 1)[..., None]
    a[..., :3] = a[..., :3] * (1 - band * strength)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def brand_crime_pill(d, x, y, crime_fill=ORANGE, crime_text=(10, 10, 10, 255)):
    """BBC-style: AUDIO chip + CRIME pill."""
    f = F(SAB, 18)
    t1 = "AUDIO"
    tw1, th1 = size_of(f, t1)
    pad_x, pad_y = 12, 8
    box1 = [x, y, x + tw1 + pad_x * 2, y + th1 + pad_y * 2]
    d.rectangle(box1, fill=(0, 0, 0, 245))
    d.text((x + pad_x, y + pad_y - 1), t1, font=f, fill=WHITE)

    f2 = F(SAB, 18)
    t2 = "CRIME"
    tw2, th2 = size_of(f2, t2)
    gap = 10
    bx0 = box1[2] + gap
    box2 = [bx0, y, bx0 + tw2 + pad_x * 2 + 8, y + th2 + pad_y * 2]
    # pill
    r = (box2[3] - box2[1]) // 2
    d.rounded_rectangle(box2, radius=r, fill=crime_fill)
    d.text((bx0 + pad_x + 4, y + pad_y - 1), t2, font=f2, fill=crime_text)
    return box2[3], box2[2]


def draw_title_lines(d, lines, font_path, x, y, max_w, sizes, fill, align="left", gap=18):
    """lines + per-line start sizes; last word often larger like BBC refs."""
    for line, start in zip(lines, sizes):
        f, _ = fit_font(font_path, line, max_w, start, min_size=max(52, start // 3))
        tw, _ = size_of(f, line)
        if align == "left":
            xx = x
        elif align == "right":
            xx = x - tw
        else:
            xx = x - tw // 2
        shadow(d, (xx, y), line, f, fill, 5)
        y += line_advance(f, line, gap)
    return y


def draw_tag(d, text, font, x, y, fill=WHITE, align="left", plate=False):
    tw, th = size_of(font, text)
    if align == "center":
        xx = x - tw // 2
    elif align == "right":
        xx = x - tw
    else:
        xx = x
    if plate:
        d.rectangle([xx - 14, y - 6, xx + tw + 14, y + bottom_ext(font, text) + 10], fill=(0, 0, 0, 180))
    shadow(d, (xx, y), text, font, fill, 3)
    return y + line_advance(font, text, 0)


def credit_bar_text(d, text=CREDIT, y=None):
    f = F(SAR, 20)
    tw, _ = size_of(f, text)
    yy = y if y is not None else H - 52
    shadow(d, ((W - tw) // 2, yy), text, f, WHITE, 2)
    return yy


# ---------- RECIPES (BBC Agatha placement vocabulary) ----------


def recipe_01_left_stack(base):
    """Classic BBC left stack: brand+crime, script, series, huge title, tag, bottom bar."""
    img = top_strip(base, 56, 0.9)
    img = panel(img, (0, 40, 640, 860), 0.82)
    img = bottom_bar(img, 92, 0.97)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    x0 = 42
    yb, _ = brand_crime_pill(d, x0, 18, ORANGE)
    y = yb + 22

    f = F(GV, 92)
    shadow(d, (x0, y), "Sherlock Holmes", f, WHITE, 4)
    y += line_advance(f, "Sherlock Holmes", 20)

    f = F(SAB, 24)
    shadow(d, (x0, y), SERIES, f, YELLOW, 2)
    y += line_advance(f, SERIES, 22)

    y = draw_title_lines(
        d,
        ["JACK THE", "RIPPER'S", "NOTEBOOK"],
        ANTON,
        x0,
        y,
        560,
        [118, 128, 148],
        CREAM,
        "left",
        gap=14,
    )
    y += 18
    f = F(LSB, 34)
    draw_tag(d, TAG, f, x0, y, WHITE, "left", True)

    f = F(SAB, 28)
    shadow(d, (x0, H - 58), FULL, f, GOLD, 3)
    f2 = F(SAR, 18)
    tw2, _ = size_of(f2, CREDIT)
    shadow(d, (W - 40 - tw2, H - 52), CREDIT, f2, CREAM, 2)
    return Image.alpha_composite(img, ov).convert("RGB"), (
        "BBC left: Anton 118–148pt stack, script 92, CRIME pill, bottom bar FULL+credit"
    )


def recipe_02_center_none_style(base):
    """And Then There Were None style: centered stacked title, last word huge."""
    img = panel(base, (80, 0, 944, 520), 0.78)
    img = bottom_bar(img, 86, 0.96)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    brand_crime_pill(d, 36, 20, (180, 70, 160, 255), WHITE)

    f = F(GV, 96)
    tw, _ = size_of(f, "Sherlock Holmes")
    y = 100
    shadow(d, ((W - tw) // 2, y), "Sherlock Holmes", f, WHITE, 4)
    y += line_advance(f, "Sherlock Holmes", 28)

    y = draw_title_lines(
        d,
        ["JACK THE", "RIPPER'S", "NOTEBOOK"],
        ANTON,
        W // 2,
        y,
        900,
        [92, 100, 150],
        CREAM,
        "center",
        gap=12,
    )
    y += 16
    f = F(LSI, 34)
    draw_tag(d, TAG, f, W // 2, y, CREAM, "center", True)

    f = F(SAB, 26)
    tw, _ = size_of(f, FULL)
    shadow(d, ((W - tw) // 2, H - 56), FULL, f, WHITE, 3)
    return Image.alpha_composite(img, ov).convert("RGB"), (
        "BBC center NONE-style: Anton last-word 150pt, script 96, purple CRIME pill"
    )


def recipe_03_right_murder_links(base):
    """Murder on the Links: title lower-right, series above, script top."""
    img = panel(base, (420, 200, 1024, 900), 0.8)
    img = bottom_bar(img, 80, 0.95)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    brand_crime_pill(d, 28, 18, RED, WHITE)

    f = F(GV, 90)
    tw, _ = size_of(f, "Sherlock Holmes")
    shadow(d, ((W - tw) // 2, 70), "Sherlock Holmes", f, WHITE, 4)

    xr = W - 48
    y = 360
    f = F(SAB, 24)
    tw, _ = size_of(f, "HOLMES INVESTIGATES")
    shadow(d, (xr - tw, y), "HOLMES INVESTIGATES", f, YELLOW, 2)
    y += line_advance(f, "HOLMES INVESTIGATES", 16)

    y = draw_title_lines(
        d,
        ["JACK THE", "RIPPER'S", "NOTEBOOK"],
        ARCH,
        xr,
        y,
        520,
        [90, 100, 122],
        WHITE,
        "right",
        gap=12,
    )
    y += 14
    f = F(LSB, 30)
    draw_tag(d, TAG, f, xr, y, CREAM, "right", True)

    credit_bar_text(d, CREDIT, H - 50)
    return Image.alpha_composite(img, ov).convert("RGB"), (
        "BBC right Links-style: ArchivoBlack 90–122pt right, red CRIME, series yellow"
    )


def recipe_04_abc_left_two_line(base):
    """ABC Murders: two-line title block lower-left, series above."""
    img = panel(base, (0, 280, 620, 900), 0.84)
    img = bottom_bar(img, 84, 0.96)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    brand_crime_pill(d, 36, 18, (140, 90, 180, 255), WHITE)

    f = F(ALLURA, 100)
    shadow(d, (40, 90), "Sherlock Holmes", f, WHITE, 4)

    x0, y = 40, 430
    f = F(SAB, 22)
    shadow(d, (x0, y), SERIES, f, YELLOW, 2)
    y += line_advance(f, SERIES, 14)

    y = draw_title_lines(
        d,
        ["JACK THE RIPPER'S", "NOTEBOOK"],
        ANTON,
        x0,
        y,
        560,
        [78, 130],
        WHITE,
        "left",
        gap=10,
    )
    y += 16
    f = F(LSB, 32)
    draw_tag(d, TAG, f, x0, y, WHITE, "left", True)

    f = F(SAB, 24)
    shadow(d, (40, H - 54), FULL, f, GOLD, 3)
    return Image.alpha_composite(img, ov).convert("RGB"), (
        "BBC ABC-style: 2-line Anton (78/130), Allura script, purple CRIME"
    )


def recipe_05_endless_lower_left(base):
    """Endless Night: huge 2-word stack lower left; visual weight right."""
    img = panel(base, (0, 380, 580, 900), 0.86)
    img = bottom_bar(img, 90, 0.97)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    brand_crime_pill(d, 32, 18, YELLOW, (10, 10, 10, 255))

    f = F(GV, 88)
    tw, _ = size_of(f, "Sherlock Holmes")
    shadow(d, ((W - tw) // 2 - 40, 80), "Sherlock Holmes", f, WHITE, 4)

    x0, y = 36, 470
    y = draw_title_lines(
        d,
        ["RIPPER'S", "NOTEBOOK"],
        ANTON,
        x0,
        y,
        540,
        [120, 150],
        WHITE,
        "left",
        gap=8,
    )
    # small jack the above as micro line
    f = F(SAB, 26)
    shadow(d, (x0, 440), "JACK THE", f, YELLOW, 2)

    f = F(LSB, 30)
    draw_tag(d, TAG, f, x0, y + 12, CREAM, "left", True)

    f = F(SAB, 26)
    tw, _ = size_of(f, FULL)
    shadow(d, ((W - tw) // 2, H - 56), FULL, f, WHITE, 3)
    return Image.alpha_composite(img, ov).convert("RGB"), (
        "BBC Endless-style: RIPPER'S/NOTEBOOK Anton 120/150, JACK THE yellow micro"
    )


def recipe_06_peril_hierarchy(base):
    """Peril at End House: first word huge, rest medium under it."""
    img = top_strip(base, 58, 0.92)
    img = panel(img, (0, 60, 680, 780), 0.8)
    img = bottom_bar(img, 100, 0.97)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    brand_crime_pill(d, 36, 16, ORANGE)

    f = F(GV, 86)
    shadow(d, (42, 78), "Sherlock Holmes", f, WHITE, 4)
    y = 78 + line_advance(f, "Sherlock Holmes", 18)

    f = F(SAB, 22)
    shadow(d, (42, y), SERIES, f, YELLOW, 2)
    y += line_advance(f, SERIES, 16)

    # JACK huge, then THE RIPPER'S NOTEBOOK smaller lines
    y = draw_title_lines(d, ["JACK"], ANTON, 42, y, 620, [160], WHITE, "left", gap=6)
    y = draw_title_lines(
        d, ["THE RIPPER'S", "NOTEBOOK"], ANTON, 42, y, 620, [72, 88], WHITE, "left", gap=10
    )
    y += 14
    f = F(LSB, 32)
    draw_tag(d, TAG, f, 42, y, WHITE, "left", True)

    # bottom meta like BBC CD bar
    f = F(SAB, 28)
    shadow(d, (42, H - 62), FULL, f, ORANGE, 3)
    f2 = F(SAR, 18)
    shadow(d, (360, H - 56), "UNABRIDGED  ·  WHITECHAPEL 1888", f2, CREAM, 2)
    return Image.alpha_composite(img, ov).convert("RGB"), (
        "BBC Peril-style: JACK 160pt hero word + smaller rest, orange bottom FULL"
    )


def recipe_07_sparkling_left_busy(base):
    """Sparkling Cyanide: massive left title over busy art; bottom credit only."""
    img = panel(base, (0, 200, 560, 820), 0.78)
    img = bottom_bar(img, 78, 0.94)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    # minimal BBC logo only
    f = F(SAB, 20)
    d.rectangle([28, 24, 100, 54], fill=(0, 0, 0, 240))
    d.text((40, 30), "AUDIO", font=f, fill=WHITE)

    f = F(GV, 94)
    tw, _ = size_of(f, "Sherlock Holmes")
    shadow(d, ((W - tw) // 2, 70), "Sherlock Holmes", f, WHITE, 4)

    x0, y = 36, 380
    y = draw_title_lines(
        d, ["JACK THE", "RIPPER'S", "NOTEBOOK"], BEBAS, x0, y, 520, [110, 120, 130], WHITE, "left", gap=10
    )
    y += 14
    f = F(LSB, 30)
    draw_tag(d, TAG, f, x0, y, CREAM, "left", True)

    credit_bar_text(d, CREDIT, H - 48)
    return Image.alpha_composite(img, ov).convert("RGB"), (
        "BBC Sparkling-style: Bebas 110–130 left stack, centered script, credit bar"
    )


def recipe_08_banner_bottom_heavy(base):
    """Strong bottom banner like CD-info bar; title mid; script top."""
    img = panel(base, (60, 0, 964, 420), 0.74)
    img = bottom_bar(img, 210, 0.96)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    brand_crime_pill(d, 36, 20, ORANGE)

    f = F(GV, 90)
    tw, _ = size_of(f, "Sherlock Holmes")
    y = 88
    shadow(d, ((W - tw) // 2, y), "Sherlock Holmes", f, WHITE, 4)
    y += line_advance(f, "Sherlock Holmes", 22)

    f = F(SAB, 24)
    tw, _ = size_of(f, SERIES2)
    shadow(d, ((W - tw) // 2, y), SERIES2, f, YELLOW, 2)
    y += line_advance(f, SERIES2, 20)

    y = draw_title_lines(
        d,
        ["JACK THE RIPPER'S", "NOTEBOOK"],
        ANTON,
        W // 2,
        y,
        920,
        [86, 130],
        CREAM,
        "center",
        gap=12,
    )
    y += 12
    f = F(LSB, 34)
    draw_tag(d, TAG, f, W // 2, y, WHITE, "center", True)

    d.line([(60, 840), (964, 840)], fill=ORANGE, width=4)
    f = F(SAB, 40)
    tw, _ = size_of(f, FULL)
    shadow(d, ((W - tw) // 2, 860), FULL, f, WHITE, 3)
    f = F(SAR, 20)
    t = "UNABRIDGED  ·  HISTORICAL  ·  CHILLING"
    tw, _ = size_of(f, t)
    shadow(d, ((W - tw) // 2, 925), t, f, CREAM, 2)
    return Image.alpha_composite(img, ov).convert("RGB"), (
        "BBC banner: Anton 86/130 center, FULL 40pt on deep bar, orange rule"
    )


def recipe_09_crooked_house_mid(base):
    """Mid-weight centered title with gold accents + 1888 badge."""
    img = panel(base, (50, 0, 974, 500), 0.76)
    img = bottom_bar(img, 88, 0.95)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    brand_crime_pill(d, 32, 18, ORANGE)

    f = F(PFB, 70)
    tw, _ = size_of(f, "Sherlock Holmes")
    y = 100
    shadow(d, ((W - tw) // 2, y), "Sherlock Holmes", f, GOLD, 4)
    y += line_advance(f, "Sherlock Holmes", 24)

    y = draw_title_lines(
        d,
        ["JACK THE", "RIPPER'S", "NOTEBOOK"],
        OSB,
        W // 2,
        y,
        900,
        [100, 110, 130],
        WHITE,
        "center",
        gap=14,
    )
    y += 14
    f = F(LSI, 34)
    draw_tag(d, TAG, f, W // 2, y, CREAM, "center", True)

    f = F(CIB, 64)
    tw, _ = size_of(f, "1888")
    shadow(d, (W - 52 - tw, 520), "1888", f, GOLD, 3)
    f2 = F(CIR, 24)
    tw2, _ = size_of(f2, "WHITECHAPEL")
    shadow(d, (W - 52 - tw2, 520 + line_advance(f, "1888", 6)), "WHITECHAPEL", f2, GOLD2, 2)

    f = F(SAB, 26)
    tw, _ = size_of(f, FULL)
    shadow(d, ((W - tw) // 2, H - 54), FULL, f, GOLD, 3)
    return Image.alpha_composite(img, ov).convert("RGB"), (
        "BBC mid+badge: Oswald 100–130 center, Playfair gold author, 1888 badge"
    )


def recipe_10_split_lr_script_title(base):
    """Split: script left / massive title right — still BBC hierarchy."""
    img = panel(base, (0, 0, 480, 420), 0.72)
    img = panel(img, (480, 80, 1024, 760), 0.78)
    img = bottom_bar(img, 90, 0.96)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    brand_crime_pill(d, 32, 18, ORANGE)

    f = F(GV, 82)
    shadow(d, (36, 100), "Sherlock Holmes", f, CREAM, 4)
    yL = 100 + line_advance(f, "Sherlock Holmes", 10)
    f = F(SAB, 22)
    shadow(d, (36, yL), "WHITECHAPEL 1888", f, GOLD, 2)

    xr = W - 44
    y = 140
    f = F(SAB, 22)
    tw, _ = size_of(f, SERIES)
    shadow(d, (xr - tw, y), SERIES, f, YELLOW, 2)
    y += line_advance(f, SERIES, 14)

    y = draw_title_lines(
        d,
        ["JACK THE", "RIPPER'S", "NOTEBOOK"],
        ANTON,
        xr,
        y,
        520,
        [100, 112, 134],
        WHITE,
        "right",
        gap=12,
    )
    y += 14
    f = F(LSB, 30)
    draw_tag(d, TAG, f, xr, y, CREAM, "right", True)

    f = F(SAB, 28)
    tw, _ = size_of(f, FULL)
    shadow(d, ((W - tw) // 2, H - 56), FULL, f, WHITE, 3)
    return Image.alpha_composite(img, ov).convert("RGB"), (
        "BBC L/R split: left script+1888, right Anton 100–134, center FULL bar"
    )


recipes = [
    recipe_01_left_stack,
    recipe_02_center_none_style,
    recipe_03_right_murder_links,
    recipe_04_abc_left_two_line,
    recipe_05_endless_lower_left,
    recipe_06_peril_hierarchy,
    recipe_07_sparkling_left_busy,
    recipe_08_banner_bottom_heavy,
    recipe_09_crooked_house_mid,
    recipe_10_split_lr_script_title,
]


def main():
    diffs = []
    finals = []
    for i, (art, recipe) in enumerate(zip(arts, recipes), 1):
        base = Image.open(art).convert("RGBA")
        if base.size != (1024, 1024):
            base = base.resize((1024, 1024), Image.Resampling.LANCZOS)
        out, desc = recipe(base)
        name = f"cover_comp_{i:02d}.jpg"
        out.save(OUT / name, quality=95)
        out.save(DEST / name, quality=95)
        finals.append(OUT / name)
        diffs.append((i, desc))
        print("OK", i, desc[:100])

    cols, rows = 5, 2
    thumb = 360
    sheet = Image.new("RGB", (cols * thumb + 20, rows * thumb + 20), (12, 12, 14))
    for idx, p in enumerate(finals):
        r, c = divmod(idx, cols)
        sheet.paste(
            Image.open(p).resize((thumb - 8, thumb - 8), Image.Resampling.LANCZOS),
            (10 + c * thumb + 4, 10 + r * thumb + 4),
        )
    sheet.save(OUT / "comp_text10_contact_sheet.jpg", quality=92)
    sheet.save(DEST / "comp_text10_contact_sheet.jpg", quality=92)
    # also save as bbc-named sheet
    sheet.save(OUT / "bbc_agatha10_contact_sheet.jpg", quality=92)
    sheet.save(DEST / "bbc_agatha10_contact_sheet.jpg", quality=92)

    notes = "\n".join([f"{i}. {d}" for i, d in diffs]) + "\n"
    (OUT / "comp_text10_DIFFS.txt").write_text(notes)
    (OUT / "bbc_agatha10_DIFFS.txt").write_text(notes)
    (DEST / "DIFFS.txt").write_text(notes)

    zf = "/workspace/output/sherlock_demo_v5/covers_bbc_agatha10.zip"
    with zipfile.ZipFile(zf, "w") as z:
        for p in sorted(DEST.glob("cover_comp_*.jpg")):
            z.write(p, p.name)
        z.write(DEST / "bbc_agatha10_contact_sheet.jpg", "bbc_agatha10_contact_sheet.jpg")
        z.write(DEST / "DIFFS.txt", "DIFFS.txt")
    print("ZIP", zf)
    for i, d in diffs:
        print(f"{i}: {d}")


if __name__ == "__main__":
    main()
