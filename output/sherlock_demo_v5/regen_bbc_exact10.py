#!/usr/bin/env python3
"""
10 demos matching Drive Agatha Christie / BBC Audio Crime typography EXACTLY.

Observed competitor system (from Drive square refs):
1) Top-left: black "AUDIO" chip + colored "CRIME" pill
2) Large white signature script author (often slight tilt)
3) Small BRIGHT YELLOW series line (like "HERCULE POIROT IN")
4) MASSIVE condensed white title; ONE hero word much larger
5) Title LEFT (or bottom-left / center) in clear dark negative space; art stays RIGHT/bottom
6) Solid BLACK bottom bar with small white credit caps
7) High contrast white/cream on dark — never thin gold-on-brown mud
"""
from __future__ import annotations

from pathlib import Path
import math
import zipfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = Path("/opt/cursor/artifacts/assets")
FONT = Path("/workspace/output/sherlock_demo_v5/fonts")
DEST = Path("/workspace/output/sherlock_demo_v5/covers_bbc_exact10")
DEST.mkdir(parents=True, exist_ok=True)
REFS = Path("/workspace/output/sherlock_demo_v5/drive_agatha_bbc_refs")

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
SAB = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
SAR = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"

WHITE = (255, 255, 255, 255)
CREAM = (255, 246, 220, 255)
YELLOW = (255, 214, 70, 255)  # BBC series yellow
ORANGE = (242, 140, 40, 255)
PURPLE = (150, 70, 160, 255)
PINK = (200, 70, 130, 255)
MAROON = (120, 40, 45, 255)
CYAN = (170, 220, 230, 255)

W = H = 1024
SERIES = "HOLMES INVESTIGATES"
CREDIT = "A FULL-CAST MYSTERY AUDIOBOOK"
FULL = "FULL AUDIOBOOK"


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


def ink(d, xy, text, font, fill, off=4):
    x, y = xy
    for dx, dy in [(off, off), (off + 1, off), (off, off + 1), (off + 2, off + 2)]:
        d.text((x + dx, y + dy), text, font=font, fill=(0, 0, 0, 240))
    d.text((x, y), text, font=font, fill=fill)


def left_zone(img, width=560, strength=0.82):
    """BBC-like: dark left negative space for type; keep right art readable."""
    a = np.array(img.convert("RGBA")).astype(np.float32)
    Hh, Ww = a.shape[:2]
    xx = np.linspace(0, 1, Ww)[None, :]
    # soft left darken
    fade = np.clip(1 - (xx - 0.02) / (width / Ww), 0, 1) ** 1.35
    tint = np.array([8, 10, 12], np.float32)
    alpha = (fade * strength)[..., None]
    a[..., :3] = a[..., :3] * (1 - alpha) + tint * alpha
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def center_zone(img, strength=0.7):
    a = np.array(img.convert("RGBA")).astype(np.float32)
    Hh, Ww = a.shape[:2]
    yy, xx = np.mgrid[0:Hh, 0:Ww]
    cx, cy = Ww / 2, Hh * 0.38
    dist = np.sqrt(((xx - cx) / (Ww * 0.42)) ** 2 + ((yy - cy) / (Hh * 0.32)) ** 2)
    wgt = np.clip(1.15 - dist, 0, 1) ** 1.5
    tint = np.array([6, 8, 10], np.float32)
    alpha = (wgt * strength)[..., None]
    a[..., :3] = a[..., :3] * (1 - alpha) + tint * alpha
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def bottom_black_bar(img, h=92):
    a = np.array(img.convert("RGBA")).astype(np.float32)
    Hh, Ww = a.shape[:2]
    a[Hh - h :, :, :3] = a[Hh - h :, :, :3] * 0.08
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def brand_pills(d, x, y, crime=ORANGE, crime_ink=(8, 8, 8, 255)):
    """Exact BBC pair: black AUDIO + colored CRIME pill."""
    f = F(SAB, 20)
    tw, th = wh(f, "AUDIO")
    pad_x, pad_y = 14, 9
    b1 = [x, y, x + tw + pad_x * 2, y + th + pad_y * 2]
    d.rectangle(b1, fill=(0, 0, 0, 250))
    d.text((x + pad_x, y + pad_y - 1), "AUDIO", font=f, fill=WHITE)

    tw2, th2 = wh(f, "CRIME")
    bx = b1[2] + 10
    b2 = [bx, y, bx + tw2 + pad_x * 2 + 10, y + th2 + pad_y * 2]
    r = (b2[3] - b2[1]) // 2
    d.rounded_rectangle(b2, radius=r, fill=crime)
    d.text((bx + pad_x + 5, y + pad_y - 1), "CRIME", font=f, fill=crime_ink)
    return b1[3]


