#!/usr/bin/env python3
"""
Series covers 01–10 locked to user-provided cover-grid style.
Typography: AUDIO|CRIME, centered Great Vibes brand, Oswald title,
gold subtitle BELOW title, black footer. Artwork varies per episode.
"""
from __future__ import annotations

from pathlib import Path
import zipfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance

FONT = Path("/workspace/output/sherlock_demo_v5/fonts")
BG = Path("/workspace/output/sherlock_demo_v5/covers_series10_locked/bg")
DEST = Path("/workspace/output/sherlock_demo_v5/covers_series10_locked")
ART = Path("/opt/cursor/artifacts/assets")
DEST.mkdir(parents=True, exist_ok=True)

S = 1024
GV = str(FONT / "GreatVibes-Regular.ttf")
TITLE_FONT = str(FONT / "Oswald-Bold.ttf")
SAB = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"

WHITE = (255, 255, 255, 255)
IVORY = (255, 248, 235, 255)
GOLD = (210, 170, 75, 255)
ORANGE = (232, 130, 40, 255)
BRAND = "Sherlock Holmes"
FOOTER = "A FULL-CAST MYSTERY AUDIOBOOK"

CAT_X, CAT_Y = 60, 45
BRAND_Y = 115
TITLE_X, TITLE_Y = 65, 250
TITLE_MAX_W = 580
FOOTER_H = 75

