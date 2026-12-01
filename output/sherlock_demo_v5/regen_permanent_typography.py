#!/usr/bin/env python3
"""
PERMANENT Sherlock Holmes audiobook typography & layout control.
Typography grid is FIXED. Only artwork + background palette change.

Stage 1: text-free cinematic background (graded art with left negative space)
Stage 2: real font overlays at locked coordinates on 1024²
"""
from __future__ import annotations

from pathlib import Path
import zipfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance

OUT = Path("/opt/cursor/artifacts/assets")
FONT = Path("/workspace/output/sherlock_demo_v5/fonts")
DEST = Path("/workspace/output/sherlock_demo_v5/covers_permanent_typo10")
DEST.mkdir(parents=True, exist_ok=True)

S = 1024

# Permanent fonts
GV = str(FONT / "GreatVibes-Regular.ttf")          # brand
TITLE_FONT = str(FONT / "Oswald-Bold.ttf")         # permanent main title
SAB = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"  # Montserrat/Inter stand-in

# Permanent colors
WHITE = (255, 255, 255, 255)
IVORY = (255, 248, 235, 255)
GOLD = (210, 170, 75, 255)  # muted gold
ORANGE = (232, 130, 40, 255)

BRAND = "Sherlock Holmes"
TITLE_LINES = ["JACK THE", "RIPPER'S", "NOTEBOOK"]
FOOTER = "A FULL-CAST MYSTERY AUDIOBOOK"

# Locked coordinates (1024²)
CAT_X, CAT_Y = 60, 45
BRAND_Y = 115
SUB_X, SUB_Y = 65, 235
TITLE_X, TITLE_Y = 65, 300
TITLE_MAX_W = 570
FOOTER_H = 75

SUBS = [
    "HOLMES INVESTIGATES",
    "A SHERLOCK HOLMES CASE",
    "THE VICTORIAN MURDER MYSTERY",
    "WHAT HOLMES SAW IN WHITECHAPEL",
    "HOLMES INVESTIGATES",
    "A SHERLOCK HOLMES CASE",
    "THE VICTORIAN MURDER MYSTERY",
    "WHAT HOLMES SAW IN WHITECHAPEL",
    "HOLMES INVESTIGATES",
    "A SHERLOCK HOLMES CASE",
]

# Background-only variation
PALETTES = [
    "teal",
    "burgundy",
    "navy",
    "sepia",
    "charcoal",
    "amber",
    "forest",
    "slate",
    "copper",
    "parchment",
]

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


def fit(path, text, max_w, start, min_size=52):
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


def grade(im: Image.Image, palette: str) -> Image.Image:
    a = np.array(im.convert("RGB")).astype(np.float32)
    table = {
        "teal": ([0.82, 0.94, 1.06], 0.92, [4, 10, 14]),
        "burgundy": ([1.08, 0.84, 0.78], 0.9, [14, 2, 4]),
        "navy": ([0.7, 0.82, 1.12], 0.88, [2, 6, 18]),
        "sepia": ([1.1, 0.95, 0.7], 0.92, [16, 10, 2]),
        "charcoal": ([0.9, 0.9, 0.9], 0.78, [8, 8, 8]),
        "amber": ([1.08, 1.0, 0.72], 0.93, [12, 8, 2]),
        "forest": ([0.75, 1.02, 0.78], 0.9, [4, 12, 6]),
        "slate": ([0.88, 0.9, 0.95], 0.88, [6, 8, 12]),
        "copper": ([1.05, 0.88, 0.72], 0.88, [12, 6, 2]),
        "parchment": ([1.06, 0.98, 0.82], 0.94, [16, 12, 4]),
    }
    mul, scale, add = table[palette]
    a = a * np.array(mul) * scale + np.array(add)
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return ImageEnhance.Contrast(out).enhance(1.08)


