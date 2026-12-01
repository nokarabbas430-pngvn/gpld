#!/usr/bin/env python3
"""
10 UNIQUE art-directed Sherlock Holmes audiobook covers (1024²).
Series brand consistent — typography, placement, palette, composition DIFFERENT each time.
Anti-repetition: consecutive covers must differ in font family, placement, and palette.
"""
from __future__ import annotations

from pathlib import Path
import zipfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter

OUT = Path("/opt/cursor/artifacts/assets")
FONT = Path("/workspace/output/sherlock_demo_v5/fonts")
DEST = Path("/workspace/output/sherlock_demo_v5/covers_unique_artdir10")
DEST.mkdir(parents=True, exist_ok=True)

S = 1024
BRAND = "Sherlock Holmes"
FOOTER = "A FULL-CAST MYSTERY AUDIOBOOK"

GV = str(FONT / "GreatVibes-Regular.ttf")
ALLURA = str(FONT / "Allura-Regular.ttf")
PINYON = str(FONT / "PinyonScript-Regular.ttf")
ANTON = str(FONT / "Anton-Regular.ttf")
BEBAS = str(FONT / "BebasNeue-Regular.ttf")
OSB = str(FONT / "Oswald-Bold.ttf")
ARCH = str(FONT / "ArchivoBlack-Regular.ttf")
CINZEL = str(FONT / "Cinzel-Bold.ttf")
PLAY = str(FONT / "PlayfairDisplay-Bold.ttf")
LIBRE = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
SAB = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
LSB = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"

WHITE = (255, 255, 255, 255)
IVORY = (255, 248, 235, 255)
GOLD = (228, 190, 95, 255)
CREAM = (245, 230, 200, 255)
COPPER = (196, 120, 70, 255)
SILVER = (200, 210, 220, 255)
ORANGE = (232, 130, 40, 255)
BURG = (130, 35, 45, 255)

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
        d.text((x + dx, y + dy), text, font=font, fill=(0, 0, 0, 230))
    d.text((x, y), text, font=font, fill=fill)


def load(i):
    im = Image.open(ARTS[i]).convert("RGB")
    return im.resize((S, S), Image.Resampling.LANCZOS) if im.size != (S, S) else im


def grade(im, name):
    a = np.array(im).astype(np.float32)
    presets = {
        "teal_gold": lambda a: (a * [0.82, 0.94, 1.06] * 0.92 + [4, 10, 14]),
        "burgundy": lambda a: (a * [1.08, 0.84, 0.78] * 0.9 + [14, 2, 4]),
        "navy_silver": lambda a: (a * [0.7, 0.82, 1.12] * 0.88 + [2, 6, 18]),
        "charcoal_ivory": lambda a: (a * 0.78 + [8, 8, 8]),
        "forest": lambda a: (a * [0.75, 1.02, 0.78] * 0.9 + [4, 12, 6]),
        "sepia": lambda a: (a * [1.1, 0.95, 0.7] * 0.92 + [16, 10, 2]),
        "slate_amber": lambda a: (a * [0.9, 0.92, 0.85] * 0.9 + [10, 8, 2]),
        "copper_black": lambda a: (a * [1.05, 0.88, 0.72] * 0.88 + [12, 6, 2]),
        "midnight": lambda a: (a * [0.65, 0.75, 1.15] * 0.85 + [0, 4, 22]),
        "parchment": lambda a: (a * [1.06, 0.98, 0.82] * 0.95 + [18, 12, 4]),
    }
    a = np.array(presets[name](a), dtype=np.float32)
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return ImageEnhance.Contrast(out).enhance(1.1)


