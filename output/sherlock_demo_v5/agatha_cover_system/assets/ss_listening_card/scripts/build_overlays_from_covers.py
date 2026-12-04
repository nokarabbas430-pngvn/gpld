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
SQ, SQ_X = 780, 72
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

    story = Image.open(art).convert("RGBA").resize((SQ, SQ), Image.Resampling.LANCZOS)
    dim = Image.new("RGBA", (SQ, SQ), (0, 0, 0, 70))
    cover = Image.alpha_composite(story, dim)

    bbc_total = 3 * 30 + 2 * 4
    draw_bbc(cover, (SQ - bbc_total) // 2, 28)
    cd = ImageDraw.Draw(cover)
    script_cover = ImageFont.truetype(str(SCRIPT), 72)
    script_y = 78
    cd.text(
        (cx(SQ, "Agatha Christie", script_cover), script_y),
        "Agatha Christie",
        font=script_cover,
        fill=(255, 255, 255, 255),
        stroke_width=2,
        stroke_fill=(0, 0, 0, 200),
    )

    lines = ep.get("title_lines") or [ep["title"].upper()]
    y = 200
    for line in lines:
        size = 96 if len(line) <= 14 else (82 if len(line) <= 20 else 70)
        font = ImageFont.truetype(str(BEBAS), size)
        y = metallic(cover, line, font, SQ / 2, y, stroke_w=3) + 6

    # bottom strip
    strip_h = 54
    strip = Image.new("RGBA", (SQ, strip_h), (0, 0, 0, 140))
    cover.alpha_composite(strip, (0, SQ - strip_h - 14))
    cd = ImageDraw.Draw(cover)
    foot = ImageFont.truetype(str(BEBAS), 28)
    label = (ep.get("detective") or "FULL AUDIO").strip()
    cd.text((cx(SQ, label, foot), SQ - strip_h - 4), label, font=foot, fill=(255, 255, 255, 230))

    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # soft shadow
    shadow = Image.new("RGBA", (SQ + 40, SQ + 40), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle([10, 10, SQ + 20, SQ + 20], radius=8, fill=(0, 0, 0, 160))
    shadow = shadow.filter(ImageFilter.GaussianBlur(18))
    canvas.alpha_composite(shadow, (SQ_X - 8, SQ_Y + 10))
    canvas.alpha_composite(cover, (SQ_X, SQ_Y))

    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"{n:02d}-overlay.png"
    canvas.save(out)
    return out


def main():
    eps = json.loads(EPS.read_text())
    ok = 0
    for ep in eps:
        p = build_one(ep)
        if p:
            ok += 1
            print("OK", p.name)
    print(f"overlays ready: {ok}/{len(eps)}")
    (OUT / "_status.json").write_text(json.dumps({"ok": ok, "total": len(eps)}, indent=2))


if __name__ == "__main__":
    main()