def stage1_background(art: Image.Image, palette: str) -> Image.Image:
    """NO TEXT — left ~58% darkened for type, right/lower art preserved, footer band."""
    if art.size != (S, S):
        art = art.resize((S, S), Image.Resampling.LANCZOS)
    a = np.array(grade(art, palette).convert("RGBA")).astype(np.float32)
    H, W = a.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]

    # Left typography zone ~58%
    left = np.clip(1 - xx / (W * 0.58), 0, 1) ** 1.35
    # Soft top for brand readability
    top = np.clip(1 - yy / (H * 0.26), 0, 1) ** 1.4 * 0.4
    fade = np.clip(left * 0.84 + top, 0, 1)
    # Protect lower-right subject
    protect = np.clip((xx - W * 0.48) / (W * 0.4), 0, 1) * np.clip((yy - H * 0.42) / (H * 0.4), 0, 1)
    fade = fade * (1 - protect * 0.5)

    tint = np.array([5, 7, 9], np.float32)
    a[..., :3] = a[..., :3] * (1 - fade[..., None]) + tint * fade[..., None]

    # Fixed footer strip
    a[-FOOTER_H:, :, :3] *= 0.04
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def stage2_typography(d: ImageDraw.ImageDraw, subtitle: str):
    """Locked text layers — same positions every cover."""
    # D. Category labels — top-left
    f_cat = F(SAB, 17)
    tw_a, th_a = wh(f_cat, "AUDIO")
    px, py = 10, 6
    ax0, ay0 = CAT_X, CAT_Y
    audio = [ax0, ay0, ax0 + tw_a + px * 2, ay0 + th_a + py * 2]
    d.rectangle(audio, fill=(0, 0, 0, 250))
    d.text((ax0 + px, ay0 + py - 1), "AUDIO", font=f_cat, fill=WHITE)

    tw_c, _ = wh(f_cat, "CRIME")
    cx0 = audio[2] + 8
    crime = [cx0, ay0, cx0 + tw_c + px * 2 + 6, ay0 + th_a + py * 2]
    d.rounded_rectangle(crime, radius=(crime[3] - crime[1]) // 2, fill=ORANGE)
    d.text((cx0 + px + 3, ay0 + py - 1), "CRIME", font=f_cat, fill=(10, 10, 10, 255))

    # A. Brand — centered, upper
    f_brand = F(GV, 76)  # permanent scale
    tw_b, _ = wh(f_brand, BRAND)
    ink(d, ((S - tw_b) // 2, BRAND_Y), BRAND, f_brand, IVORY, 3)

    # C. Subheading — left with title edge, gold
    f_sub = F(SAB, 20)
    while wh(f_sub, subtitle)[0] > TITLE_MAX_W and f_sub.size > 14:
        f_sub = F(SAB, f_sub.size - 1)
    ink(d, (SUB_X, SUB_Y), subtitle, f_sub, GOLD, 2)

    # B. Main title — Oswald permanent, left zone, fixed line breaks
    # Same weight/family; size only if length requires (here fixed 3 lines)
    sizes = [98, 110, 122]  # RIPPER'S / NOTEBOOK slight emphasis within Oswald family
    fonts = []
    for line, sz in zip(TITLE_LINES, sizes):
        fonts.append(fit(TITLE_FONT, line, TITLE_MAX_W, sz, min_size=56))

    y = TITLE_Y
    for line, f in zip(TITLE_LINES, fonts):
        ink(d, (TITLE_X, y), line, f, WHITE, 4)
        y += adv(f, line, 8)

    # Footer text
    f_foot = F(SAB, 16)
    tw_f, th_f = wh(f_foot, FOOTER)
    fy = S - FOOTER_H + (FOOTER_H - th_f) // 2 - 2
    ink(d, (60, fy), FOOTER, f_foot, WHITE, 1)


def make_cover(art_path: Path, subtitle: str, palette: str) -> Image.Image:
    base = Image.open(art_path).convert("RGB")
    bg = stage1_background(base, palette)  # no text
    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    stage2_typography(d, subtitle)
    out = Image.alpha_composite(bg, ov).convert("RGB")
    assert out.size == (S, S)
    return out


def main():
    notes = []
    paths = []
    for i in range(10):
        cover = make_cover(ARTS[i], SUBS[i], PALETTES[i])
        name = f"perm_cover_{i+1:02d}.jpg"
        cover.save(OUT / name, quality=95)
        cover.save(DEST / name, quality=95)
        # refresh common aliases
        cover.save(OUT / f"book_cover_{i+1:02d}.jpg", quality=95)
        cover.save(OUT / f"series_cover_{i+1:02d}.jpg", quality=95)
        cover.save(OUT / f"unique_cover_{i+1:02d}.jpg", quality=95)
        paths.append(OUT / name)
        notes.append(f"{i+1}. FIXED TYPO | art={ARTS[i].name} | palette={PALETTES[i]} | sub={SUBS[i]}")
        print("OK", i + 1, cover.size, PALETTES[i], SUBS[i])

    # internal QA sheet only
    cols, tw = 5, 200
    sheet = Image.new("RGB", (cols * tw + 16, 2 * tw + 16), (8, 8, 10))
    for idx, p in enumerate(paths):
        r, c = divmod(idx, cols)
        sheet.paste(Image.open(p).resize((tw - 6, tw - 6), Image.Resampling.LANCZOS), (8 + c * tw + 3, 8 + r * tw + 3))
    sheet.save(DEST / "qa_sheet.jpg", quality=88)
    sheet.save(OUT / "perm_typo10_qa.jpg", quality=88)

    (DEST / "SYSTEM.txt").write_text(
        "PERMANENT TYPOGRAPHY LOCK\n"
        f"Brand: Great Vibes {BRAND} centered y={BRAND_Y}\n"
        f"Labels: AUDIO|CRIME at ({CAT_X},{CAT_Y})\n"
        f"Sub: gold left x={SUB_X} y={SUB_Y}\n"
        f"Title: Oswald Bold left x={TITLE_X} y={TITLE_Y} max_w={TITLE_MAX_W}\n"
        f"  Lines: {TITLE_LINES}\n"
        f"Footer: black strip h={FOOTER_H}\n"
        "Variation ONLY via artwork + palette + subtitle wording.\n"
    )
    (DEST / "DIFFS.txt").write_text(
        "Typography identical on all covers. Differences:\n" + "\n".join(notes) + "\n"
    )

    zf = "/workspace/output/sherlock_demo_v5/covers_permanent_typo10.zip"
    with zipfile.ZipFile(zf, "w") as z:
        for p in sorted(DEST.glob("perm_cover_*.jpg")):
            z.write(p, p.name)
        z.write(DEST / "SYSTEM.txt", "SYSTEM.txt")
        z.write(DEST / "DIFFS.txt", "DIFFS.txt")
    print("ZIP", zf)


if __name__ == "__main__":
    main()
