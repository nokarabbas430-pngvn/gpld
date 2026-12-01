#!/usr/bin/env python3
"""
Recreate series-11 covers in true HD with FIXED frames.

- Keep the same titles / branding language as the user grid
- Rebuild typography cleanly (no ghost text, no stretch)
- Consistent safe margins + footer bar on every cover
- Art from Real-ESRGAN'd grid crops (illustration band only)
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

ROOT = Path("/workspace/output/sherlock_demo_v5")
SRC_HD = ROOT / "covers_series11_frames"
OUT = ROOT / "covers_series11_hd"
ART = Path("/opt/cursor/artifacts")
FONT = ROOT / "fonts"

OUT.mkdir(parents=True, exist_ok=True)
ART.mkdir(parents=True, exist_ok=True)

# Fixed book-cover frame (2:3) — same for all 10
W, H = 1024, 1536
SAFE = 56
FOOTER_H = 88

GV = str(FONT / "GreatVibes-Regular.ttf")
TITLE_F = str(FONT / "Cinzel-Bold.ttf")
SANS = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
if not Path(SANS).exists():
    SANS = str(FONT / "Oswald-Bold.ttf")

EPISODES = [
    {
        "n": 1,
        "title": ["NINE LETTERS,", "ONE LIAR"],
        "subtitle": None,
        "art_focus": (0.50, 0.55),
        "art_band": (0.58, 0.94),
    },
    {
        "n": 2,
        "title": ["WHEN THE THAMES", "GAVE BACK", "ITS DEAD"],
        "subtitle": None,
        "art_focus": (0.50, 0.50),
        "art_band": (0.58, 0.94),
    },
    {
        "n": 3,
        "title": ["AN HEIRESS,", "A HANGMAN,", "AND A MISSING WILL"],
        "subtitle": None,
        "art_focus": (0.55, 0.55),
        "art_band": (0.58, 0.94),
    },
    {
        "n": 4,
        "title": ["MYCROFT'S", "LAST", "REQUEST"],
        "subtitle": None,
        "art_focus": (0.48, 0.35),
        "art_band": (0.55, 0.94),
    },
    {
        "n": 5,
        "title": ["THE CASE I NEVER", "TOLD HOLMES", "I'D SOLVED"],
        "subtitle": "FROM MY NOTEBOOK",
        "subtitle_above": True,
        "art_focus": (0.50, 0.55),
        "art_band": (0.58, 0.94),
    },
    {
        "n": 6,
        "title": ["A SURGEON'S", "HANDS"],
        "subtitle": "WHAT I SAW AT ST. BART'S BEFORE BAKER STREET",
        "subtitle_above": False,
        "art_focus": (0.50, 0.55),
        "art_band": (0.58, 0.94),
    },
    {
        "n": 7,
        "title": ["THE PATIENT WHO", "KNEW TOMORROW'S", "NEWS"],
        "subtitle": None,
        "art_focus": (0.50, 0.60),
        "art_band": (0.58, 0.94),
    },
    {
        "n": 8,
        "title": ["WHAT THE", "DOG", "REFUSED TO SMELL"],
        "subtitle": None,
        "art_focus": (0.45, 0.40),
        "art_band": (0.58, 0.94),
    },
    {
        "n": 9,
        "title": ["MY WIFE'S", "FIRST CASE"],
        "subtitle": None,
        "art_focus": (0.42, 0.35),
        "art_band": (0.55, 0.94),
    },
    {
        "n": 10,
        "title": ["THREE FUNERALS", "AND NO BODY"],
        "subtitle": None,
        "art_focus": (0.50, 0.55),
        "art_band": (0.58, 0.94),
    },
]


def load_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def build_bg(portrait: Image.Image, ep: dict) -> Image.Image:
    """Full-bleed HD background from illustration band only (no source glyphs)."""
    pw, ph = portrait.size
    y0 = int(ph * ep["art_band"][0])
    y1 = int(ph * ep["art_band"][1])
    x0 = int(pw * 0.02)
    x1 = int(pw * 0.98)
    art = portrait.crop((x0, y0, x1, y1)).convert("RGB")

    # Upscale art plate then cover-fit into canvas
    art = art.resize((art.size[0] * 3, art.size[1] * 3), Image.Resampling.LANCZOS)
    bg = ImageOps.fit(
        art,
        (W, H),
        method=Image.Resampling.LANCZOS,
        centering=ep["art_focus"],
    )
    bg = ImageEnhance.Contrast(bg).enhance(1.06)
    bg = ImageEnhance.Color(bg).enhance(1.05)

    # Atmospheric top wash from LOWER art only — kills leftover source glyphs
    arr = np.asarray(bg).astype(np.float32)
    sample = bg.crop((0, int(H * 0.62), W, H)).resize((W, H), Image.Resampling.LANCZOS)
    sample = sample.filter(ImageFilter.GaussianBlur(42))
    sample = ImageEnhance.Brightness(sample).enhance(0.22)
    wash = np.asarray(sample).astype(np.float32)
    yy = np.linspace(0, 1, H).reshape(H, 1)
    # Cover top ~52% so mid-title zone stays clean
    band = np.clip((0.52 - yy) / 0.52, 0, 1) ** 0.95
    band = np.repeat(band, W, axis=1)[..., None]
    out = arr * (1 - band) + wash * band
    # Soft vignette
    xx = np.linspace(-1, 1, W)
    yy2 = np.linspace(-1, 1, H)
    X, Y = np.meshgrid(xx, yy2)
    vig = 1.0 - 0.32 * np.clip((np.sqrt(X * X + Y * Y) - 0.55) / 0.7, 0, 1)
    out = out * vig[..., None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def rounded_pill(draw, box, fill, radius=10):
    draw.rounded_rectangle(box, radius=radius, fill=fill)


def gold_flourish(draw, cx, y, half=160):
    gold = (214, 178, 92, 255)
    draw.line((cx - half, y, cx - 16, y), fill=gold, width=2)
    draw.line((cx + 16, y, cx + half, y), fill=gold, width=2)
    draw.polygon(
        [(cx, y - 7), (cx + 7, y), (cx, y + 7), (cx - 7, y)],
        outline=gold,
    )
    draw.ellipse((cx - 3, y - 3, cx + 3, y + 3), fill=gold)


def shadow_text(base, text, font, xy, fill, shadow=(0, 0, 0, 200), off=3):
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x, y = xy
    d.text((x + off, y + off), text, font=font, fill=shadow)
    d.text((x, y), text, font=font, fill=fill)
    base.alpha_composite(layer)


def fit_title(lines, max_w, start=86):
    size = start
    while size >= 40:
        f = load_font(TITLE_F, size)
        if max(f.getlength(t) for t in lines) <= max_w:
            return f
        size -= 2
    return load_font(TITLE_F, 40)


def wrap_subtitle(text, font, max_w):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if font.getlength(trial) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def compose(ep: dict, portrait: Image.Image) -> Image.Image:
    bg = build_bg(portrait, ep).convert("RGBA")
    d = ImageDraw.Draw(bg)

    # --- AUDIO | CRIME (fixed frame) ---
    pill_f = load_font(SANS, 26)
    ax, ay = SAFE, SAFE - 4
    aw = int(pill_f.getlength("AUDIO")) + 32
    rounded_pill(d, (ax, ay, ax + aw, ay + 40), (10, 10, 12, 255), 9)
    d.text((ax + 16, ay + 7), "AUDIO", font=pill_f, fill=(255, 255, 255, 255))
    cx0 = ax + aw + 12
    cw = int(pill_f.getlength("CRIME")) + 32
    rounded_pill(d, (cx0, ay, cx0 + cw, ay + 40), (186, 32, 38, 255), 9)
    d.text((cx0 + 16, ay + 7), "CRIME", font=pill_f, fill=(255, 255, 255, 255))

    # --- Brand ---
    brand_f = load_font(GV, 92)
    brand = "Sherlock Holmes"
    bw = brand_f.getlength(brand)
    bx = int((W - bw) / 2)
    by = ay + 70
    shadow_text(bg, brand, brand_f, (bx, by), (255, 255, 255, 255), off=2)
    gold_flourish(ImageDraw.Draw(bg), W // 2, by + 100, half=170)

    y = by + 128

    # Optional eyebrow subtitle (ep05)
    if ep.get("subtitle") and ep.get("subtitle_above"):
        sf = load_font(SANS, 24)
        sw = sf.getlength(ep["subtitle"])
        ImageDraw.Draw(bg).text(
            ((W - sw) / 2, y), ep["subtitle"], font=sf, fill=(230, 210, 155, 235)
        )
        y += 40

    # --- Title ---
    lines = ep["title"]
    tf = fit_title(lines, max_w=W - 2 * SAFE - 20, start=90 if len(lines) <= 2 else 72)
    cream = (244, 228, 186, 255)
    gap = int(tf.size * 1.12)
    for i, line in enumerate(lines):
        tw = tf.getlength(line)
        shadow_text(
            bg,
            line,
            tf,
            (int((W - tw) / 2), y + i * gap),
            cream,
            shadow=(0, 0, 0, 210),
            off=4,
        )
    y = y + len(lines) * gap + 18

    # Subtitle under title
    if ep.get("subtitle") and not ep.get("subtitle_above"):
        sf = load_font(SANS, 26)
        for i, line in enumerate(wrap_subtitle(ep["subtitle"], sf, W - 2 * SAFE - 40)):
            sw = sf.getlength(line)
            ImageDraw.Draw(bg).text(
                ((W - sw) / 2, y + i * 34),
                line,
                font=sf,
                fill=(218, 170, 70, 255),
            )

    # --- Footer (fixed frame) ---
    footer = "A FULL-CAST MYSTERY AUDIOBOOK"
    bar = Image.new("RGBA", (W, FOOTER_H), (0, 0, 0, 220))
    bg.paste(bar, (0, H - FOOTER_H), bar)
    ff = load_font(SANS, 28)
    fw = ff.getlength(footer)
    ImageDraw.Draw(bg).text(
        ((W - fw) / 2, H - FOOTER_H + 28),
        footer,
        font=ff,
        fill=(255, 255, 255, 255),
    )

    return bg.convert("RGB")


def to_square(cover: Image.Image) -> Image.Image:
    """Center-crop 2:3 cover into 1024 square for square pipelines."""
    return ImageOps.fit(cover, (1024, 1024), centering=(0.5, 0.42))


def qa_sheet(paths, dest, size=(200, 300)):
    cols = 5
    tw, th = size
    sheet = Image.new("RGB", (cols * tw + 16, 2 * th + 16), (8, 8, 10))
    for i, p in enumerate(paths):
        im = ImageOps.fit(Image.open(p).convert("RGB"), (tw - 8, th - 8))
        r, c = divmod(i, cols)
        sheet.paste(im, (8 + c * tw + 4, 8 + r * th + 4))
    sheet.save(dest, quality=92)


def main():
    assert Path(GV).exists() and Path(TITLE_F).exists()
    paths = []
    sq_paths = []
    for ep in EPISODES:
        n = ep["n"]
        src = SRC_HD / f"hd_portrait_{n:02d}.jpg"
        if not src.exists():
            raise SystemExit(f"missing {src} — run prior upscale first")
        portrait = Image.open(src).convert("RGB")
        cover = compose(ep, portrait)
        out = OUT / f"hd_cover_{n:02d}.jpg"
        cover.save(out, quality=95)
        cover.save(ART / f"series11_hd_cover_{n:02d}.jpg", quality=95)
        sq = to_square(cover)
        sq_out = OUT / f"hd_cover_sq_{n:02d}.jpg"
        sq.save(sq_out, quality=95)
        sq.save(ART / f"series11_hd_sq_{n:02d}.jpg", quality=95)
        paths.append(out)
        sq_paths.append(sq_out)
        print(f"{n:02d} OK {cover.size}  {' '.join(ep['title'])}", flush=True)

    qa_sheet(paths, OUT / "hd_covers_qa.jpg")
    qa_sheet(paths, ART / "series11_hd_covers_qa.jpg")
    qa_sheet(sq_paths, OUT / "hd_covers_sq_qa.jpg", size=(200, 200))
    qa_sheet(sq_paths, ART / "series11_hd_sq_qa.jpg", size=(200, 200))
    (OUT / "TITLES.txt").write_text(
        "\n".join(
            f"{ep['n']:02d}. {' '.join(ep['title'])}"
            + (f" | {ep['subtitle']}" if ep.get("subtitle") else "")
            for ep in EPISODES
        )
        + "\n"
    )
    print("DONE", OUT)


if __name__ == "__main__":
    main()
