#!/usr/bin/env python3
"""1-minute demo for episode 11 — same style as series10 (cover + title + smoke + mirrored viz)."""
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
OUT = ROOT / "ep11_demo"
ART = Path("/opt/cursor/artifacts")
SMOKE = ROOT / "stock" / "smoke.mp4"

OUT.mkdir(parents=True, exist_ok=True)
ART.mkdir(parents=True, exist_ok=True)

W, H = 1920, 1080
VW, VH, FPS = 1280, 720, 20
DEMO_SECS = 60

GV = str(FONT / "GreatVibes-Regular.ttf")
TITLE_F = str(FONT / "Anton-Regular.ttf")
SERIES_F = str(FONT / "Oswald-SemiBold.ttf")

EP = {
    "n": 11,
    "audio": "11_nine_letters.mp3",
    "cover": "hd_cover_11.jpg",
    "bg": "bg_ep11.jpg",
    "series": "MYSTERY AUDIOBOOK",
    "title": ["NINE LETTERS,", "ONE LIAR"],
    "grade": (0.48, 0.88, 0.95, 1.12),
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


def build_master(ep: dict) -> Path:
    base = prepare_bg(ep).convert("RGBA")
    d = ImageDraw.Draw(base)

    cover = Image.open(COVER_DIR / ep["cover"]).convert("RGBA")
    side = 700
    cover = cover.resize((side, side), Image.Resampling.LANCZOS)
    cx, cy = 70, (H - side) // 2
    shadow = Image.new("RGBA", (side + 60, side + 60), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle([12, 12, side + 36, side + 36], radius=10, fill=(0, 0, 0, 180))
    shadow = shadow.filter(ImageFilter.GaussianBlur(22))
    base.alpha_composite(shadow, (cx - 6, cy + 14))
    base.alpha_composite(cover, (cx, cy))

    panel = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(panel)
    for x in range(780, W):
        a = int(95 * ((x - 780) / (W - 780)) ** 0.7)
        pd.line([(x, 0), (x, H)], fill=(0, 0, 0, min(a, 120)))
    base.alpha_composite(panel)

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

    out = OUT / "master_11.jpg"
    base.convert("RGB").save(out, quality=93)
    return out


def make_clip(ep: dict, master: Path) -> Path:
    """15s loopable plate: smoke + white mirrored audio bars."""
    clip = OUT / "clip_11_15s.mp4"
    audio = AUDIO_DIR / ep["audio"]
    fc = (
        f"[0:v]scale={VW}:{VH},fps={FPS},format=rgba[bg];"
        f"[1:v]scale={VW}:{VH}:force_original_aspect_ratio=increase,"
        f"crop={VW}:{VH},fps={FPS},format=rgba,colorchannelmixer=aa=0.28[sm];"
        f"[bg][sm]overlay=0:0:format=auto[base];"
        # Size kept (360x52); position from newest user screenshot 67ae2090
        # (right under title text). Mapped red center → overlay 662,592 on 1280x720.
        f"[2:a]aformat=channel_layouts=mono,volume=7,asplit=2[a1][a2];"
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
            "-loop", "1", "-i", str(master),
            "-stream_loop", "-1", "-i", str(SMOKE),
            "-ss", "0", "-t", "15", "-i", str(audio),
            "-filter_complex", fc,
            "-map", "[v]", "-map", "2:a",
            "-t", "15",
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "24",
            "-c:a", "aac", "-b:a", "64k",
            str(clip),
        ]
    )
    return clip


def make_demo(ep: dict, clip: Path) -> Path:
    audio = AUDIO_DIR / ep["audio"]
    # Unique filenames so chat/artifacts cannot serve a stale previous render
    demo = OUT / "ep11_demo_1min_pos2.mp4"
    art_demo = ART / "ep11_demo_1min_pos2.mp4"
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
    # keep legacy names updated too
    subprocess.check_call(["cp", "-f", str(demo), str(OUT / "ep11_demo_1min.mp4")])
    subprocess.check_call(["cp", "-f", str(demo), str(ART / "ep11_demo_1min.mp4")])

    frame = OUT / "ep11_bars_pos2_proof.jpg"
    art_frame = ART / "ep11_bars_pos2_proof.jpg"
    subprocess.check_call(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-ss", "3", "-i", str(demo), "-frames:v", "1", "-q:v", "2", str(frame),
        ]
    )
    subprocess.check_call(["cp", "-f", str(frame), str(art_frame)])
    subprocess.check_call(["cp", "-f", str(frame), str(OUT / "ep11_demo_frame.jpg")])
    subprocess.check_call(["cp", "-f", str(frame), str(ART / "ep11_demo_frame.jpg")])
    return demo


def main():
    print("EP11 master...", flush=True)
    master = build_master(EP)
    print("EP11 clip...", flush=True)
    clip = make_clip(EP, master)
    print("EP11 1min demo...", flush=True)
    demo = make_demo(EP, clip)
    info = {
        "n": 11,
        "title": " ".join(EP["title"]),
        "demo": str(demo),
        "size": demo.stat().st_size,
        "duration": DEMO_SECS,
        "artifact": str(ART / "ep11_demo_1min.mp4"),
        "frame": str(ART / "ep11_demo_frame.jpg"),
    }
    (OUT / "manifest.json").write_text(json.dumps(info, indent=2))
    print("DONE", json.dumps(info, indent=2), flush=True)


if __name__ == "__main__":
    main()
