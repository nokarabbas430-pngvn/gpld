#!/usr/bin/env python3
"""Build SS-style 1920x1080 overlays from GoFile/local *_1080.jpg covers."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

ROOT = Path("/workspace/output/sherlock_demo_v5")
SYS = ROOT / "agatha_cover_system"
COVERS = SYS / "assets" / "ss_listening_card" / "covers_1080"
OUT = SYS / "assets" / "ss_listening_card" / "overlays"
FONTS = ROOT / "fonts"
EPS = SYS / "series50_full" / "episodes.json"

W, H = 1920, 1080
# Slightly smaller cover than classic SQ=780 so the side title column can
# run at ~2× SS catalog sizes (MURDER ON ~300+, THE LINKS ~350+) without
# overflowing the frame. layout_diagram.txt uses ~700 cover width.
SQ, SQ_X = 680, 56
SQ_Y = (H - SQ) // 2
BEBAS = FONTS / "BebasNeue-Regular.ttf"
SCRIPT = FONTS / "GreatVibes-Regular.ttf"
MONTO = FONTS / "Montserrat-Bold.ttf"


def draw_bbc(canvas, x, y, block=30, gap=4, font_size=16):
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype(str(MONTO), font_size)
    for i, ch in enumerate("BBC"):
        bx = x + i * (block + gap)
        draw.rounded_rectangle([bx, y, bx + block, y + block], radius=3, fill=(255, 255, 255, 255))
        bbox = font.getbbox(ch)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.text(
            (bx + (block - tw) / 2 - bbox[0], y + (block - th) / 2 - bbox[1] - 1),
            ch,
            font=font,
            fill=(0, 0, 0, 255),
        )


def cx(width, text, font):
    bbox = font.getbbox(text)
    return (width - (bbox[2] - bbox[0])) / 2 - bbox[0]


def metallic(canvas, text, font, center, top, stroke_w):
    bbox = font.getbbox(text)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad = stroke_w + 14
    layer = Image.new("RGBA", (tw + pad * 2, th + pad * 2), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ox, oy = pad - bbox[0], pad - bbox[1]
    for g in range(stroke_w + 10, stroke_w, -2):
        ld.text((ox, oy), text, font=font, fill=(0, 0, 0, 70), stroke_width=g, stroke_fill=(0, 0, 0, 70))
    ld.text((ox, oy), text, font=font, fill=(255, 255, 255, 255), stroke_width=stroke_w, stroke_fill=(0, 0, 0, 255))
    grad = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for y in range(layer.size[1]):
        t = y / max(1, layer.size[1] - 1)
        if t < 0.45:
            u = t / 0.45
            r = g = int(245 - 35 * u)
            b = int(250 - 30 * u)
        else:
            u = (t - 0.45) / 0.55
            r = g = int(210 + 25 * u)
            b = int(218 + 22 * u)
        gd.line([(0, y), (layer.size[0], y)], fill=(r, g, b, 255))
    core = Image.new("L", layer.size, 0)
    ImageDraw.Draw(core).text((ox, oy), text, font=font, fill=255)
    core = core.filter(ImageFilter.MinFilter(3))
    metal = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    metal.paste(grad, (0, 0))
    metal.putalpha(core)
    canvas.alpha_composite(Image.alpha_composite(layer, metal), (int(center - tw / 2 - pad), int(top - pad + bbox[1])))
    return top + th + 4


def build_one(ep: dict) -> Path | None:
    n = ep["n"]
    cover_name = ep["cover"]
    art = COVERS / cover_name
    if not art.exists():
        # fallback original covers dir
        art = SYS / "covers" / cover_name
    if not art.exists():
        print(f"SKIP {n:02d} missing cover {cover_name}")
        return None

    # Cover art only — GoFile covers already have baked-in title text.
    # Do NOT draw BBC / author / title / footer on top of the cover square.
    story = Image.open(art).convert("RGBA").resize((SQ, SQ), Image.Resampling.LANCZOS)
    dim = Image.new("RGBA", (SQ, SQ), (0, 0, 0, 40))
    cover = Image.alpha_composite(story, dim)

    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # soft shadow behind cover
    shadow = Image.new("RGBA", (SQ + 40, SQ + 40), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle([10, 10, SQ + 20, SQ + 20], radius=8, fill=(0, 0, 0, 160))
    shadow = shadow.filter(ImageFilter.GaussianBlur(18))
    canvas.alpha_composite(shadow, (SQ_X - 8, SQ_Y + 10))
    canvas.alpha_composite(cover, (SQ_X, SQ_Y))

    # Side text column — LARGE titles (roughly 2× prior SS catalog 145–185).
    # Cover narrowed (SQ=680) so MURDER ON / THE LINKS can approach ~300–360.
    # Each line auto-fits down only if it would overflow the side width.
    # Stack order matches SS/layout_diagram: BBC → TITLE lines → Agatha → footer
    # so the title block dominates the vertical side area.
    TEXT_X = SQ_X + SQ + 40  # ~776
    TEXT_W = W - TEXT_X - 28  # ~1116
    TEXT_CX = TEXT_X + TEXT_W / 2
    max_title_w = TEXT_W - 8

    lines = ep.get("title_lines") or [ep["title"].upper()]
    label = (ep.get("detective") or "FULL AUDIO").strip()

    def side_title_target(line: str) -> int:
        # ~2× christie_catalog "right" sizes (165→330, 185→370, 145→290)
        n = len(line)
        if n <= 6:
            return 370
        if n <= 10:
            return 360  # MURDER ON / THE LINKS class — width auto-caps longer lines
        if n <= 14:
            return 290
        if n <= 18:
            return 250
        return 220

    def fit_title_size(line: str, target: int) -> int:
        for s in range(target, 80, -1):
            bb = ImageFont.truetype(str(BEBAS), s).getbbox(line)
            if (bb[2] - bb[0]) <= max_title_w:
                return s
        return 80

    def side_stroke(size: int) -> int:
        if size >= 300:
            return 16
        if size >= 240:
            return 14
        if size >= 180:
            return 12
        return 10

    title_sizes = [fit_title_size(line, side_title_target(line)) for line in lines]
    title_fonts = [ImageFont.truetype(str(BEBAS), s) for s in title_sizes]
    script_font = ImageFont.truetype(str(SCRIPT), 96)
    foot_font = ImageFont.truetype(str(BEBAS), 48)

    bbc_block, bbc_gap = 48, 6
    gap_after_bbc = 28
    gap_between_titles = 8
    gap_after_titles = 28
    gap_before_foot = 18

    # Measure, then pack from near the top so titles fill the side.
    script_h = script_font.getbbox("Agatha Christie")[3] - script_font.getbbox("Agatha Christie")[1]
    title_block_h = 0
    for line, font in zip(lines, title_fonts):
        bb = font.getbbox(line)
        title_block_h += (bb[3] - bb[1]) + gap_between_titles
    foot_h = foot_font.getbbox(label)[3] - foot_font.getbbox(label)[1]
    block_h = (
        bbc_block
        + gap_after_bbc
        + title_block_h
        + gap_after_titles
        + script_h
        + gap_before_foot
        + foot_h
    )
    y = max(36, min(70, H - block_h - 36))

    bbc_total = 3 * bbc_block + 2 * bbc_gap
    draw_bbc(canvas, int(TEXT_CX - bbc_total / 2), y, block=bbc_block, gap=bbc_gap, font_size=26)
    y += bbc_block + gap_after_bbc

    for line, font, size in zip(lines, title_fonts, title_sizes):
        y = metallic(canvas, line, font, TEXT_CX, y, stroke_w=side_stroke(size)) + gap_between_titles

    y += gap_after_titles - gap_between_titles
    cd = ImageDraw.Draw(canvas)
    cd.text(
        (TEXT_X + cx(TEXT_W, "Agatha Christie", script_font), y),
        "Agatha Christie",
        font=script_font,
        fill=(255, 255, 255, 255),
        stroke_width=2,
        stroke_fill=(0, 0, 0, 200),
    )
    y += script_h + gap_before_foot

    cd = ImageDraw.Draw(canvas)
    cd.text(
        (TEXT_X + cx(TEXT_W, label, foot_font), y),
        label,
        font=foot_font,
        fill=(255, 255, 255, 230),
        stroke_width=2,
        stroke_fill=(0, 0, 0, 180),
    )

    # Persist exact sizes used for this episode (for demo reports).
    ep["_side_title_sizes"] = dict(zip(lines, title_sizes))

    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"{n:02d}-overlay.png"
    canvas.save(out)
    return out


def main():
    eps = json.loads(EPS.read_text())
    ok = 0
    sizes = {}
    for ep in eps:
        p = build_one(ep)
        if p:
            ok += 1
            sizes[f"{ep['n']:02d}"] = ep.get("_side_title_sizes", {})
            print("OK", p.name, ep.get("_side_title_sizes"))
    print(f"overlays ready: {ok}/{len(eps)}")
    (OUT / "_status.json").write_text(json.dumps({"ok": ok, "total": len(eps), "side_title_sizes": sizes}, indent=2))


if __name__ == "__main__":
    main()