def script_author(d, text, y, size=96, font_path=GV, tilt=False, x_center=None):
    f = F(font_path, size)
    tw, _ = wh(f, text)
    if x_center is None:
        x_center = W // 2
    x = x_center - tw // 2
    if not tilt:
        ink(d, (x, y), text, f, WHITE, 5)
        return y + adv(f, text, 0)

    # slight upward tilt like BBC signature
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ink(ld, (x, y), text, f, WHITE, 5)
    rotated = layer.rotate(3.5, resample=Image.Resampling.BICUBIC, center=(x_center, y + 40))
    return rotated, y + adv(f, text, 0)


def series_line(d, text, x, y, align="left"):
    f = F(SAB, 26)
    tw, _ = wh(f, text)
    xx = x if align == "left" else (x - tw // 2 if align == "center" else x - tw)
    ink(d, (xx, y), text, f, YELLOW, 2)
    return y + adv(f, text, 0)


def title_stack(d, lines, sizes, font_path, x, y, max_w, align="left", gap=10, fill=WHITE):
    """BBC condensed title: tight leading, collision-safe via bbox bottom."""
    for line, sz in zip(lines, sizes):
        f = fit(font_path, line, max_w, sz, min_size=max(44, sz // 3))
        tw, _ = wh(f, line)
        if align == "left":
            xx = x
        elif align == "right":
            xx = x - tw
        else:
            xx = x - tw // 2
        ink(d, (xx, y), line, f, fill, 5)
        y += adv(f, line, gap)
    return y


def credit_on_bar(d, y=948, left=CREDIT, right=None):
    f = F(SAB, 20)
    ink(d, (36, y), left, f, WHITE, 2)
    if right:
        fr = F(SAB, 22)
        tw, _ = wh(fr, right)
        ink(d, (W - 36 - tw, y), right, fr, ORANGE, 2)


def base(art_path):
    im = Image.open(art_path).convert("RGBA")
    if im.size != (W, H):
        im = im.resize((W, H), Image.Resampling.LANCZOS)
    return im


# ---------- 10 LAYOUTS FROM DRIVE REFS ----------

def layout_01_peril_left(art):
    """Ref Peril at End House: left stack, first word HERO, yellow series, black bar."""
    img = left_zone(art, 580, 0.85)
    img = bottom_black_bar(img, 96)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    y = brand_pills(d, 36, 34, ORANGE) + 28

    # script more left-biased like BBC
    f = F(GV, 92)
    ink(d, (36, y), "Sherlock Holmes", f, WHITE, 5)
    y += adv(f, "Sherlock Holmes", 22)

    y = series_line(d, SERIES, 36, y) + 16
    # PERIL-style: first line huge
    y = title_stack(d, ["JACK", "THE RIPPER'S", "NOTEBOOK"], [168, 78, 92], ANTON, 36, y, 540, "left", gap=8)
    y += 12
    f = F(SAR, 28)
    ink(d, (36, y), "What Holmes Saw in Whitechapel", f, WHITE, 2)
    credit_on_bar(d, 952, CREDIT, FULL)
    return Image.alpha_composite(img, ov).convert("RGB"), "Peril-left: JACK 168pt hero, yellow series, orange CRIME, black bar"


def layout_02_abc_left(art):
    """Ref ABC Murders: left title, last word larger, purple CRIME, tilted script feel."""
    img = left_zone(art, 600, 0.8)
    img = bottom_black_bar(img, 96)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    y = brand_pills(d, 36, 34, PURPLE, WHITE) + 22

    rot, y2 = script_author(d, "Sherlock Holmes", y, 100, ALLURA, tilt=True, x_center=340)
    ov = Image.alpha_composite(ov, rot)
    d = ImageDraw.Draw(ov)
    y = y2 + 18

    y = series_line(d, "A SHERLOCK HOLMES CASE", 36, y) + 14
    y = title_stack(d, ["JACK THE", "RIPPER'S", "NOTEBOOK"], [86, 100, 148], ANTON, 36, y, 560, "left", gap=6)
    credit_on_bar(d, 952, CREDIT, FULL)
    return Image.alpha_composite(img, ov).convert("RGB"), "ABC-left: tilted Allura script, NOTEBOOK 148pt, purple CRIME"


def layout_03_endless_bottom(art):
    """Ref Endless Night: script top, huge bottom-left title (NIGHT-style)."""
    img = left_zone(art, 640, 0.72)
    # extra dark lower-left for ENDLESS/NIGHT zone
    a = np.array(img).astype(np.float32)
    Hh, Ww = a.shape[:2]
    yy, xx = np.mgrid[0:Hh, 0:Ww]
    mask = ((xx < 620) & (yy > 520)).astype(np.float32)
    mask = mask * 0.55
    a[..., :3] = a[..., :3] * (1 - mask[..., None])
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
    img = bottom_black_bar(img, 88)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    brand_pills(d, 36, 34, YELLOW)
    f = F(GV, 88)
    tw, _ = wh(f, "Sherlock Holmes")
    ink(d, ((W - tw) // 2 - 40, 100), "Sherlock Holmes", f, WHITE, 5)

    y = 560
    y = title_stack(d, ["RIPPER'S", "NOTEBOOK"], [110, 170], ANTON, 40, y, 580, "left", gap=4)
    credit_on_bar(d, 958, CREDIT, None)
    return Image.alpha_composite(img, ov).convert("RGB"), "Endless-bottom: NOTEBOOK 170pt bottom-left, yellow CRIME, top script"


def layout_04_crooked_left(art):
    """Ref Crooked House: left 2-line huge white title, script above, pill credit."""
    img = left_zone(art, 560, 0.88)
    img = bottom_black_bar(img, 100)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    y = brand_pills(d, 36, 36, (90, 110, 140, 255), WHITE) + 30
    f = F(GV, 86)
    ink(d, (36, y), "Sherlock Holmes", f, WHITE, 5)
    y += adv(f, "Sherlock Holmes", 28)
    y = title_stack(d, ["JACK THE", "RIPPER'S", "NOTEBOOK"], [120, 120, 120], ANTON, 36, y, 520, "left", gap=6)
    # pill credit like Crooked House
    f = F(SAB, 18)
    t = CREDIT
    tw, th = wh(f, t)
    bx, by = (W - tw) // 2 - 20, 930
    d.rounded_rectangle([bx, by, bx + tw + 40, by + th + 18], radius=20, fill=(0, 0, 0, 250))
    d.text((bx + 20, by + 8), t, font=f, fill=WHITE)
    return Image.alpha_composite(img, ov).convert("RGB"), "Crooked-left: equal Anton 120pt 3-line, blue-grey CRIME, pill credit"


def layout_05_elephants_center(art):
    """Ref Elephants Can Remember: centered dense title block, series above, black credit."""
    img = center_zone(art, 0.78)
    img = bottom_black_bar(img, 110)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    # top wood-like dark strip for script
    a = np.array(img).astype(np.float32)
    a[:130, :, :3] = a[:130, :, :3] * 0.25
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
    brand_pills(d, 36, 28, ORANGE)
    f = F(GV, 90)
    tw, _ = wh(f, "Sherlock Holmes")
    ink(d, ((W - tw) // 2, 70), "Sherlock Holmes", f, WHITE, 5)
    y = 250
    y = series_line(d, SERIES, W // 2, y, align="center") + 18
    y = title_stack(
        d,
        ["JACK THE RIPPER'S", "NOTEBOOK"],
        [78, 130],
        ANTON,
        W // 2,
        y,
        900,
        "center",
        gap=8,
        fill=CREAM,
    )
    # two-line credit like Elephants
    f1 = F(SAB, 18)
    f2 = F(SAB, 26)
    ink(d, (36, 920), "A FULL-CAST", f1, WHITE, 2)
    ink(d, (36, 948), "MYSTERY AUDIOBOOK", f2, WHITE, 2)
    return Image.alpha_composite(img, ov).convert("RGB"), "Elephants-center: cream Anton center, 2-line black credit left"


def layout_06_mcginty_dead(art):
    """Ref Mrs McGinty's Dead: left stack, LAST word enormous."""
    img = left_zone(art, 600, 0.84)
    img = bottom_black_bar(img, 96)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    y = brand_pills(d, 36, 34, ORANGE, WHITE) + 24
    rot, y2 = script_author(d, "Sherlock Holmes", y, 94, GV, tilt=True, x_center=360)
    ov = Image.alpha_composite(ov, rot)
    d = ImageDraw.Draw(ov)
    y = y2 + 16
    y = series_line(d, SERIES, 36, y) + 14
    y = title_stack(d, ["JACK THE RIPPER'S", "NOTEBOOK"], [72, 176], ANTON, 36, y, 580, "left", gap=4)
    credit_on_bar(d, 952, CREDIT, "UNABRIDGED")
    return Image.alpha_composite(img, ov).convert("RGB"), "McGinty: NOTEBOOK 176pt hero last-word, tilted script"


def layout_07_sparkling_bebas(art):
    """Sparkling Cyanide-ish: Bebas left stack, clean gaps, orange CRIME."""
    img = left_zone(art, 560, 0.86)
    img = bottom_black_bar(img, 96)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    y = brand_pills(d, 36, 34, ORANGE) + 26
    f = F(ALLURA, 96)
    ink(d, (36, y), "Sherlock Holmes", f, WHITE, 5)
    y += adv(f, "Sherlock Holmes", 20)
    y = series_line(d, SERIES, 36, y) + 16
    y = title_stack(d, ["JACK THE", "RIPPER'S", "NOTEBOOK"], [118, 130, 130], BEBAS, 36, y, 520, "left", gap=10)
    y += 10
    f = F(SAR, 26)
    ink(d, (36, y), "What Holmes Saw in Whitechapel", f, CREAM, 2)
    credit_on_bar(d, 952, CREDIT, FULL)
    return Image.alpha_composite(img, ov).convert("RGB"), "Sparkling-Bebas: left Bebas 118–130, Allura script, yellow series"


def layout_08_collection_center(art):
    """Refs Glass Darkly / Last Seance: center stack, alternating cream/cyan colors."""
    img = center_zone(art, 0.8)
    img = bottom_black_bar(img, 88)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    brand_pills(d, 36, 30, PINK, WHITE)
    f = F(GV, 92)
    tw, _ = wh(f, "Sherlock Holmes")
    ink(d, ((W - tw) // 2, 90), "Sherlock Holmes", f, WHITE, 5)
    y = 220
    lines = [("JACK THE RIPPER'S", CREAM, 72), ("NOTEBOOK", CYAN, 96), ("WHITECHAPEL 1888", CREAM, 56)]
    for text, col, sz in lines:
        f = fit(ANTON, text, 920, sz, 44)
        tw, _ = wh(f, text)
        ink(d, ((W - tw) // 2, y), text, f, col, 5)
        y += adv(f, text, 14)
    credit_on_bar(d, 958, CREDIT, None)
    return Image.alpha_composite(img, ov).convert("RGB"), "Collection-center: cream/cyan alternating Anton, pink CRIME"


def layout_09_links_right(art):
    """Right-heavy Links-style: title right, 1888 left, red CRIME."""
    # darken right for text
    a = np.array(art.convert("RGBA")).astype(np.float32)
    Hh, Ww = a.shape[:2]
    xx = np.linspace(0, 1, Ww)[None, :]
    fade = np.clip((xx - 0.35) / 0.45, 0, 1) ** 1.2
    tint = np.array([6, 8, 10], np.float32)
    a[..., :3] = a[..., :3] * (1 - fade[..., None] * 0.8) + tint * fade[..., None] * 0.8
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
    img = bottom_black_bar(img, 96)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    brand_pills(d, W - 280, 34, (200, 40, 40, 255), WHITE)

    f = F(ANTON, 96)
    ink(d, (40, 120), "1888", f, YELLOW, 4)
    f = F(SAB, 24)
    ink(d, (40, 230), "WHITECHAPEL", f, YELLOW, 2)

    xr = W - 40
    y = 120
    f = F(GV, 78)
    tw, _ = wh(f, "Sherlock Holmes")
    ink(d, (xr - tw, y), "Sherlock Holmes", f, WHITE, 5)
    y += adv(f, "Sherlock Holmes", 20)
    y = series_line(d, SERIES, xr, y, align="right") + 14
    y = title_stack(d, ["JACK THE", "RIPPER'S", "NOTEBOOK"], [92, 110, 120], ARCH, xr, y, 500, "right", gap=8)
    credit_on_bar(d, 952, CREDIT, FULL)
    return Image.alpha_composite(img, ov).convert("RGB"), "Links-right: Archivo right stack, 1888 left, red CRIME"


def layout_10_poirot_classic(art):
    """Classic BBC Poirot formula distilled: pills + script + yellow series + 3-line Anton + bar."""
    img = left_zone(art, 590, 0.86)
    img = bottom_black_bar(img, 100)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    y = brand_pills(d, 40, 36, ORANGE) + 30
    f = F(GV, 98)
    ink(d, (40, y), "Sherlock Holmes", f, WHITE, 5)
    y += adv(f, "Sherlock Holmes", 24)
    y = series_line(d, SERIES, 40, y) + 18
    # classic: middle weight lines, NOTEBOOK slightly larger
    y = title_stack(d, ["JACK THE", "RIPPER'S", "NOTEBOOK"], [110, 118, 142], ANTON, 40, y, 540, "left", gap=7)
    y += 14
    f = F(SAR, 28)
    ink(d, (40, y), "What Holmes Saw in Whitechapel", f, WHITE, 2)
    credit_on_bar(d, 948, CREDIT, FULL)
    return Image.alpha_composite(img, ov).convert("RGB"), "Classic-BBC: Anton 110/118/142, yellow series, orange CRIME, black bar"


LAYOUTS = [
    layout_01_peril_left,
    layout_02_abc_left,
    layout_03_endless_bottom,
    layout_04_crooked_left,
    layout_05_elephants_center,
    layout_06_mcginty_dead,
    layout_07_sparkling_bebas,
    layout_08_collection_center,
    layout_09_links_right,
    layout_10_poirot_classic,
]


def main():
    diffs = []
    finals = []
    for i, (art_path, fn) in enumerate(zip(arts, LAYOUTS), 1):
        out, desc = fn(base(art_path))
        name = f"cover_bbc_{i:02d}.jpg"
        out.save(OUT / name, quality=95)
        out.save(DEST / name, quality=95)
        # also refresh cover_comp_* for continuity
        out.save(OUT / f"cover_comp_{i:02d}.jpg", quality=95)
        finals.append(OUT / name)
        diffs.append((i, desc))
        print("OK", i, desc)

    # contact sheet with refs strip note
    cols, rows = 5, 2
    thumb = 360
    sheet = Image.new("RGB", (cols * thumb + 20, rows * thumb + 20), (10, 10, 12))
    for idx, p in enumerate(finals):
        r, c = divmod(idx, cols)
        sheet.paste(
            Image.open(p).resize((thumb - 8, thumb - 8), Image.Resampling.LANCZOS),
            (10 + c * thumb + 4, 10 + r * thumb + 4),
        )
    sheet.save(OUT / "bbc_exact10_contact_sheet.jpg", quality=92)
    sheet.save(DEST / "bbc_exact10_contact_sheet.jpg", quality=92)

    # ref contact for side-by-side proof
    ref_paths = sorted(REFS.glob("ref_square_*.jpg"))[:10]
    if ref_paths:
        rsheet = Image.new("RGB", (cols * thumb + 20, rows * thumb + 20), (10, 10, 12))
        for idx, p in enumerate(ref_paths):
            r, c = divmod(idx, cols)
            im = Image.open(p).convert("RGB")
            im = im.resize((thumb - 8, thumb - 8), Image.Resampling.LANCZOS)
            rsheet.paste(im, (10 + c * thumb + 4, 10 + r * thumb + 4))
        rsheet.save(OUT / "bbc_drive_refs_sheet.jpg", quality=90)
        rsheet.save(DEST / "bbc_drive_refs_sheet.jpg", quality=90)

    notes = "\n".join(f"{i}. {d}" for i, d in diffs) + "\n"
    (DEST / "DIFFS.txt").write_text(notes)
    (OUT / "bbc_exact10_DIFFS.txt").write_text(notes)

    zf = "/workspace/output/sherlock_demo_v5/covers_bbc_exact10.zip"
    with zipfile.ZipFile(zf, "w") as z:
        for p in sorted(DEST.glob("cover_bbc_*.jpg")):
            z.write(p, p.name)
        z.write(DEST / "bbc_exact10_contact_sheet.jpg", "bbc_exact10_contact_sheet.jpg")
        if (DEST / "bbc_drive_refs_sheet.jpg").exists():
            z.write(DEST / "bbc_drive_refs_sheet.jpg", "bbc_drive_refs_sheet.jpg")
        z.write(DEST / "DIFFS.txt", "DIFFS.txt")
    print("ZIP", zf)


if __name__ == "__main__":
    main()
