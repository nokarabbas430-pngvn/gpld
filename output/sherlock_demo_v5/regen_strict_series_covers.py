#!/usr/bin/env python3
"""
STRICT MASTER DESIGN SYSTEM — Sherlock Holmes audiobook covers
ONE fixed grid for EVERY cover. Only artwork / palette / subtitle change.
Output: 1024×1024 square covers ONLY (no YouTube).
"""
from __future__ import annotations

from pathlib import Path
import zipfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance

OUT = Path("/opt/cursor/artifacts/assets")
FONT = Path("/workspace/output/sherlock_demo_v5/fonts")
DEST = Path("/workspace/output/sherlock_demo_v5/covers_strict_series10")
DEST.mkdir(parents=True, exist_ok=True)

S = 1024
MARGIN = 48  # safe margin all sides

GV = str(FONT / "GreatVibes-Regular.ttf")
ANTON = str(FONT / "Anton-Regular.ttf")
SAB = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"

WHITE = (255, 255, 255, 255)
IVORY = (255, 248, 235, 255)
GOLD = (232, 196, 90, 255)
ORANGE = (232, 130, 40, 255)
BURGUNDY = (140, 40, 50, 255)

BRAND = "Sherlock Holmes"
TITLE_LINES = ["JACK THE", "RIPPER'S", "NOTEBOOK"]
FOOTER = "A FULL-CAST MYSTERY AUDIOBOOK"

SUBS = [
    "HOLMES INVESTIGATES",
    "A SHERLOCK HOLMES CASE",
    "WHAT HOLMES SAW IN WHITECHAPEL",
    "THE VICTORIAN MURDER MYSTERY",
    "HOLMES INVESTIGATES",
    "A SHERLOCK HOLMES CASE",
    "WHAT HOLMES SAW IN WHITECHAPEL",
    "THE VICTORIAN MURDER MYSTERY",
    "HOLMES INVESTIGATES",
    "A SHERLOCK HOLMES CASE",
]

PALETTES = [
    "london_teal",
    "whitechapel",
    "crime",
    "amber",
    "navy",
    "whitechapel",
    "london_teal",
    "navy",
    "crime",
    "amber",
]

