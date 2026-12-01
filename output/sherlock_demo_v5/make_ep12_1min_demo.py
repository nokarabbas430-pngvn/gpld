#!/usr/bin/env python3
"""1-minute demo for episode 12 — unique Thames BG + smoke + series10 layout."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

ROOT = Path("/workspace/output/sherlock_demo_v5")
FONT = ROOT / "fonts"
COVER_DIR = ROOT / "covers_hd_from_user_grid"
AUDIO_DIR = ROOT / "audio"
BG_DIR = ROOT / "episode_bgs"
OUT = ROOT / "ep12_demo"
ART = Path("/opt/cursor/artifacts")
SMOKE = ROOT / "stock" / "smoke.mp4"
# Mixkit stock night-fog loop (fog + soft light flares) — competitor ambient style.
# Prefer full Mixkit download when present; fall back to compact committed loop.
_BG_CANDIDATES = (
    ROOT / "stock" / "bg_mixkit_night_fog_9678.mp4",
    ROOT / "stock" / "bg_mixkit_night_fog_loop.mp4",
)
BG_VIDEO = next((p for p in _BG_CANDIDATES if p.exists()), _BG_CANDIDATES[-1])
BG_SOURCE = "https://assets.mixkit.co/videos/9678/9678-720.mp4"

OUT.mkdir(parents=True, exist_ok=True)
ART.mkdir(parents=True, exist_ok=True)

W, H = 1920, 1080
VW, VH, FPS = 1280, 720, 20
DEMO_SECS = 60

GV = str(FONT / "GreatVibes-Regular.ttf")
TITLE_F = str(FONT / "Anton-Regular.ttf")
SERIES_F = str(FONT / "Oswald-SemiBold.ttf")

# Unique murky teal-river grade (ep11 used cool gray-blue letters mood)
EP = {
    "n": 12,
    "audio": "12_thames.mp3",
    "cover": "hd_cover_12.jpg",
    "bg": "bg_ep12.jpg",
    "series": "MYSTERY AUDIOBOOK",
    "title": ["WHEN THE", "THAMES GAVE", "BACK ITS DEAD"],
    "grade": (0.42, 0.78, 1.05, 1.18),
}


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


def prepare_bg(ep: dict) -> Image.Image:
    """Same blur method as series10/ep11: GaussianBlur(18) + grade + vignette."""
    path = BG_DIR / ep["bg"]
    if not path.exists():
        path = BG_DIR / "stock_1.jpg"
    im = Image.open(path).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    im = im.filter(ImageFilter.GaussianBlur(18))
    a = np.array(im).astype(np.float32)
    dark, r, g, b = ep["grade"]
    a *= dark
    a[..., 0] *= r
    a[..., 1] *= g
    a[..., 2] *= b
    yy, xx = np.mgrid[0:H, 0:W]
    vig = 1 - 0.32 * ((xx / W - 0.55) ** 2 * 3.0 + (yy / H - 0.5) ** 2 * 1.8)
    a *= vig[..., None]
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return ImageEnhance.Contrast(out).enhance(1.1)


def build_layers(ep: dict) -> tuple[Path, Path, Path]:
    """BG plate (animated) + transparent UI overlay (cover/title fixed) + full master."""
    bg = prepare_bg(ep).convert("RGBA")
    bg_path = OUT / "bg_plate_12.jpg"
    bg.convert("RGB").save(bg_path, quality=93)

    ui = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ui)

    cover = Image.open(COVER_DIR / ep["cover"]).convert("RGBA")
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
        a = int(95 * ((x - 780) / (W - 780)) ** 0.7)
        pd.line([(x, 0), (x, H)], fill=(0, 0, 0, min(a, 120)))
    ui.alpha_composite(panel)

    text_cx = 780 + (W - 780) // 2
    white = (255, 255, 255, 255)
    silver = (228, 230, 235, 255)
    lines = ep["title"]
    tsize = 100 if len(lines) <= 3 else 88
    f_series = F(SERIES_F, 26)
    f_title = F(TITLE_F, tsize)
    f_brand = F(GV, 86)
    line_h = int(tsize * 1.08)
    total_h = 40 + 70 + len(lines) * line_h + 50 + 28 + 90
    y = (H - total_h) // 2
    ink_center(d, text_cx, y, ep["series"], f_series, white, 2)
    y += 70
    for line in lines:
        ink_center(d, text_cx, y, line, f_title, silver, 5)
        y += line_h
    y += 40
    d.rectangle([text_cx - 110, y, text_cx + 110, y + 2], fill=(255, 255, 255, 180))
    y += 28
    ink_center(d, text_cx, y, "Sherlock Holmes", f_brand, white, 4)

    ui_path = OUT / "ui_overlay_12.png"
    ui.save(ui_path)

    master = Image.alpha_composite(bg, ui)
    out = OUT / "master_12.jpg"
    master.convert("RGB").save(out, quality=93)
    return bg_path, ui_path, out


def make_clip(ep: dict, ui_path: Path) -> Path:
    """Real looping BG *video* (blurred) + fixed cover/title + smoke + bars.

    Competitor-style: moving atmosphere behind locked cover/title plate.
    """
    if not BG_VIDEO.exists():
        raise FileNotFoundError(f"Missing BG video: {BG_VIDEO}")
    clip = OUT / "clip_12_15s.mp4"
    audio = AUDIO_DIR / ep["audio"]
    dark, r, g, b = ep["grade"]
    # Live Mixkit fog video → soft blur (same family as GaussianBlur(18) stills)
    # + cold Thames murky grade so highway detail dissolves into flares/fog
    fc = (
        f"[0:v]scale={VW}:{VH}:force_original_aspect_ratio=increase,"
        f"crop={VW}:{VH},fps={FPS},"
        f"gblur=sigma=16:steps=2,"
        f"eq=brightness=-0.18:contrast=1.15:saturation=0.55,"
        f"colorbalance=rs={r-1:.2f}:gs={g-1:.2f}:bs={b-1:.2f},"
        f"format=rgba,colorchannelmixer=aa=1[bg];"
        f"[1:v]scale={VW}:{VH},format=rgba[ui];"
        f"[bg][ui]overlay=0:0:format=auto[plated];"
        f"[2:v]scale={VW}:{VH}:force_original_aspect_ratio=increase,"
        f"crop={VW}:{VH},fps={FPS},format=rgba,colorchannelmixer=aa=0.28[sm];"
        f"[plated][sm]overlay=0:0:format=auto[base];"
        f"[3:a]aformat=channel_layouts=mono,volume=7,asplit=2[a1][a2];"
        f"[a1]showfreqs=s=360x26:mode=bar:ascale=log:fscale=lin:"
        f"win_size=2048:overlap=0.7:averaging=2:colors=white[top];"
        f"[a2]showfreqs=s=360x26:mode=bar:ascale=log:fscale=lin:"
        f"win_size=2048:overlap=0.7:averaging=2:colors=white,vflip[bot];"
        f"[top][bot]vstack,format=rgba,colorchannelmixer=aa=0.95[viz];"
        f"[base][viz]overlay=662:592:format=auto,format=yuv420p[v]"
    )
    subprocess.check_call(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-stream_loop", "-1", "-i", str(BG_VIDEO),
            "-loop", "1", "-i", str(ui_path),
            "-stream_loop", "-1", "-i", str(SMOKE),
            "-ss", "0", "-t", "15", "-i", str(audio),
            "-filter_complex", fc,
            "-map", "[v]", "-map", "3:a",
            "-t", "15",
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "24",
            "-c:a", "aac", "-b:a", "64k",
            str(clip),
        ]
    )
    return clip


def make_demo(ep: dict, clip: Path) -> Path:
    audio = AUDIO_DIR / ep["audio"]
    demo = OUT / "ep12_demo_1min_bgvideo.mp4"
    art_demo = ART / "ep12_demo_1min_bgvideo.mp4"
    subprocess.check_call(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-stream_loop", "-1", "-i", str(clip),
            "-ss", "0", "-t", str(DEMO_SECS), "-i", str(audio),
            "-map", "0:v", "-map", "1:a",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
            "-t", str(DEMO_SECS),
            "-movflags", "+faststart",
            str(demo),
        ]
    )
    subprocess.check_call(["cp", "-f", str(demo), str(art_demo)])
    subprocess.check_call(["cp", "-f", str(demo), str(OUT / "ep12_demo_1min.mp4")])
    subprocess.check_call(["cp", "-f", str(demo), str(ART / "ep12_demo_1min.mp4")])

    # Two frames far apart — prove live BG *video* motion (cover stays put)
    f0 = ART / "ep12_bgvideo_t2.jpg"
    f1 = ART / "ep12_bgvideo_t12.jpg"
    for ss, dest in (("2", f0), ("12", f1)):
        subprocess.check_call(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-ss", ss, "-i", str(demo), "-frames:v", "1", "-q:v", "2", str(dest),
            ]
        )
    frame = OUT / "ep12_demo_frame.jpg"
    subprocess.check_call(["cp", "-f", str(f1), str(frame)])
    subprocess.check_call(["cp", "-f", str(f1), str(ART / "ep12_demo_frame.jpg")])
    return demo


def main():
    print("EP12 UI layers...", flush=True)
    _bg_still, ui_path, master = build_layers(EP)
    print("EP12 clip (BG VIDEO + blur + smoke + viz)...", flush=True)
    clip = make_clip(EP, ui_path)
    print("EP12 1min demo...", flush=True)
    demo = make_demo(EP, clip)
    info = {
        "n": 12,
        "title": " ".join(EP["title"]),
        "audio_title": "When the Thames Gave Back Its Dead",
        "bg_video": str(BG_VIDEO),
        "bg_source": BG_SOURCE,
        "bg_note": (
            "Mixkit 9678 night fog city highway — looping stock video "
            "(fog + light flares), Mixkit License, not a still"
        ),
        "blur": "gblur sigma=16 on live BG video + cold Thames color grade",
        "layers": "BG video (blurred) → fixed cover/title → smoke → audio bars",
        "demo": str(demo),
        "size": demo.stat().st_size,
        "duration": DEMO_SECS,
        "artifact": str(ART / "ep12_demo_1min_bgvideo.mp4"),
        "frame": str(ART / "ep12_demo_frame.jpg"),
    }
    (OUT / "manifest.json").write_text(json.dumps(info, indent=2))
    print("DONE", json.dumps(info, indent=2), flush=True)


if __name__ == "__main__":
    main()
