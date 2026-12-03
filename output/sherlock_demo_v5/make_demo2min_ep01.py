#!/usr/bin/env python3
"""
2-min demo for audio 01 — BBC Radio Drama video layout adapted for Sherlock:
  LEFT: square cover plate
  RIGHT: centered stack — small series line, bold title, script brand at bottom
  BG: non-copyright stock atmosphere
No AUDIO/CRIME pills on the text side. No demo footer clutter.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

ROOT = Path("/workspace/output/sherlock_demo_v5")
FONT = ROOT / "fonts"
OUT_DIR = ROOT / "demo_ep01_2min"
OUT_DIR.mkdir(parents=True, exist_ok=True)
ART = Path("/opt/cursor/artifacts")

AUDIO = ROOT / "audio" / "01_jack_ripper.mp3"
COVER = ROOT / "covers_hd_from_user_grid" / "hd_cover_01.jpg"
STOCK_BG = ROOT / "stock" / "bg.mp4"

W, H = 1920, 1080
DUR = 120
FPS = 30

GV = str(FONT / "GreatVibes-Regular.ttf")
TITLE_F = str(FONT / "Anton-Regular.ttf")
SERIES_F = str(FONT / "Oswald-SemiBold.ttf")
SAB = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"


def F(path, size):
    return ImageFont.truetype(path, size)


def wh(font, text):
    d = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    b = d.textbbox((0, 0), text, font=font)
    return b[2] - b[0], b[3] - b[1]


def ink_center(d, cx, y, text, font, fill, off=3):
    tw, _ = wh(font, text)
    x = int(cx - tw / 2)
    for dx, dy in ((off, off), (off + 1, off), (off, off + 1)):
        d.text((x + dx, y + dy), text, font=font, fill=(0, 0, 0, 230))
    d.text((x, y), text, font=font, fill=fill)


def metallic(base=(235, 235, 240)):
    """Light silver fill like BBC title cards."""
    return (*base, 255)


def extract_bg_still() -> Path:
    raw = OUT_DIR / "bg_raw.jpg"
    subprocess.check_call(
        ["ffmpeg", "-y", "-ss", "3", "-i", str(STOCK_BG), "-frames:v", "1", str(raw)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    im = Image.open(raw).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    a = np.array(im).astype(np.float32)
    a *= 0.62
    a[..., 0] *= 0.88
    a[..., 2] *= 1.08
    yy, xx = np.mgrid[0:H, 0:W]
    vig = 1 - 0.28 * ((xx / W - 0.55) ** 2 * 3.2 + (yy / H - 0.5) ** 2 * 1.8)
    a *= vig[..., None]
    out = ImageEnhance.Contrast(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))).enhance(1.08)
    path = OUT_DIR / "bg_still.jpg"
    out.save(path, quality=92)
    return path


def build_master_frame(bg_path: Path) -> Path:
    base = Image.open(bg_path).convert("RGBA")
    d = ImageDraw.Draw(base)

    # --- LEFT: cover plate (BBC-style side cover) ---
    cover = Image.open(COVER).convert("RGBA")
    side = 700
    cover = cover.resize((side, side), Image.Resampling.LANCZOS)
    cx, cy = 70, (H - side) // 2

    shadow = Image.new("RGBA", (side + 60, side + 60), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle([12, 12, side + 36, side + 36], radius=10, fill=(0, 0, 0, 180))
    shadow = shadow.filter(ImageFilter.GaussianBlur(22))
    base.alpha_composite(shadow, (cx - 6, cy + 14))
    base.alpha_composite(cover, (cx, cy))

    # Soft dark panel behind text for readability (right half)
    panel = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(panel)
    # gradient-ish right veil
    for x in range(780, W):
        a = int(90 * ((x - 780) / (W - 780)) ** 0.7)
        pd.line([(x, 0), (x, H)], fill=(0, 0, 0, min(a, 110)))
    base.alpha_composite(panel)

    # --- RIGHT: BBC-like centered stack ---
    # Text column center (right of cover)
    text_cx = 780 + (W - 780) // 2  # center of free zone

    white = (255, 255, 255, 255)
    silver = metallic((228, 230, 235))
    series = "MYSTERY AUDIOBOOK"
    title_lines = ["JACK THE", "RIPPER'S", "NOTEBOOK"]
    brand = "Sherlock Holmes"

    f_series = F(SERIES_F, 26)
    f_title = F(TITLE_F, 100)
    f_brand = F(GV, 86)

    # Vertical rhythm matching BBC refs: series top, title middle, script bottom of stack
    # Keep whole stack visually centered in frame height
    title_block_h = len(title_lines) * 108
    total_h = 40 + 36 + 50 + title_block_h + 70 + 90
    y = (H - total_h) // 2

    ink_center(d, text_cx, y, series, f_series, white, 2)
    y += 70

    for line in title_lines:
        ink_center(d, text_cx, y, line, f_title, silver, 5)
        y += 108

    y += 50
    # thin rule above signature (BBC Agatha flourish vibe, subtle)
    rule_w = 220
    d.rectangle(
        [text_cx - rule_w // 2, y, text_cx + rule_w // 2, y + 2],
        fill=(255, 255, 255, 180),
    )
    y += 28
    ink_center(d, text_cx, y, brand, f_brand, white, 4)

    path = OUT_DIR / "master_frame.png"
    base.convert("RGB").save(path, quality=95)
    # Almost no Ken Burns crop risk
    big = base.convert("RGB").resize((int(W * 1.03), int(H * 1.03)), Image.Resampling.LANCZOS)
    big_path = OUT_DIR / "master_frame_big.jpg"
    big.save(big_path, quality=94)
    return big_path


def main():
    bg = extract_bg_still()
    master = build_master_frame(bg)
    out_mp4 = OUT_DIR / "01_demo_2min_cover_text.mp4"
    frames = DUR * FPS
    filter_v = (
        f"zoompan=z='1+0.025*on/{frames}':"
        f"x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2':"
        f"d=1:s={W}x{H}:fps={FPS},"
        f"trim=duration={DUR},setpts=PTS-STARTPTS,format=yuv420p"
    )
    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-i", str(master),
        "-ss", "0", "-t", str(DUR), "-i", str(AUDIO),
        "-vf", filter_v,
        "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
        "-c:a", "aac", "-b:a", "192k",
        "-t", str(DUR),
        "-movflags", "+faststart",
        str(out_mp4),
    ]
    print("Encoding BBC-layout 2-min demo...")
    subprocess.check_call(cmd)
    art = ART / "01_demo_2min_cover_text.mp4"
    art.write_bytes(out_mp4.read_bytes())
    Image.open(OUT_DIR / "master_frame.png").save(ART / "01_demo_2min_preview.jpg", quality=92)
    print("OK", out_mp4, f"{out_mp4.stat().st_size/1e6:.1f}MB")


if __name__ == "__main__":
    main()