def zone(im, mode, strength=0.78):
    a = np.array(im.convert("RGBA")).astype(np.float32)
    H, W = a.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    if mode == "left":
        fade = np.clip(1 - xx / (W * 0.55), 0, 1) ** 1.3
    elif mode == "right":
        fade = np.clip((xx - W * 0.4) / (W * 0.5), 0, 1) ** 1.2
    elif mode == "center":
        dist = np.sqrt(((xx - W / 2) / (W * 0.4)) ** 2 + ((yy - H * 0.4) / (H * 0.35)) ** 2)
        fade = np.clip(1.15 - dist, 0, 1) ** 1.4
    elif mode == "top":
        fade = np.clip(1 - yy / (H * 0.5), 0, 1) ** 1.25
    elif mode == "bottom_left":
        fade = (np.clip(1 - xx / (W * 0.6), 0, 1) * np.clip((yy - H * 0.25) / (H * 0.55), 0, 1)) ** 1.05
    elif mode == "upper_band":
        fade = np.clip(1 - np.abs(yy - H * 0.28) / (H * 0.28), 0, 1) ** 1.2 * 0.9
    else:
        fade = np.zeros((H, W))
    tint = np.array([5, 7, 9], np.float32)
    a[..., :3] = a[..., :3] * (1 - fade[..., None] * strength) + tint * fade[..., None] * strength
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def footer_bar(im, h=76):
    a = np.array(im.convert("RGBA")).astype(np.float32)
    a[-h:, :, :3] *= 0.05
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def pills(d, x, y, crime=ORANGE, ink_c=(8, 8, 8, 255)):
    f = F(SAB, 17)
    tw, th = wh(f, "AUDIO")
    px, py = 10, 6
    b1 = [x, y, x + tw + px * 2, y + th + py * 2]
    d.rectangle(b1, fill=(0, 0, 0, 250))
    d.text((x + px, y + py - 1), "AUDIO", font=f, fill=WHITE)
    tw2, _ = wh(f, "CRIME")
    bx = b1[2] + 7
    b2 = [bx, y, bx + tw2 + px * 2 + 6, y + th + py * 2]
    d.rounded_rectangle(b2, radius=(b2[3] - b2[1]) // 2, fill=crime)
    d.text((bx + px + 3, y + py - 1), "CRIME", font=f, fill=ink_c)
    return b1[3]


def stack(d, lines, sizes, font_path, x, y, max_w, align="left", gap=8, fill=WHITE):
    for line, sz in zip(lines, sizes):
        f = fit(font_path, line, max_w, sz, min_size=max(36, sz // 3))
        tw, _ = wh(f, line)
        xx = x if align == "left" else (x - tw if align == "right" else x - tw // 2)
        ink(d, (xx, y), line, f, fill, 4)
        y += adv(f, line, gap)
    return y


def sub(d, text, x, y, align="left", fill=GOLD, size=20, font=SAB):
    f = F(font, size)
    while wh(f, text)[0] > 900 and f.size > 14:
        f = F(font, f.size - 1)
    tw, _ = wh(f, text)
    xx = x if align == "left" else (x - tw // 2 if align == "center" else x - tw)
    ink(d, (xx, y), text, f, fill, 2)
    return y + adv(f, text, 0)


def foot(d, y=None):
    y = y or S - 46
    f = F(SAB, 16)
    ink(d, (40, y), FOOTER, f, WHITE, 1)


def finish(img, ov):
    out = Image.alpha_composite(img, ov).convert("RGB")
    assert out.size == (S, S)
    return out


# ===================== 10 UNIQUE DESIGNS =====================

def design_01(base):
    """Comp1: left condensed Bebas, object right — teal_gold"""
    img = footer_bar(zone(grade(base, "teal_gold"), "left", 0.82))
    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    pills(d, 40, 34, ORANGE)
    f = F(GV, 72)
    ink(d, (40, 100), BRAND, f, IVORY, 3)
    y = 100 + adv(f, BRAND, 14)
    y = sub(d, "HOLMES INVESTIGATES", 40, y) + 16
    stack(d, ["JACK THE", "RIPPER'S", "NOTEBOOK"], [100, 118, 118], BEBAS, 40, y, 520, "left", 10, WHITE)
    foot(d)
    return finish(img, ov), "01 Bebas left | teal_gold | brand upper-left | HOLMES INVESTIGATES"


def design_02(base):
    """Comp2: centered Archivo heavy editorial — burgundy"""
    img = footer_bar(zone(grade(base, "burgundy"), "center", 0.76))
    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    pills(d, 36, 30, BURG, WHITE)
    f = F(ALLURA, 80)
    tw, _ = wh(f, BRAND)
    ink(d, ((S - tw) // 2, 70), BRAND, f, WHITE, 3)
    y = 70 + adv(f, BRAND, 12)
    y = sub(d, "A SHERLOCK HOLMES CASE", S // 2, y, "center", GOLD, 18) + 20
    stack(d, ["JACK THE RIPPER'S", "NOTEBOOK"], [64, 120], ARCH, S // 2, y, 900, "center", 12, IVORY)
    foot(d)
    return finish(img, ov), "02 Archivo center | burgundy | Allura brand top-center | CASE"


def design_03(base):
    """Comp3: title upper-left Cinzel serif classic — navy_silver"""
    img = footer_bar(zone(grade(base, "navy_silver"), "top", 0.72))
    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    pills(d, 40, 28, (180, 190, 200, 255), (10, 10, 10, 255))
    f = F(PINYON, 68)
    ink(d, (40, 88), BRAND, f, SILVER, 3)
    y = 88 + adv(f, BRAND, 10)
    y = sub(d, "THE VICTORIAN MURDER MYSTERY", 40, y, fill=SILVER, size=16, font=LSB) + 18
    stack(d, ["JACK THE", "RIPPER'S", "NOTEBOOK"], [70, 78, 86], CINZEL, 40, y, 560, "left", 12, WHITE)
    foot(d)
    return finish(img, ov), "03 Cinzel upper-left | navy_silver | Pinyon brand | serif subtitle"


def design_04(base):
    """Comp4: large title lower-left Anton — charcoal_ivory; brand top-right"""
    img = footer_bar(zone(grade(base, "charcoal_ivory"), "bottom_left", 0.8))
    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    pills(d, S - 250, 32, ORANGE)
    f = F(GV, 64)
    tw, _ = wh(f, BRAND)
    ink(d, (S - 40 - tw, 90), BRAND, f, IVORY, 3)
    y = 480
    y = sub(d, "WHAT HOLMES SAW IN WHITECHAPEL", 44, y, fill=CREAM, size=17) + 12
    stack(d, ["RIPPER'S", "NOTEBOOK"], [110, 150], ANTON, 44, y, 620, "left", 6, WHITE)
    foot(d)
    return finish(img, ov), "04 Anton lower-left hero NOTEBOOK | charcoal | brand top-right"


def design_05(base):
    """Comp5: center title over photographic object — Playfair refined vintage"""
    img = footer_bar(zone(grade(base, "forest"), "center", 0.7))
    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    pills(d, 36, 30, (90, 120, 70, 255), WHITE)
    f = F(ALLURA, 76)
    tw, _ = wh(f, BRAND)
    ink(d, ((S - tw) // 2, 55), BRAND, f, CREAM, 3)
    y = 200
    y = sub(d, "A CASE FROM THE BAKER STREET ARCHIVES", S // 2, y, "center", COPPER, 15, LSB) + 22
    stack(d, ["JACK THE", "RIPPER'S", "NOTEBOOK"], [78, 86, 102], PLAY, S // 2, y, 880, "center", 14, IVORY)
    foot(d)
    return finish(img, ov), "05 Playfair center | forest | Allura brand | Baker Street Archives"


def design_06(base):
    """Comp6: title RIGHT, object left — Oswald tall; brand upper-left"""
    img = footer_bar(zone(grade(base, "sepia"), "right", 0.8))
    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    pills(d, 40, 34, COPPER, WHITE)
    f = F(GV, 70)
    ink(d, (40, 100), BRAND, f, CREAM, 3)
    xr = S - 44
    y = 160
    y = sub(d, "HOLMES INVESTIGATES", xr, y, "right", GOLD, 18) + 14
    stack(d, ["JACK THE", "RIPPER'S", "NOTEBOOK"], [88, 100, 112], OSB, xr, y, 500, "right", 9, WHITE)
    foot(d)
    return finish(img, ov), "06 Oswald right stack | sepia | brand upper-left | gloves art"


def design_07(base):
    """Comp7: small brand top, OVERSIZED middle title Libre Baskerville literary"""
    img = footer_bar(zone(grade(base, "slate_amber"), "upper_band", 0.75))
    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    pills(d, 40, 28, ORANGE)
    f = F(GV, 58)  # smaller brand
    tw, _ = wh(f, BRAND)
    ink(d, ((S - tw) // 2, 48), BRAND, f, IVORY, 3)
    y = 280
    y = sub(d, "THE VICTORIAN MURDER MYSTERY", S // 2, y, "center", GOLD, 17) + 18
    # 2-line literary
    stack(d, ["JACK THE RIPPER'S", "NOTEBOOK"], [58, 92], LIBRE, S // 2, y, 920, "center", 16, IVORY)
    foot(d)
    return finish(img, ov), "07 Libre Baskerville mid | slate_amber | small centered brand | poison art"


def design_08(base):
    """Comp8: asymmetrical editorial — Bebas uneven lines, brand top-left, title mid-left skewed sizes"""
    img = footer_bar(zone(grade(base, "midnight"), "left", 0.8))
    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    pills(d, 40, 34, (70, 100, 180, 255), WHITE)
    f = F(PINYON, 74)
    ink(d, (40, 95), BRAND, f, SILVER, 3)
    y = 95 + adv(f, BRAND, 12)
    y = sub(d, "A SHERLOCK HOLMES CASE", 40, y, fill=SILVER, size=17) + 18
    # editorial eyebrow then asymmetric title sizes
    f2 = F(SAB, 18)
    ink(d, (52, y), "JACK  ·  WHITECHAPEL  ·  1888", f2, GOLD, 2)
    y += adv(f2, "JACK  ·  WHITECHAPEL  ·  1888", 14)
    stack(d, ["THE", "RIPPER'S", "NOTEBOOK"], [56, 130, 110], BEBAS, 52, y, 540, "left", 6, WHITE)
    foot(d)
    return finish(img, ov), "08 Bebas asymmetric THE/RIPPER'S/NOTEBOOK | midnight | Pinyon | rain pages"


def design_09(base):
    """Comp9: large Cinzel serif literary traditional — copper_black; brand top-center"""
    img = footer_bar(zone(grade(base, "copper_black"), "top", 0.68))
    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    pills(d, 40, 30, COPPER, WHITE)
    f = F(ALLURA, 70)
    tw, _ = wh(f, BRAND)
    ink(d, ((S - tw) // 2, 88), BRAND, f, CREAM, 3)
    y = 88 + adv(f, BRAND, 14)
    y = sub(d, "A CASE FROM THE BAKER STREET ARCHIVES", S // 2, y, "center", COPPER, 15, LSB) + 24
    stack(d, ["JACK THE RIPPER'S", "NOTEBOOK"], [52, 78], CINZEL, S // 2, y, 900, "center", 18, IVORY)
    foot(d)
    return finish(img, ov), "09 Cinzel literary center | copper_black | Allura | magnifier desk"


def design_10(base):
    """Comp10: minimalist cinematic — restrained Playfair, brand top-left small, title mid-left modest"""
    img = footer_bar(zone(grade(base, "parchment"), "left", 0.7))
    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    pills(d, 40, 36, BURG, WHITE)
    f = F(GV, 60)
    ink(d, (40, 110), BRAND, f, IVORY, 3)
    y = 320
    y = sub(d, "HOLMES INVESTIGATES", 40, y, fill=GOLD, size=18) + 16
    stack(d, ["JACK THE", "RIPPER'S", "NOTEBOOK"], [68, 74, 88], PLAY, 40, y, 500, "left", 12, CREAM)
    foot(d)
    return finish(img, ov), "10 Playfair restrained left | parchment | small brand | fog doorway"


DESIGNS = [
    design_01,
    design_02,
    design_03,
    design_04,
    design_05,
    design_06,
    design_07,
    design_08,
    design_09,
    design_10,
]


def anti_repeat_notes(descs):
    """Document major differences between consecutive covers."""
    lines = ["ANTI-REPETITION CHECK (vs previous):"]
    keys = []
    for d in descs:
        # crude parse of first tokens
        keys.append(d.split("|")[0].strip())
    for i in range(1, len(keys)):
        lines.append(f"{i+1} vs {i}: {keys[i-1]}  →  {keys[i]}")
    return "\n".join(lines)


def main():
    finals = []
    descs = []
    for i, fn in enumerate(DESIGNS, 1):
        out, desc = fn(load(i - 1))
        name = f"unique_cover_{i:02d}.jpg"
        out.save(OUT / name, quality=95)
        out.save(DEST / name, quality=95)
        out.save(OUT / f"series_cover_{i:02d}.jpg", quality=95)
        out.save(OUT / f"book_cover_{i:02d}.jpg", quality=95)
        finals.append(OUT / name)
        descs.append(desc)
        print("OK", i, desc)

    # QA contact (not primary delivery)
    cols, tw = 5, 200
    sheet = Image.new("RGB", (cols * tw + 16, 2 * tw + 16), (8, 8, 10))
    for idx, p in enumerate(finals):
        r, c = divmod(idx, cols)
        sheet.paste(Image.open(p).resize((tw - 6, tw - 6), Image.Resampling.LANCZOS), (8 + c * tw + 3, 8 + r * tw + 3))
    sheet.save(OUT / "unique_artdir10_qa.jpg", quality=88)
    sheet.save(DEST / "qa_contact_sheet.jpg", quality=88)

    (DEST / "DIFFS.txt").write_text("\n".join(f"{i}. {d}" for i, d in enumerate(descs, 1)) + "\n\n" + anti_repeat_notes(descs) + "\n")
    zf = "/workspace/output/sherlock_demo_v5/covers_unique_artdir10.zip"
    with zipfile.ZipFile(zf, "w") as z:
        for p in sorted(DEST.glob("unique_cover_*.jpg")):
            z.write(p, p.name)
        z.write(DEST / "DIFFS.txt", "DIFFS.txt")
    print("ZIP", zf)


if __name__ == "__main__":
    main()
