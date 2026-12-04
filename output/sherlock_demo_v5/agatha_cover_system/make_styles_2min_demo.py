#!/usr/bin/env python3
"""Fast 2-min Agatha Christie demo — Styles cover + BBC layout + live BG video."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

ROOT = Path("/workspace/output/sherlock_demo_v5")
FONT = ROOT / "fonts"
OUT = ROOT / "agatha_cover_system" / "demo_styles_2min"
ART = Path("/opt/cursor/artifacts")
COVER = ROOT / "agatha_cover_system" / "covers" / "01_mysterious_affair_at_styles_1080.jpg"
AUDIO = Path("/tmp/yt_analysis/audio/01_mysterious_affair_at_styles.mp3")
SMOKE = ROOT / "stock" / "smoke.mp4"
BG_CANDIDATES = (
    ROOT / "stock" / "bg_mixkit_night_fog_9678.mp4",
    ROOT / "stock" / "bg_mixkit_night_fog_loop.mp4",
    ROOT / "stock" / "bg_fog_ambient.mp4",
)
BG_VIDEO = next((p for p in BG_CANDIDATES if p.exists()), BG_CANDIDATES[-1])

OUT.mkdir(parents=True, exist_ok=True)
ART.mkdir(parents=True, exist_ok=True)

W, H = 1920, 1080
VW, VH, FPS = 1920, 1080, 24
DEMO_SECS = 120

GV = str(FONT / "GreatVibes-Regular.ttf")
TITLE_F = str(FONT / "Anton-Regular.ttf")
SERIES_F = str(FONT / "Oswald-SemiBold.ttf")

SERIES = "BBC RADIO DRAMA"
TITLE_LINES = ["THE MYSTERIOUS", "AFFAIR AT", "STYLES"]
BRAND = "Agatha Christie"
GRADE = (0.40, 0.92, 0.82, 0.72)  # warm dusk manor grade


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


def build_ui() -> Path:
    ui = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ui)

    cover = Image.open(COVER).convert("RGBA")
    side = 700
    cover = cover.resize((side, side), Image.Resampling.LANCZOS)
    cx, cy = 70, (H - side) // 2
    shadow = Image.new("RGBA", (side + 60, side + 60), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle([12, 12, side + 36, side + 36], radius=10, fill=(0, 0, 0, 180))
    shadow = shadow.filter(ImageFilter.GaussianBlur(22))
    ui.alpha_composite(shadow, (cx - 6, cy + 14))
    ui.alpha_composite(cover, (cx, cy))

    panel = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(panel)
    for x in range(780, W):
        a = int(100 * ((x - 780) / (W - 780)) ** 0.7)
        pd.line([(x, 0), (x, H)], fill=(0, 0, 0, min(a, 125)))
    ui.alpha_composite(panel)

    text_cx = 780 + (W - 780) // 2
    white = (255, 255, 255, 255)
    gold = (212, 175, 110, 255)

    f_series = F(SERIES_F, 28)
    f_title = F(TITLE_F, 96)
    f_brand = F(GV, 88)
    f_sub = F(SERIES_F, 22)

    line_h = int(96 * 1.06)
    # Keep text stack higher so bottom zone is free for audio bars (no overlap)
    total_h = 36 + 64 + len(TITLE_LINES) * line_h + 36 + 24 + 90 + 40
    y = max(90, (H - total_h) // 2 - 70)

    # All right-column copy in pure white (gold divider only)
    ink_center(d, text_cx, y, SERIES, f_series, white, 2)
    y += 64
    for line in TITLE_LINES:
        ink_center(d, text_cx, y, line, f_title, white, 5)
        y += line_h
    y += 28
    d.rectangle([text_cx - 120, y, text_cx + 120, y + 2], fill=(212, 175, 110, 200))
    y += 26
    ink_center(d, text_cx, y, BRAND, f_brand, white, 4)
    y += 92
    ink_center(d, text_cx, y, "A BBC RADIO 4 FULL-CAST DRAMATISATION", f_sub, white, 2)

    ui_path = OUT / "ui_overlay.png"
    ui.save(ui_path)

    # Preview composite on graded still
    still = Image.open(COVER).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    still = still.filter(ImageFilter.GaussianBlur(28))
    a = np.array(still).astype(np.float32)
    dark, r, g, b = GRADE
    a *= dark
    a[..., 0] *= r
    a[..., 1] *= g
    a[..., 2] *= b
    still = ImageEnhance.Contrast(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))).enhance(1.1)
    master = Image.alpha_composite(still.convert("RGBA"), ui)
    master.convert("RGB").save(OUT / "master_frame.jpg", quality=93)
    master.convert("RGB").save(ART / "agatha_styles_2min_preview.jpg", quality=93)
    return ui_path


def make_demo(ui_path: Path) -> Path:
    if not BG_VIDEO.exists():
        raise FileNotFoundError(f"Missing BG video: {BG_VIDEO}")
    if not AUDIO.exists():
        raise FileNotFoundError(f"Missing audio: {AUDIO}")

    demo = OUT / "01_mysterious_affair_at_styles_demo_2min.mp4"
    art_demo = ART / "01_mysterious_affair_at_styles_demo_2min.mp4"
    dark, r, g, b = GRADE

    # Live fog BG → light smoke → FIXED cover/title on top (keeps white text clean)
    # → audio bars only in clear bottom zone (no text overlap)
    fc = (
        f"[0:v]scale={VW}:{VH}:force_original_aspect_ratio=increase,"
        f"crop={VW}:{VH},fps={FPS},"
        f"gblur=sigma=14:steps=2,"
        f"eq=brightness=-0.16:contrast=1.12:saturation=0.62,"
        f"colorbalance=rs={r-1:.2f}:gs={g-1:.2f}:bs={b-1:.2f},"
        f"format=rgba[bg];"
        f"[2:v]scale={VW}:{VH}:force_original_aspect_ratio=increase,"
        f"crop={VW}:{VH},fps={FPS},format=rgba,colorchannelmixer=aa=0.18[sm];"
        f"[bg][sm]overlay=0:0:format=auto[atmos];"
        f"[1:v]scale={VW}:{VH},format=rgba[ui];"
        f"[atmos][ui]overlay=0:0:format=auto[base];"
        # InVideo-style "Retro Audio Spectrum": thin white frequency line (not gold mirrored bars)
        f"[3:a]aformat=channel_layouts=mono,volume=9,"
        f"showfreqs=s=560x90:mode=line:ascale=log:fscale=log:"
        f"win_size=2048:overlap=0.85:averaging=1:colors=0xFFFFFF[sp];"
        f"[sp]format=rgba,split=2[sp1][sp2];"
        f"[sp1]gblur=sigma=2,colorchannelmixer=aa=0.45[glow];"
        f"[sp2]colorchannelmixer=aa=0.98[core];"
        f"[glow][core]overlay=0:0:format=auto[viz];"
        f"[base][viz]overlay=1070:950:format=auto,format=yuv420p[v]"
    )

    subprocess.check_call(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-stream_loop", "-1", "-i", str(BG_VIDEO),
            "-loop", "1", "-i", str(ui_path),
            "-stream_loop", "-1", "-i", str(SMOKE),
            "-ss", "0", "-t", str(DEMO_SECS), "-i", str(AUDIO),
            "-filter_complex", fc,
            "-map", "[v]", "-map", "3:a",
            "-t", str(DEMO_SECS),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
            "-c:a", "aac", "-b:a", "160k",
            "-movflags", "+faststart",
            str(demo),
        ]
    )
    subprocess.check_call(["cp", "-f", str(demo), str(art_demo)])

    for ss, name in (("3", "t03"), ("60", "t60"), ("110", "t110")):
        dest = ART / f"agatha_styles_2min_{name}.jpg"
        subprocess.check_call(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-ss", ss, "-i", str(demo), "-frames:v", "1", "-q:v", "2", str(dest),
            ]
        )
        subprocess.check_call(["cp", "-f", str(dest), str(OUT / f"frame_{name}.jpg")])
    return demo


def main():
    print("Building UI...", flush=True)
    ui = build_ui()
    print(f"Encoding 2min demo with BG={BG_VIDEO.name} ...", flush=True)
    demo = make_demo(ui)
    info = {
        "title": "The Mysterious Affair at Styles",
        "duration_sec": DEMO_SECS,
        "cover": str(COVER),
        "audio": str(AUDIO),
        "bg_video": str(BG_VIDEO),
        "demo": str(demo),
        "artifact": str(ART / "01_mysterious_affair_at_styles_demo_2min.mp4"),
        "size_mb": round(demo.stat().st_size / (1024 * 1024), 2),
        "layout": "LEFT cover | RIGHT BBC title stack | live fog BG + smoke + Retro Audio Spectrum (white line)",
        "audio_viz": "Retro Audio Spectrum — white showfreqs line + soft glow, below text",
    }
    (OUT / "manifest.json").write_text(json.dumps(info, indent=2))
    print("DONE", json.dumps(info, indent=2), flush=True)


if __name__ == "__main__":
    main()
