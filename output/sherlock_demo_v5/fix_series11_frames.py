#!/usr/bin/env python3
"""
Fix series-11 cover frames from the user 5x2 grid.

User complaint: frames are bad / enlarged (pillarbox / stretch / bleed).

Fix into clean edge-to-edge 1024x1024 covers:
1) gutter-aware crop + trim neighbor bleed
2) full-bleed square art via cover-fit (no side bars, no stretch)
3) re-apply consistent typography so titles/footer aren't cropped away
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

ROOT = Path("/workspace/output/sherlock_demo_v5")
SRC = ROOT / "refs_series11_grid" / "user_grid_series11.jpg"
OUT = ROOT / "covers_series11_frames"
FONT = ROOT / "fonts"
ART = Path("/opt/cursor/artifacts")
OUT.mkdir(parents=True, exist_ok=True)
ART.mkdir(parents=True, exist_ok=True)

S = 1024

GV = str(FONT / "GreatVibes-Regular.ttf")
# Prefer a serif for the gold titles (matches user grid); fall back to Oswald
SERIF_CANDIDATES = [
    str(FONT / "Cinzel-Bold.ttf"),
    str(FONT / "LibreBaskerville-Bold.ttf"),
    str(FONT / "PlayfairDisplay-Bold.ttf"),
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
    str(FONT / "Oswald-Bold.ttf"),
]
SANS = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"

EPISODES = [
    {
        "n": 1,
        "title": ["NINE LETTERS,", "ONE LIAR"],
        "subtitle": None,
        "focus": (0.50, 0.72),
    },
    {
        "n": 2,
        "title": ["WHEN THE THAMES", "GAVE BACK", "ITS DEAD"],
        "subtitle": None,
        "focus": (0.50, 0.70),
    },
    {
        "n": 3,
        "title": ["AN HEIRESS,", "A HANGMAN,", "AND A MISSING WILL"],
        "subtitle": None,
        "focus": (0.55, 0.68),
    },
    {
        "n": 4,
        "title": ["MYCROFT'S", "LAST", "REQUEST"],
        "subtitle": None,
        "focus": (0.48, 0.62),
    },
    {
        "n": 5,
        "title": ["THE CASE I NEVER", "TOLD HOLMES", "I'D SOLVED"],
        "subtitle": "FROM MY NOTEBOOK",
        "focus": (0.50, 0.70),
    },
    {
        "n": 6,
        "title": ["A SURGEON'S", "HANDS"],
        "subtitle": "WHAT I SAW AT ST. BART'S BEFORE BAKER STREET",
        "focus": (0.50, 0.68),
    },
    {
        "n": 7,
        "title": ["THE PATIENT WHO", "KNEW TOMORROW'S", "NEWS"],
        "subtitle": None,
        "focus": (0.50, 0.72),
    },
    {
        "n": 8,
        "title": ["WHAT THE", "DOG", "REFUSED TO SMELL"],
        "subtitle": None,
        "focus": (0.48, 0.70),
    },
    {
        "n": 9,
        "title": ["MY WIFE'S", "FIRST CASE"],
        "subtitle": None,
        "focus": (0.45, 0.60),
    },
    {
        "n": 10,
        "title": ["THREE FUNERALS", "AND NO BODY"],
        "subtitle": None,
        "focus": (0.50, 0.68),
    },
]


def font_path() -> str:
    for p in SERIF_CANDIDATES:
        if Path(p).exists():
            return p
    return SANS


def detect_splits(gray: np.ndarray) -> tuple[list[int], list[int]]:
    H, W = gray.shape

    def smooth(x, k=11):
        k = max(1, k | 1)
        return np.convolve(x, np.ones(k) / k, mode="same")

    cb = smooth(gray.mean(axis=0))
    rb = smooth(gray.mean(axis=1))

    def valleys(x, distance, expect):
        mins = []
        for i in range(distance, len(x) - distance):
            window = x[i - distance : i + distance + 1]
            if x[i] == window.min() and x[i] < np.percentile(x, 35):
                if not mins or i - mins[-1] >= distance:
                    mins.append(i)
                elif x[i] < x[mins[-1]]:
                    mins[-1] = i
        if len(mins) > expect:
            mins = sorted(i for _, i in sorted((x[i], i) for i in mins)[:expect])
        return mins

    xs = [0] + valleys(cb, W // 12, 4) + [W]
    ys = [0] + valleys(rb, H // 5, 1) + [H]
    return xs, ys


def trim_bleed(cell: Image.Image, max_trim: int = 12) -> Image.Image:
    a = np.asarray(cell).astype(np.float32)
    h, w, _ = a.shape

    def junk(strip: np.ndarray, ref: np.ndarray) -> bool:
        if strip.mean() < max(8.0, ref.mean() * 0.42):
            return True
        if abs(strip.mean() - ref.mean()) > 26:
            return True
        return False

    left = top = 0
    right, bot = w, h
    for i in range(max_trim):
        if junk(a[:, i], a[:, i + 4 : i + 14]):
            left = i + 1
        else:
            break
    for i in range(max_trim):
        j = w - 1 - i
        if junk(a[:, j], a[:, j - 14 : j - 4]):
            right = j
        else:
            break
    for i in range(max_trim):
        if junk(a[i, :], a[i + 4 : i + 14, :]):
            top = i + 1
        else:
            break
    for i in range(max_trim):
        j = h - 1 - i
        if junk(a[j, :], a[j - 14 : j - 4, :]):
            bot = j
        else:
            break
    if right - left < w * 0.7 or bot - top < h * 0.7:
        return cell
    return cell.crop((left, top, right, bot))


def extract_cells(grid: Image.Image) -> list[Image.Image]:
    gray = np.asarray(grid.convert("RGB")).astype(np.float32).mean(axis=2)
    xs, ys = detect_splits(gray)
    print("xs", xs)
    print("ys", ys)
    cells = []
    for r in range(2):
        for c in range(5):
            x0 = xs[c] + (5 if c > 0 else 2)
            x1 = xs[c + 1] - (5 if c < 4 else 2)
            y0 = ys[r] + (5 if r > 0 else 2)
            y1 = ys[r + 1] - (5 if r < 1 else 2)
            cells.append(trim_bleed(grid.crop((x0, y0, x1, y1))))
    return cells


def full_bleed_art(portrait: Image.Image, focus: tuple[float, float]) -> Image.Image:
    """
    Edge-to-edge square from portrait — cover-fit, no pillarbox, no stretch.

    Crop away the upper title band from the source first so ghost text from the
    low-res grid does not show under the new typography.
    """
    w, h = portrait.size
    # Illustration only — start BELOW title block (titles sit mid-cover on source)
    y0 = int(h * 0.62)
    y1 = int(h * 0.91)
    x0 = max(1, int(w * 0.03))
    x1 = min(w - 1, int(w * 0.97))
    art_region = portrait.crop((x0, y0, x1, y1))

    # Square canvas filled with continuous art (scaled cover-fit), then we'll
    # darken the top for type — never paste the title-bearing upper source.
    up = art_region.resize(
        (art_region.size[0] * 8, art_region.size[1] * 8), Image.Resampling.LANCZOS
    )
    # Cover the square fully with art (may crop sides of the wide-ish strip)
    art = ImageOps.fit(
        up, (S, S), method=Image.Resampling.LANCZOS, centering=(focus[0], 0.45)
    )
    art = ImageEnhance.Contrast(art).enhance(1.05)
    art = ImageEnhance.Color(art).enhance(1.04)
    return art


def scrub_text_band(im: Image.Image) -> Image.Image:
    """Dark atmospheric top for typography — no solid black panel, no glyphs."""
    arr = np.asarray(im).astype(np.float32)
    # Sample lower art colors for a smooth top wash (avoids any mid-frame glyphs)
    sample = im.crop((0, int(S * 0.55), S, S)).resize((S, S), Image.Resampling.LANCZOS)
    sample = sample.filter(ImageFilter.GaussianBlur(40))
    sample = ImageEnhance.Brightness(sample).enhance(0.32)
    wash = np.asarray(sample).astype(np.float32)

    yy = np.linspace(0, 1, S).reshape(S, 1)
    # Blend wash over top ~42%, soft falloff into sharp art
    band = np.clip((0.42 - yy) / 0.42, 0, 1) ** 1.15
    band = np.repeat(band, S, axis=1)[..., None]
    out = arr * (1 - band) + wash * band
    # Extra readability darkening on top third
    dark = 1.0 - 0.35 * np.clip((0.35 - yy) / 0.35, 0, 1)
    dark = np.repeat(dark, S, axis=1)[..., None]
    out = out * dark
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def vignette(im: Image.Image, strength: float = 0.40) -> Image.Image:
    arr = np.asarray(im).astype(np.float32)
    yy, xx = np.mgrid[0:S, 0:S]
    cx, cy = (S - 1) / 2, (S - 1) / 2
    r = np.sqrt(((xx - cx) / cx) ** 2 + ((yy - cy) / cy) ** 2)
    shade = 1.0 - strength * np.clip((r - 0.35) / 0.9, 0, 1) ** 1.6
    out = arr * shade[..., None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def rounded_pill(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int, int, int],
    fill,
    radius: int = 10,
) -> None:
    draw.rounded_rectangle(xy, radius=radius, fill=fill)


def draw_gold_flourish(draw: ImageDraw.ImageDraw, cx: int, y: int, half: int = 120) -> None:
    gold = (212, 175, 90, 255)
    draw.line((cx - half, y, cx - 14, y), fill=gold, width=2)
    draw.line((cx + 14, y, cx + half, y), fill=gold, width=2)
    draw.ellipse((cx - 5, y - 5, cx + 5, y + 5), outline=gold, width=2)
    draw.ellipse((cx - 2, y - 2, cx + 2, y + 2), fill=gold)


def fit_title_font(lines: list[str], max_w: int, start: int = 92) -> ImageFont.FreeTypeFont:
    path = font_path()
    size = start
    while size >= 36:
        f = ImageFont.truetype(path, size)
        if max(f.getlength(t) for t in lines) <= max_w:
            return f
        size -= 2
    return ImageFont.truetype(path, 36)


def draw_text_with_shadow(
    base: Image.Image,
    text: str,
    font: ImageFont.FreeTypeFont,
    xy: tuple[int, int],
    fill,
    shadow=(0, 0, 0, 180),
    offset: int = 3,
) -> None:
    x, y = xy
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.text((x + offset, y + offset), text, font=font, fill=shadow)
    d.text((x, y), text, font=font, fill=fill)
    base.alpha_composite(layer)


def compose_cover(art: Image.Image, ep: dict) -> Image.Image:
    img = vignette(scrub_text_band(art)).convert("RGBA")
    d = ImageDraw.Draw(img)

    # AUDIO | CRIME pills
    pill_font = ImageFont.truetype(SANS, 22)
    ax, ay = 48, 42
    audio_w = int(pill_font.getlength("AUDIO")) + 28
    rounded_pill(d, (ax, ay, ax + audio_w, ay + 36), (12, 12, 14, 255), 8)
    d.text((ax + 14, ay + 6), "AUDIO", font=pill_font, fill=(255, 255, 255, 255))
    cx0 = ax + audio_w + 10
    crime_w = int(pill_font.getlength("CRIME")) + 28
    rounded_pill(d, (cx0, ay, cx0 + crime_w, ay + 36), (190, 35, 40, 255), 8)
    d.text((cx0 + 14, ay + 6), "CRIME", font=pill_font, fill=(255, 255, 255, 255))

    # Brand
    brand_font = ImageFont.truetype(GV, 72)
    brand = "Sherlock Holmes"
    bw = brand_font.getlength(brand)
    bx = int((S - bw) / 2)
    by = 88
    draw_text_with_shadow(img, brand, brand_font, (bx, by), (255, 255, 255, 255), offset=2)
    draw_gold_flourish(ImageDraw.Draw(img), S // 2, by + 82, half=140)

    # Optional small subtitle above title (ep05 style)
    y = by + 108
    if ep.get("subtitle") and ep["n"] == 5:
        sub_f = ImageFont.truetype(SANS, 22)
        sub = ep["subtitle"]
        sw = sub_f.getlength(sub)
        ImageDraw.Draw(img).text(
            ((S - sw) / 2, y), sub, font=sub_f, fill=(230, 210, 160, 230)
        )
        y += 34

    # Title
    lines = ep["title"]
    title_font = fit_title_font(lines, max_w=S - 140, start=88 if len(lines) <= 2 else 70)
    cream = (245, 230, 190, 255)
    line_gap = int(title_font.size * 1.08)
    # measure block height to keep mid-upper placement
    for i, line in enumerate(lines):
        tw = title_font.getlength(line)
        draw_text_with_shadow(
            img,
            line,
            title_font,
            (int((S - tw) / 2), y + i * line_gap),
            cream,
            shadow=(0, 0, 0, 200),
            offset=4,
        )
    y = y + len(lines) * line_gap + 10

    # Gold subtitle under title when present (non-ep05)
    if ep.get("subtitle") and ep["n"] != 5:
        sub_f = ImageFont.truetype(SANS, 24)
        # wrap long subtitle
        words = ep["subtitle"].split()
        lines_s, cur = [], ""
        for w in words:
            trial = (cur + " " + w).strip()
            if sub_f.getlength(trial) <= S - 140:
                cur = trial
            else:
                lines_s.append(cur)
                cur = w
        if cur:
            lines_s.append(cur)
        for i, line in enumerate(lines_s):
            sw = sub_f.getlength(line)
            ImageDraw.Draw(img).text(
                ((S - sw) / 2, y + i * 30),
                line,
                font=sub_f,
                fill=(220, 175, 70, 255),
            )

    # Footer bar
    footer = "A FULL-CAST MYSTERY AUDIOBOOK"
    bar_h = 70
    bar = Image.new("RGBA", (S, bar_h), (0, 0, 0, 210))
    img.paste(bar, (0, S - bar_h), bar)
    ff = ImageFont.truetype(SANS, 24)
    fw = ff.getlength(footer)
    ImageDraw.Draw(img).text(
        ((S - fw) / 2, S - bar_h + 20),
        footer,
        font=ff,
        fill=(255, 255, 255, 255),
    )

    return img.convert("RGB")


def qa_sheet(paths: list[Path], dest: Path) -> None:
    cols, tw = 5, 220
    sheet = Image.new("RGB", (cols * tw + 16, 2 * tw + 16), (8, 8, 10))
    for i, p in enumerate(paths):
        im = ImageOps.fit(Image.open(p).convert("RGB"), (tw - 8, tw - 8))
        r, c = divmod(i, cols)
        sheet.paste(im, (8 + c * tw + 4, 8 + r * tw + 4))
    sheet.save(dest, quality=92)


def main() -> None:
    assert Path(GV).exists(), f"missing font {GV}"
    grid = Image.open(SRC).convert("RGB")
    cells = extract_cells(grid)
    assert len(cells) == 10

    paths = []
    for ep, cell in zip(EPISODES, cells):
        n = ep["n"]
        cell.save(OUT / f"raw_portrait_{n:02d}.jpg", quality=95)
        art = full_bleed_art(cell, ep["focus"])
        cover = compose_cover(art, ep)
        out = OUT / f"frame_cover_{n:02d}.jpg"
        cover.save(out, quality=95)
        cover.save(ART / f"series11_frame_{n:02d}.jpg", quality=95)
        paths.append(out)
        print(f"{n:02d} ok portrait={cell.size} -> {cover.size}")

    qa_sheet(paths, OUT / "frames_qa.jpg")
    qa_sheet(paths, ART / "series11_frames_qa.jpg")
    (OUT / "TITLES.txt").write_text(
        "\n".join(
            f"{ep['n']:02d}. {' '.join(ep['title'])}"
            + (f" | {ep['subtitle']}" if ep.get("subtitle") else "")
            for ep in EPISODES
        )
        + "\n"
    )
    print("DONE", OUT / "frames_qa.jpg")


if __name__ == "__main__":
    main()
