#!/usr/bin/env python3
"""
PART 1: Original 1:1 audiobook covers (1024²) — PRIMARY
PART 2: Separate 16:9 YouTube thumbs that PLACE the square cover on the left

Never confuse formats. Never stretch the cover. Never deliver a full-bleed poster as the cover.
"""
from __future__ import annotations

from pathlib import Path
import zipfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter

OUT = Path("/opt/cursor/artifacts/assets")
FONT = Path("/workspace/output/sherlock_demo_v5/fonts")
DEST_C = Path("/workspace/output/sherlock_demo_v5/covers_book_sq10")
DEST_Y = Path("/workspace/output/sherlock_demo_v5/thumbs_yt_with_cover10")
DEST_C.mkdir(parents=True, exist_ok=True)
DEST_Y.mkdir(parents=True, exist_ok=True)

S = 1024
YW, YH = 1280, 720
COVER_SIDE = 520  # square plate inside YT thumb (~500–540)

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
GOLD = (230, 190, 100, 255)
CYAN = (175, 215, 230, 255)
ORANGE = (242, 140, 40, 255)
PURPLE = (150, 70, 160, 255)

BRAND = "Sherlock Holmes"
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


def fit(path, text, max_w, start, min_size=40):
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
        d.text((x + dx, y + dy), text, font=font, fill=(0, 0, 0, 235))
    d.text((x, y), text, font=font, fill=fill)


def grade(im: Image.Image, palette: str) -> Image.Image:
    a = np.array(im.convert("RGB")).astype(np.float32)
    if palette == "whitechapel":
        a[..., 2] *= 0.8
        a[..., 1] *= 0.9
        a = a * 0.94 + np.array([16, 8, 4])
    elif palette == "london_teal":
        a[..., 0] *= 0.82
        a[..., 2] = a[..., 2] * 1.06 + 8
        a = a * 0.92 + np.array([4, 10, 16])
    elif palette == "crime":
        a[..., 0] = a[..., 0] * 1.05 + 6
        a[..., 1] *= 0.88
        a[..., 2] *= 0.82
        a = a * 0.9 + np.array([10, 2, 4])
    elif palette == "navy":
        a[..., 0] *= 0.72
        a[..., 1] *= 0.82
        a[..., 2] = a[..., 2] * 1.1 + 12
        a = a * 0.88 + np.array([2, 6, 18])
    elif palette == "amber":
        a[..., 0] = a[..., 0] * 1.08 + 10
        a[..., 1] = a[..., 1] * 1.0 + 4
        a[..., 2] *= 0.7
        a = a * 0.93
    else:
        a = a * 0.95
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return ImageEnhance.Contrast(out).enhance(1.1)