# Per-episode: art file, title lines, gold subtitle (or None), palette
EPISODES = [
    (
        "ep01_bg_clean.jpg",
        ["JACK THE", "RIPPER'S", "NOTEBOOK"],
        "WHAT HOLMES SAW IN WHITECHAPEL",
        "teal",
    ),
    (
        "ep02_bg_clean.jpg",
        ["WATSON,", "ALONE"],
        "THE NIGHT HOLMES DID NOT COME HOME",
        "navy",
    ),
    (
        "ep03_bg_clean.jpg",
        ["IN MY OWN", "WORDS"],
        "THE CASE WATSON REFUSED TO WRITE",
        "sepia",
    ),
    (
        "ep04_bg_clean.jpg",
        ["THE BAKER", "STREET", "HOTLINE"],
        "LISTENERS BRING HOLMES THEIR MYSTERIES",
        "amber",
    ),
    (
        "ep05_bg_clean.jpg",
        ["WAS THERE A", "REAL SHERLOCK", "HOLMES?"],
        "THE SURGEON, THE SOLDIER, AND THE LIE",
        "charcoal",
    ),
    (
        "ep06_bg_clean.jpg",
        ["HOW A DEAD", "VIOLINIST PLAYED", "ONE LAST NOTE"],
        None,
        "burgundy",
    ),
    (
        "ep07_bg_clean.jpg",
        ["SEVEN DAYS TO", "FIND THE MAN WHO", "WAS NEVER BORN"],
        None,
        "slate",
    ),
    (
        "ep08_bg_clean.jpg",
        ["A MILLION", "POUNDS", "VANISHED"],
        "FROM A ROOM WITH NO DOOR",
        "copper",
    ),
    (
        "ep09_bg_clean.jpg",
        ["WHY THE DUCHESS", "BURNED HER OWN", "PORTRAIT"],
        None,
        "forest",
    ),
    (
        "ep10_bg_clean.jpg",
        ["ONLY ON", "TUESDAYS"],
        "A POISONER WHO KEPT A CALENDAR",
        "parchment",
    ),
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


def fit(path, text, max_w, start, min_size=44):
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
    if art.size != (S, S):
        art = art.resize((S, S), Image.Resampling.LANCZOS)
    a = np.array(grade(art, palette).convert("RGBA")).astype(np.float32)
    H, W = a.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    left = np.clip(1 - xx / (W * 0.58), 0, 1) ** 1.35
    top = np.clip(1 - yy / (H * 0.26), 0, 1) ** 1.4 * 0.4
    fade = np.clip(left * 0.84 + top, 0, 1)
    protect = np.clip((xx - W * 0.48) / (W * 0.4), 0, 1) * np.clip(
        (yy - H * 0.42) / (H * 0.4), 0, 1
    )
    fade = fade * (1 - protect * 0.5)
    tint = np.array([5, 7, 9], np.float32)
    a[..., :3] = a[..., :3] * (1 - fade[..., None]) + tint * fade[..., None]
    a[-FOOTER_H:, :, :3] *= 0.04
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def stage2_typography(d: ImageDraw.ImageDraw, title_lines: list[str], subtitle: str | None):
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

    f_brand = F(GV, 76)
    tw_b, _ = wh(f_brand, BRAND)
    ink(d, ((S - tw_b) // 2, BRAND_Y), BRAND, f_brand, IVORY, 3)

    # Title first (matches user grids)
    n = len(title_lines)
    start = 100 if n <= 2 else (90 if n == 3 else 78)
    fonts = [fit(TITLE_FONT, line, TITLE_MAX_W, start, min_size=42) for line in title_lines]
    y = TITLE_Y
    for line, f in zip(title_lines, fonts):
        ink(d, (TITLE_X, y), line, f, WHITE, 4)
        y += adv(f, line, 6)

    if subtitle:
        y += 10
        f_sub = F(SAB, 20)
        while wh(f_sub, subtitle)[0] > TITLE_MAX_W and f_sub.size > 13:
            f_sub = F(SAB, f_sub.size - 1)
        ink(d, (TITLE_X, y), subtitle, f_sub, GOLD, 2)

    f_foot = F(SAB, 16)
    tw_f, th_f = wh(f_foot, FOOTER)
    fy = S - FOOTER_H + (FOOTER_H - th_f) // 2 - 2
    ink(d, (60, fy), FOOTER, f_foot, WHITE, 1)


def make_cover(art_path: Path, title_lines: list[str], subtitle: str | None, palette: str) -> Image.Image:
    base = Image.open(art_path).convert("RGB")
    bg = stage1_background(base, palette)
    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    stage2_typography(d, title_lines, subtitle)
    out = Image.alpha_composite(bg, ov).convert("RGB")
    assert out.size == (S, S)
    return out


def main():
    paths = []
    notes = []
    for i, (art_name, lines, sub, palette) in enumerate(EPISODES, 1):
        art = BG / art_name
        if not art.exists():
            art = ART / art_name
        cover = make_cover(art, lines, sub, palette)
        name = f"series_cover_{i:02d}.jpg"
        cover.save(DEST / name, quality=95)
        cover.save(ART / name, quality=95)
        paths.append(DEST / name)
        notes.append(f"{i:02d}. {' / '.join(lines)} | sub={sub} | art={art_name} | {palette}")
        print("OK", i, cover.size, lines[0], sub)

    cols, tw = 5, 200
    sheet = Image.new("RGB", (cols * tw + 16, 2 * tw + 16), (8, 8, 10))
    for idx, p in enumerate(paths):
        r, c = divmod(idx, cols)
        sheet.paste(
            Image.open(p).resize((tw - 6, tw - 6), Image.Resampling.LANCZOS),
            (8 + c * tw + 3, 8 + r * tw + 3),
        )
    sheet.save(DEST / "qa_sheet.jpg", quality=88)
    sheet.save(ART / "series10_locked_qa.jpg", quality=88)

    (DEST / "SYSTEM.txt").write_text(
        "SERIES 01-10 LOCKED TO USER COVER GRIDS\n"
        "Brand: Great Vibes Sherlock Holmes centered\n"
        "Labels: AUDIO | CRIME\n"
        "Title: Oswald Bold left, per-episode lines\n"
        "Subtitle: gold BELOW title (when present)\n"
        "Footer: A FULL-CAST MYSTERY AUDIOBOOK\n"
        "Refs: refs_user_cover_grids/style_A_grid.jpg + style_B_grid.jpg\n"
    )
    (DEST / "DIFFS.txt").write_text("\n".join(notes) + "\n")

    zf = "/workspace/output/sherlock_demo_v5/covers_series10_locked.zip"
    with zipfile.ZipFile(zf, "w") as z:
        for p in paths:
            z.write(p, p.name)
        z.write(DEST / "qa_sheet.jpg", "qa_sheet.jpg")
        z.write(DEST / "SYSTEM.txt", "SYSTEM.txt")
        z.write(DEST / "DIFFS.txt", "DIFFS.txt")
    print("ZIP", zf)


if __name__ == "__main__":
    main()
