#!/usr/bin/env python3
"""2-min demo for audio 01: non-copyright BG + cover left + text right."""
from __future__ import annotations

import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
import numpy as np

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
# Stronger display fonts for side title (user asked font fix)
TITLE = str(FONT / "Anton-Regular.ttf")
if not Path(TITLE).exists():
    TITLE = str(FONT / "BebasNeue-Regular.ttf")
SUB = str(FONT / "Oswald-SemiBold.ttf")
SAB = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"


def F(path, size):
    return ImageFont.truetype(path, size)


def ink(d, xy, text, font, fill, off=3):
    x, y = xy
    for dx, dy in ((off, off), (off + 1, off), (off, off + 1)):
        d.text((x + dx, y + dy), text, font=font, fill=(0, 0, 0, 220))
    d.text((x, y), text, font=font, fill=fill)


def extract_bg_still() -> Path:
    """Non-copyright stock plate → darkened cinematic still."""
    raw = OUT_DIR / "bg_raw.jpg"
    subprocess.check_call(
        [
            "ffmpeg", "-y", "-ss", "3", "-i", str(STOCK_BG),
            "-frames:v", "1", str(raw),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    im = Image.open(raw).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    a = np.array(im).astype(np.float32)
    # Darken + cool grade for text readability
    a *= 0.55
    a[..., 0] *= 0.92
    a[..., 2] *= 1.05
    # Left/right soft vignette
    yy, xx = np.mgrid[0:H, 0:W]
    vig = 1 - 0.35 * ((xx / W - 0.5) ** 2 * 4 + (yy / H - 0.5) ** 2 * 2)
    a *= vig[..., None]
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    out = ImageEnhance.Contrast(out).enhance(1.1)
    path = OUT_DIR / "bg_still.jpg"
    out.save(path, quality=92)
    return path


def build_master_frame(bg_path: Path) -> Path:
    """BG + cover left + text right — one master still for Ken Burns."""
    base = Image.open(bg_path).convert("RGBA")
    d = ImageDraw.Draw(base)

    cover = Image.open(COVER).convert("RGBA")
    side = 640
    cover = cover.resize((side, side), Image.Resampling.LANCZOS)

    shadow = Image.new("RGBA", (side + 50, side + 50), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle([10, 10, side + 30, side + 30], radius=20, fill=(0, 0, 0, 170))
    shadow = shadow.filter(ImageFilter.GaussianBlur(20))
    cx, cy = 120, (H - side) // 2
    base.alpha_composite(shadow, (cx - 8, cy + 12))

    frame = Image.new("RGBA", (side + 18, side + 18), (0, 0, 0, 0))
    fd = ImageDraw.Draw(frame)
    fd.rounded_rectangle(
        [0, 0, side + 17, side + 17], radius=16, outline=(210, 170, 75, 230), width=3
    )
    base.alpha_composite(frame, (cx - 9, cy - 9))
    base.alpha_composite(cover, (cx, cy))

    # Text block sits in the RIGHT half, nudged toward cover (not stuck far-left
    # of empty space). No AUDIO/CRIME. No bottom footer clutter.
    tx = 820
    white = (255, 255, 255, 255)
    ivory = (255, 248, 235, 255)
    gold = (220, 180, 90, 255)

    # Vertically center the text stack in the right column
    brand = "Sherlock Holmes"
    lines = ["JACK THE", "RIPPER'S", "NOTEBOOK"]
    sub = "WHAT HOLMES SAW IN WHITECHAPEL"
    f_brand = F(GV, 88)
    f_title = F(TITLE, 108)
    f_sub = F(SUB, 28)

    stack_h = 88 + 28 + sum(110 for _ in lines) + 36 + 40
    y0 = (H - stack_h) // 2 - 20

    ink(d, (tx, y0), brand, f_brand, ivory, 4)
    y = y0 + 110
    for line in lines:
        ink(d, (tx, y), line, f_title, white, 5)
        y += 108
    ink(d, (tx, y + 18), sub, f_sub, gold, 2)

    path = OUT_DIR / "master_frame.png"
    base.convert("RGB").save(path, quality=95)
    # Mild oversize only — keep cover+text safely in frame during Ken Burns
    big = base.convert("RGB").resize((int(W * 1.04), int(H * 1.04)), Image.Resampling.LANCZOS)
    big_path = OUT_DIR / "master_frame_big.jpg"
    big.save(big_path, quality=94)
    return big_path


def main():
    bg = extract_bg_still()
    master = build_master_frame(bg)

    out_mp4 = OUT_DIR / "01_demo_2min_cover_text.mp4"
    frames = DUR * FPS
    # Very gentle Ken Burns so cover + text stay fully in frame
    filter_v = (
        f"zoompan=z='1+0.03*on/{frames}':"
        f"x='(iw-iw/zoom)/2':"
        f"y='(ih-ih/zoom)/2':"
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
    print("Encoding 2-min demo...")
    subprocess.check_call(cmd)
    art = ART / "01_demo_2min_cover_text.mp4"
    art.write_bytes(out_mp4.read_bytes())
    # also copy master preview
    Image.open(OUT_DIR / "master_frame.png").save(ART / "01_demo_2min_preview.jpg", quality=92)
    print("OK", out_mp4, f"{out_mp4.stat().st_size/1e6:.1f}MB")
    print("ART", art)


if __name__ == "__main__":
    main()