def darken(im: Image.Image, mode: str, strength=0.8) -> Image.Image:
    a = np.array(im.convert("RGBA")).astype(np.float32)
    H, W = a.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    if mode == "left":
        fade = np.clip(1 - xx / (W * 0.58), 0, 1) ** 1.3
    elif mode == "center":
        dist = np.sqrt(((xx - W / 2) / (W * 0.4)) ** 2 + ((yy - H * 0.38) / (H * 0.36)) ** 2)
        fade = np.clip(1.2 - dist, 0, 1) ** 1.45
    elif mode == "bottom_left":
        fade = (np.clip(1 - xx / (W * 0.65), 0, 1) * np.clip((yy - H * 0.2) / (H * 0.7), 0, 1)) ** 1.05
    elif mode == "top":
        fade = np.clip(1 - yy / (H * 0.55), 0, 1) ** 1.2
    else:
        fade = np.zeros((H, W))
    tint = np.array([5, 7, 9], np.float32)
    a[..., :3] = a[..., :3] * (1 - fade[..., None] * strength) + tint * fade[..., None] * strength
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def bottom_strip(im: Image.Image, h=78) -> Image.Image:
    a = np.array(im.convert("RGBA")).astype(np.float32)
    a[-h:, :, :3] *= 0.05
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def pills(d, x, y, crime=ORANGE, crime_ink=(10, 10, 10, 255)):
    f = F(SAB, 20)
    tw, th = wh(f, "AUDIO")
    px, py = 12, 8
    b1 = [x, y, x + tw + px * 2, y + th + py * 2]
    d.rectangle(b1, fill=(0, 0, 0, 250))
    d.text((x + px, y + py - 1), "AUDIO", font=f, fill=WHITE)
    tw2, _ = wh(f, "CRIME")
    bx = b1[2] + 8
    b2 = [bx, y, bx + tw2 + px * 2 + 8, y + th + py * 2]
    d.rounded_rectangle(b2, radius=(b2[3] - b2[1]) // 2, fill=crime)
    d.text((bx + px + 4, y + py - 1), "CRIME", font=f, fill=crime_ink)
    return b1[3]


def title_stack(d, lines, sizes, font_path, x, y, max_w, align="left", gap=7, fill=WHITE):
    for line, sz in zip(lines, sizes):
        f = fit(font_path, line, max_w, sz, min_size=max(42, sz // 3))
        tw, _ = wh(f, line)
        xx = x if align == "left" else (x - tw if align == "right" else x - tw // 2)
        ink(d, (xx, y), line, f, fill, 4)
        y += adv(f, line, gap)
    return y


def series(d, text, x, y, align="left", fill=YELLOW):
    f = F(SAB, 24)
    tw, _ = wh(f, text)
    xx = x if align == "left" else (x - tw // 2 if align == "center" else x - tw)
    ink(d, (xx, y), text, f, fill, 2)
    return y + adv(f, text, 0)


def credit(d, y=S - 48):
    f = F(SAB, 18)
    ink(d, (36, y), CREDIT, f, WHITE, 1)


def load_art(i):
    im = Image.open(ARTS[i]).convert("RGB")
    if im.size != (S, S):
        im = im.resize((S, S), Image.Resampling.LANCZOS)
    return im


# ---------- 10 SQUARE COVER RECIPES ----------

def cover_01(base):
    img = darken(grade(base, "london_teal"), "left", 0.84)
    img = bottom_strip(img, 82)
    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    y = pills(d, 40, 36, ORANGE) + 26
    f = F(GV, 86)
    ink(d, (40, y), BRAND, f, WHITE, 4)
    y += adv(f, BRAND, 18)
    y = series(d, "HOLMES INVESTIGATES", 40, y) + 14
    title_stack(d, ["JACK THE", "RIPPER'S", "NOTEBOOK"], [108, 118, 140], ANTON, 40, y, 540, "left", 8)
    credit(d)
    return Image.alpha_composite(img, ov).convert("RGB"), "Left Anton, NOTEBOOK hero, teal London, AUDIO|CRIME"


def cover_02(base):
    img = darken(grade(base, "whitechapel"), "left", 0.8)
    img = bottom_strip(img, 82)
    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    y = pills(d, 40, 34, PURPLE, WHITE) + 22
    f = F(ALLURA, 92)
    ink(d, (40, y), BRAND, f, IVORY, 4)
    y += adv(f, BRAND, 16)
    y = series(d, "A SHERLOCK HOLMES CASE", 40, y, fill=GOLD) + 12
    title_stack(d, ["JACK THE", "RIPPER'S", "NOTEBOOK"], [90, 104, 152], ANTON, 40, y, 560, "left", 6)
    credit(d)
    return Image.alpha_composite(img, ov).convert("RGB"), "Allura brand, NOTEBOOK 152pt, purple CRIME, brown"


def cover_03(base):
    img = darken(grade(base, "crime"), "left", 0.82)
    img = bottom_strip(img, 82)
    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    y = pills(d, 40, 34, ORANGE) + 24
    f = F(GV, 80)
    ink(d, (40, y), BRAND, f, WHITE, 4)
    y += adv(f, BRAND, 16)
    y = series(d, "HOLMES INVESTIGATES", 40, y) + 12
    title_stack(d, ["JACK", "THE RIPPER'S", "NOTEBOOK"], [156, 78, 96], ARCH, 40, y, 540, "left", 6)
    credit(d)
    return Image.alpha_composite(img, ov).convert("RGB"), "JACK 156pt Archivo hero, crimson crime grade"


def cover_04(base):
    img = darken(grade(base, "amber"), "center", 0.78)
    img = bottom_strip(img, 82)
    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    pills(d, 36, 30, ORANGE)
    f = F(GV, 84)
    tw, _ = wh(f, BRAND)
    ink(d, ((S - tw) // 2, 95), BRAND, f, WHITE, 4)
    y = 210
    y = series(d, "HOLMES INVESTIGATES", S // 2, y, align="center") + 16
    title_stack(d, ["JACK THE RIPPER'S", "NOTEBOOK"], [72, 128], ANTON, S // 2, y, 920, "center", 10, IVORY)
    credit(d)
    return Image.alpha_composite(img, ov).convert("RGB"), "Centered stack, amber desk, NOTEBOOK emphasis"


def cover_05(base):
    img = darken(grade(base, "navy"), "left", 0.8)
    img = bottom_strip(img, 82)
    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    y = pills(d, 40, 34, YELLOW) + 24
    f = F(ALLURA, 86)
    ink(d, (40, y), BRAND, f, WHITE, 4)
    y += adv(f, BRAND, 16)
    y = series(d, "WHAT HOLMES SAW IN WHITECHAPEL", 40, y, fill=GOLD) + 12
    title_stack(d, ["JACK THE", "RIPPER'S", "NOTEBOOK"], [102, 118, 118], BEBAS, 40, y, 540, "left", 10)
    credit(d)
    return Image.alpha_composite(img, ov).convert("RGB"), "Bebas left, navy night, yellow CRIME"


def cover_06(base):
    img = darken(grade(base, "whitechapel"), "bottom_left", 0.82)
    img = bottom_strip(img, 82)
    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    pills(d, 40, 34, ORANGE)
    f = F(GV, 82)
    tw, _ = wh(f, BRAND)
    ink(d, ((S - tw) // 2, 70), BRAND, f, WHITE, 4)
    y = 520
    y = series(d, "HOLMES INVESTIGATES", 44, y) + 10
    title_stack(d, ["RIPPER'S", "NOTEBOOK"], [100, 168], ANTON, 44, y, 580, "left", 4)
    credit(d)
    return Image.alpha_composite(img, ov).convert("RGB"), "Bottom-left NOTEBOOK 168pt, gloves scene"


def cover_07(base):
    img = darken(grade(base, "london_teal"), "left", 0.85)
    img = bottom_strip(img, 82)
    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    y = pills(d, 40, 34, ORANGE) + 22
    f = F(GV, 88)
    ink(d, (40, y), BRAND, f, IVORY, 4)
    y += adv(f, BRAND, 16)
    y = series(d, "THE VICTORIAN MURDER MYSTERY", 40, y) + 12
    title_stack(d, ["JACK THE", "RIPPER'S", "NOTEBOOK"], [100, 112, 128], OSB, 40, y, 540, "left", 8)
    credit(d)
    return Image.alpha_composite(img, ov).convert("RGB"), "Oswald left stack, teal, poison/apothecary art"


def cover_08(base):
    img = darken(grade(base, "navy"), "center", 0.76)
    img = bottom_strip(img, 82)
    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    pills(d, 36, 30, PURPLE, WHITE)
    f = F(ALLURA, 90)
    tw, _ = wh(f, BRAND)
    ink(d, ((S - tw) // 2, 90), BRAND, f, WHITE, 4)
    y = 220
    y = series(d, "A SHERLOCK HOLMES CASE", S // 2, y, align="center", fill=GOLD) + 14
    title_stack(d, ["JACK THE", "RIPPER'S", "NOTEBOOK"], [86, 98, 136], ANTON, S // 2, y, 900, "center", 8, CYAN)
    credit(d)
    return Image.alpha_composite(img, ov).convert("RGB"), "Center cyan Anton, rain pages, purple CRIME"


def cover_09(base):
    # right-heavy title
    a = np.array(grade(base, "amber").convert("RGBA")).astype(np.float32)
    H, W = a.shape[:2]
    xx = np.linspace(0, 1, W)[None, :]
    fade = np.clip((xx - 0.32) / 0.5, 0, 1) ** 1.15
    a[..., :3] = a[..., :3] * (1 - fade[..., None] * 0.82) + np.array([6, 8, 10]) * fade[..., None] * 0.82
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
    img = bottom_strip(img, 82)
    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    pills(d, S - 270, 34, (200, 45, 45, 255), WHITE)
    f = F(ANTON, 72)
    ink(d, (40, 120), "1888", f, YELLOW, 3)
    f2 = F(SAB, 22)
    ink(d, (40, 210), "WHITECHAPEL", f2, YELLOW, 2)
    xr = S - 44
    y = 130
    f = F(GV, 78)
    tw, _ = wh(f, BRAND)
    ink(d, (xr - tw, y), BRAND, f, WHITE, 4)
    y += adv(f, BRAND, 16)
    y = series(d, "HOLMES INVESTIGATES", xr, y, align="right") + 12
    title_stack(d, ["JACK THE", "RIPPER'S", "NOTEBOOK"], [88, 104, 120], ARCH, xr, y, 500, "right", 8)
    credit(d)
    return Image.alpha_composite(img, ov).convert("RGB"), "Right Archivo + 1888 left, magnifier art"


def cover_10(base):
    img = darken(grade(base, "london_teal"), "left", 0.86)
    img = bottom_strip(img, 82)
    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    y = pills(d, 40, 36, ORANGE) + 26
    f = F(ALLURA, 90)
    ink(d, (40, y), BRAND, f, WHITE, 4)
    y += adv(f, BRAND, 18)
    y = series(d, "HOLMES INVESTIGATES", 40, y) + 14
    title_stack(d, ["JACK THE", "RIPPER'S", "NOTEBOOK"], [104, 114, 138], ANTON, 40, y, 540, "left", 7, IVORY)
    credit(d)
    return Image.alpha_composite(img, ov).convert("RGB"), "Classic ivory Anton formula, fog doorway"


COVER_FNS = [cover_01, cover_02, cover_03, cover_04, cover_05, cover_06, cover_07, cover_08, cover_09, cover_10]


def make_yt_thumb(cover: Image.Image, bg_art: Image.Image, variant: int) -> Image.Image:
    """16:9 with ORIGINAL square cover on LEFT as clean plate — not stretched."""
    # cinematic right background from same story art, graded differently
    bg = grade(bg_art.resize((YW, YH), Image.Resampling.LANCZOS), ["navy", "london_teal", "amber", "crime", "whitechapel"][variant % 5])
    # darken whole, stronger on right text zone
    a = np.array(bg.convert("RGBA")).astype(np.float32)
    Hh, Ww = a.shape[:2]
    xx = np.linspace(0, 1, Ww)[None, :]
    # left a bit darker behind cover, right moderate for text
    left = np.clip(1 - xx / 0.45, 0, 1) ** 1.1 * 0.55
    right = np.clip((xx - 0.4) / 0.5, 0, 1) ** 1.2 * 0.65
    fade = np.maximum(left, right)
    a[..., :3] = a[..., :3] * (1 - fade[..., None]) * 0.95
    # vignette
    yy, xxg = np.mgrid[0:Hh, 0:Ww]
    vig = np.clip((((xxg - Ww / 2) / (Ww * 0.7)) ** 2 + ((yy - Hh / 2) / (Hh * 0.7)) ** 2), 0, 1)
    a[..., :3] *= (1 - vig * 0.35)[..., None]
    canvas = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")

    # square cover plate
    plate = cover.resize((COVER_SIDE, COVER_SIDE), Image.Resampling.LANCZOS).convert("RGBA")
    # thin white/ivory border
    bordered = Image.new("RGBA", (COVER_SIDE + 8, COVER_SIDE + 8), (245, 240, 230, 255))
    bordered.paste(plate, (4, 4))
    # soft shadow
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    cx, cy = 56, (YH - COVER_SIDE) // 2
    sd.rectangle([cx + 10, cy + 12, cx + COVER_SIDE + 8, cy + COVER_SIDE + 10], fill=(0, 0, 0, 120))
    shadow = shadow.filter(ImageFilter.GaussianBlur(10))
    canvas = Image.alpha_composite(canvas, shadow)
    canvas.paste(bordered, (cx, cy), bordered)

    # RIGHT branding / title (does not replace the cover)
    ov = Image.new("RGBA", (YW, YH), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    rx = cx + COVER_SIDE + 48
    # script
    f = F(GV, 64)
    ink(d, (rx, 70), BRAND, f, WHITE, 3)
    y = 70 + adv(f, BRAND, 18)
    y = series(d, "HOLMES INVESTIGATES", rx, y) + 16
    # supporting large title on right (readable) — cover already has full title
    title_stack(d, ["JACK THE", "RIPPER'S", "NOTEBOOK"], [58, 68, 86], ANTON, rx, y, YW - rx - 40, "left", 6, IVORY)
    # bottom slim bar
    bar = Image.new("RGBA", (YW, 48), (0, 0, 0, 230))
    canvas.paste(bar, (0, YH - 48), bar)
    f = F(SAB, 15)
    d2 = ImageDraw.Draw(ov)
    ink(d2, (28, YH - 34), CREDIT, f, WHITE, 1)
    tw, _ = wh(f, FULL)
    ink(d2, (YW - 28 - tw, YH - 34), FULL, f, GOLD, 1)

    out = Image.alpha_composite(canvas, ov).convert("RGB")
    assert out.size == (YW, YH)
    return out


def main():
    covers = []
    diffs = []
    for i, fn in enumerate(COVER_FNS, 1):
        base = load_art(i - 1)
        cover, desc = fn(base)
        assert cover.size == (S, S)
        name = f"book_cover_{i:02d}.jpg"
        cover.save(OUT / name, quality=95)
        cover.save(DEST_C / name, quality=95)
        covers.append(cover)
        diffs.append(f"{i}. SQUARE COVER: {desc}")
        print("COVER", i, cover.size, desc)

    # YT thumbs from each cover
    for i, cover in enumerate(covers, 1):
        bg = load_art(i - 1)
        thumb = make_yt_thumb(cover, bg, i)
        name = f"yt_with_cover_{i:02d}.jpg"
        thumb.save(OUT / name, quality=95)
        thumb.save(DEST_Y / name, quality=95)
        print("YT", i, thumb.size)

    # Separate contact sheets (internal QA only — user primary = individual covers)
    def sheet(paths, cols, tw, th, out_name, dest):
        rows = (len(paths) + cols - 1) // cols
        sh = Image.new("RGB", (cols * tw + 20, rows * th + 20), (10, 10, 12))
        for idx, p in enumerate(paths):
            r, c = divmod(idx, cols)
            im = Image.open(p).resize((tw - 6, th - 6), Image.Resampling.LANCZOS)
            sh.paste(im, (10 + c * tw + 3, 10 + r * th + 3))
        sh.save(OUT / out_name, quality=90)
        sh.save(dest / out_name, quality=90)

    sheet([DEST_C / f"book_cover_{i:02d}.jpg" for i in range(1, 11)], 5, 220, 220, "book_covers_sq10_contact.jpg", DEST_C)
    sheet([DEST_Y / f"yt_with_cover_{i:02d}.jpg" for i in range(1, 11)], 5, 320, 180, "yt_with_cover10_contact.jpg", DEST_Y)

    (DEST_C / "DIFFS.txt").write_text("\n".join(diffs) + "\n")
    (DEST_Y / "README.txt").write_text(
        "Each yt_with_cover_XX.jpg is 1280x720 with the matching book_cover_XX.jpg "
        "as an undistorted square plate on the LEFT (~520px) plus right-side branding.\n"
    )

    zc = "/workspace/output/sherlock_demo_v5/covers_book_sq10.zip"
    zy = "/workspace/output/sherlock_demo_v5/thumbs_yt_with_cover10.zip"
    with zipfile.ZipFile(zc, "w") as z:
        for p in sorted(DEST_C.glob("book_cover_*.jpg")):
            z.write(p, p.name)
        z.write(DEST_C / "DIFFS.txt", "DIFFS.txt")
    with zipfile.ZipFile(zy, "w") as z:
        for p in sorted(DEST_Y.glob("yt_with_cover_*.jpg")):
            z.write(p, p.name)
        z.write(DEST_Y / "README.txt", "README.txt")
    # combined
    zboth = "/workspace/output/sherlock_demo_v5/bookcovers_and_yt_thumbs10.zip"
    with zipfile.ZipFile(zboth, "w") as z:
        for p in sorted(DEST_C.glob("book_cover_*.jpg")):
            z.write(p, f"covers/{p.name}")
        for p in sorted(DEST_Y.glob("yt_with_cover_*.jpg")):
            z.write(p, f"youtube/{p.name}")
        z.write(DEST_C / "DIFFS.txt", "covers/DIFFS.txt")
        z.write(DEST_Y / "README.txt", "youtube/README.txt")
    print("ZIP covers", zc)
    print("ZIP yt", zy)
    print("ZIP both", zboth)


if __name__ == "__main__":
    main()