CRIME_COLORS = [
    ORANGE,
    BURGUNDY,
    ORANGE,
    ORANGE,
    (200, 160, 50, 255),  # yellow-gold badge
    ORANGE,
    BURGUNDY,
    (150, 70, 160, 255),
    (200, 50, 50, 255),
    ORANGE,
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


def fit(path, text, max_w, start, min_size=48):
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
    if palette == "london_teal":
        a[..., 0] *= 0.82
        a[..., 2] = a[..., 2] * 1.05 + 6
        a = a * 0.92 + np.array([4, 10, 14])
    elif palette == "whitechapel":
        a[..., 2] *= 0.78
        a[..., 1] *= 0.9
        a = a * 0.94 + np.array([14, 8, 4])
    elif palette == "crime":
        a[..., 0] = a[..., 0] * 1.04 + 6
        a[..., 1] *= 0.86
        a[..., 2] *= 0.8
        a = a * 0.9 + np.array([10, 2, 4])
    elif palette == "navy":
        a[..., 0] *= 0.72
        a[..., 1] *= 0.82
        a[..., 2] = a[..., 2] * 1.1 + 10
        a = a * 0.88 + np.array([2, 6, 16])
    elif palette == "amber":
        a[..., 0] = a[..., 0] * 1.06 + 8
        a[..., 1] = a[..., 1] * 0.98 + 4
        a[..., 2] *= 0.7
        a = a * 0.93
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return ImageEnhance.Contrast(out).enhance(1.08)


def prepare_art(im: Image.Image) -> Image.Image:
    """Darken LEFT text zone + keep lower-right subject readable; add footer band."""
    if im.size != (S, S):
        im = im.resize((S, S), Image.Resampling.LANCZOS)
    a = np.array(im.convert("RGBA")).astype(np.float32)
    H, W = a.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]

    # Left text column ~0–52% width, upper/mid: dark uncluttered
    left = np.clip(1 - xx / (W * 0.55), 0, 1) ** 1.35
    # Soft top darken for brand area
    top = np.clip(1 - yy / (H * 0.28), 0, 1) ** 1.4 * 0.45
    fade = np.clip(left * 0.82 + top, 0, 1)
    # Protect lower-right subject a bit less dark
    protect = np.clip((xx - W * 0.45) / (W * 0.4), 0, 1) * np.clip((yy - H * 0.45) / (H * 0.4), 0, 1)
    fade = fade * (1 - protect * 0.55)

    tint = np.array([5, 7, 9], np.float32)
    a[..., :3] = a[..., :3] * (1 - fade[..., None]) + tint * fade[..., None]

    # Fixed footer strip ~8% height
    fh = int(S * 0.08)
    a[-fh:, :, :3] *= 0.04
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def draw_fixed_grid(d: ImageDraw.ImageDraw, subtitle: str, crime_fill):
    """EXACT same positions every cover."""
    # --- TOP-LEFT BADGES (5–10%) ---
    badge_y = 36
    f_badge = F(SAB, 18)
    tw_a, th_a = wh(f_badge, "AUDIO")
    pad_x, pad_y = 11, 7
    ax0 = MARGIN
    audio_box = [ax0, badge_y, ax0 + tw_a + pad_x * 2, badge_y + th_a + pad_y * 2]
    d.rectangle(audio_box, fill=(0, 0, 0, 250))
    d.text((ax0 + pad_x, badge_y + pad_y - 1), "AUDIO", font=f_badge, fill=WHITE)

    tw_c, _ = wh(f_badge, "CRIME")
    cx0 = audio_box[2] + 8
    crime_box = [cx0, badge_y, cx0 + tw_c + pad_x * 2 + 6, badge_y + th_a + pad_y * 2]
    r = (crime_box[3] - crime_box[1]) // 2
    d.rounded_rectangle(crime_box, radius=r, fill=crime_fill)
    crime_ink = (10, 10, 10, 255) if crime_fill[1] > 100 or crime_fill[0] > 180 else WHITE
    if crime_fill[:3] == BURGUNDY[:3] or crime_fill[2] > 140:
        crime_ink = WHITE
    d.text((cx0 + pad_x + 3, badge_y + pad_y - 1), "CRIME", font=f_badge, fill=crime_ink)

    # --- BRAND centered (12–24%) ---
    brand_y = 118
    f_brand = F(GV, 78)  # fixed size every cover
    tw_b, _ = wh(f_brand, BRAND)
    ink(d, ((S - tw_b) // 2, brand_y), BRAND, f_brand, IVORY, 3)
    brand_bottom = brand_y + adv(f_brand, BRAND, 0)

    # --- SUBHEADING directly below brand, centered ---
    sub_y = brand_bottom + 10
    f_sub = F(SAB, 22)  # fixed
    # fit if long
    while wh(f_sub, subtitle)[0] > S - MARGIN * 2 and f_sub.size > 16:
        f_sub = F(SAB, f_sub.size - 1)
    tw_s, _ = wh(f_sub, subtitle)
    ink(d, ((S - tw_s) // 2, sub_y), subtitle, f_sub, GOLD, 2)
    sub_bottom = sub_y + adv(f_sub, subtitle, 0)

    # --- MAIN TITLE left-aligned in left text zone ---
    title_x = MARGIN
    title_y = sub_bottom + 28
    title_max_w = int(S * 0.52) - MARGIN  # left zone only
    # Fixed hierarchy: JACK THE / RIPPER'S / NOTEBOOK — same font family
    # NOTEBOOK strongest emphasis
    sizes = [96, 108, 128]
    # ensure all fit; scale down uniformly if needed
    while True:
        fonts = [fit(ANTON, line, title_max_w, sz, min_size=56) for line, sz in zip(TITLE_LINES, sizes)]
        if all(wh(f, line)[0] <= title_max_w for f, line in zip(fonts, TITLE_LINES)):
            break
        sizes = [max(56, s - 4) for s in sizes]

    y = title_y
    for line, f in zip(TITLE_LINES, fonts):
        ink(d, (title_x, y), line, f, WHITE, 4)
        y += adv(f, line, 8)

    # Footer text — left aligned, vertically centered in strip
    fh = int(S * 0.08)
    footer_band_top = S - fh
    f_foot = F(SAB, 17)
    tw_f, th_f = wh(f_foot, FOOTER)
    fy = footer_band_top + (fh - th_f) // 2 - 2
    ink(d, (MARGIN, fy), FOOTER, f_foot, WHITE, 1)


def qc(cover: Image.Image) -> list[str]:
    fails = []
    if cover.size != (S, S):
        fails.append("canvas not 1024x1024")
    return fails


def make_cover(art_path: Path, subtitle: str, palette: str, crime_fill) -> Image.Image:
    base = grade(Image.open(art_path).convert("RGB"), palette)
    img = prepare_art(base)
    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    draw_fixed_grid(d, subtitle, crime_fill)
    out = Image.alpha_composite(img, ov).convert("RGB")
    fails = qc(out)
    if fails:
        raise RuntimeError(fails)
    return out


def main():
    paths = []
    notes = []
    for i in range(10):
        cover = make_cover(ARTS[i], SUBS[i], PALETTES[i], CRIME_COLORS[i])
        name = f"series_cover_{i+1:02d}.jpg"
        cover.save(OUT / name, quality=95)
        cover.save(DEST / name, quality=95)
        # also refresh book_cover_* for continuity
        cover.save(OUT / f"book_cover_{i+1:02d}.jpg", quality=95)
        paths.append(OUT / name)
        notes.append(
            f"{i+1}. FIXED GRID | sub={SUBS[i]} | palette={PALETTES[i]} | art={ARTS[i].name}"
        )
        print("OK", i + 1, cover.size, SUBS[i], PALETTES[i])

    # QA sheet only (not primary delivery)
    cols, rows, tw = 5, 2, 200
    sheet = Image.new("RGB", (cols * tw + 16, rows * tw + 16), (8, 8, 10))
    for idx, p in enumerate(paths):
        r, c = divmod(idx, cols)
        sheet.paste(Image.open(p).resize((tw - 6, tw - 6), Image.Resampling.LANCZOS), (8 + c * tw + 3, 8 + r * tw + 3))
    sheet.save(DEST / "qa_contact_sheet.jpg", quality=88)
    sheet.save(OUT / "series_strict10_qa_sheet.jpg", quality=88)

    (DEST / "DIFFS.txt").write_text(
        "STRICT SERIES: identical typography grid on all 10.\n"
        "Only artwork, palette, CRIME badge color, and subtitle change.\n\n"
        + "\n".join(notes)
        + "\n"
    )
    (DEST / "SYSTEM.txt").write_text(
        "Badges top-left AUDIO|CRIME\n"
        "Brand centered Great Vibes 78pt\n"
        "Subtitle centered gold 22pt under brand\n"
        "Title left Anton JACK THE / RIPPER'S / NOTEBOOK\n"
        "Footer black strip ~8% A FULL-CAST MYSTERY AUDIOBOOK\n"
        "No YouTube / no landscape in this pack\n"
    )

    zf = "/workspace/output/sherlock_demo_v5/covers_strict_series10.zip"
    with zipfile.ZipFile(zf, "w") as z:
        for p in sorted(DEST.glob("series_cover_*.jpg")):
            z.write(p, p.name)
        z.write(DEST / "DIFFS.txt", "DIFFS.txt")
        z.write(DEST / "SYSTEM.txt", "SYSTEM.txt")
    print("ZIP", zf)


if __name__ == "__main__":
    main()
