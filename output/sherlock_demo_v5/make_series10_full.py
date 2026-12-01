#!/usr/bin/env python3
"""
Build first 10 full videos:
- unique non-copyright BG per episode (graded/blurred)
- HD cover left + BBC-style centered title text right
- looping smoke
- full narration audio
Fast path: 15s smoke clip → video-copy loop under audio.
"""
from __future__ import annotations

import json
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

ROOT = Path("/workspace/output/sherlock_demo_v5")
FONT = ROOT / "fonts"
COVER_DIR = ROOT / "covers_hd_from_user_grid"
AUDIO_DIR = ROOT / "audio"
BG_DIR = ROOT / "episode_bgs"
OUT = ROOT / "series10_full"
ART = Path("/opt/cursor/artifacts")
SMOKE = ROOT / "stock" / "smoke.mp4"

OUT.mkdir(parents=True, exist_ok=True)
(OUT / "masters").mkdir(exist_ok=True)
(OUT / "clips").mkdir(exist_ok=True)
(OUT / "previews").mkdir(exist_ok=True)
(OUT / "full").mkdir(exist_ok=True)

W, H = 1920, 1080
VW, VH, FPS = 1280, 720, 20

GV = str(FONT / "GreatVibes-Regular.ttf")
TITLE_F = str(FONT / "Anton-Regular.ttf")
SERIES_F = str(FONT / "Oswald-SemiBold.ttf")

EPISODES = [
    {
        "n": 1,
        "audio": "01_jack_ripper.mp3",
        "cover": "hd_cover_01.jpg",
        "bg": "bg_ep01.jpg",
        "series": "MYSTERY AUDIOBOOK",
        "title": ["JACK THE", "RIPPER'S", "NOTEBOOK"],
        "grade": (0.55, 0.92, 1.05, 0.88),
    },
    {
        "n": 2,
        "audio": "02_watson_alone.mp3",
        "cover": "hd_cover_02.jpg",
        "bg": "bg_ep02.jpg",
        "series": "MYSTERY AUDIOBOOK",
        "title": ["WATSON,", "ALONE"],
        "grade": (0.50, 0.85, 1.12, 0.90),
    },
    {
        "n": 3,
        "audio": "03_own_words.mp3",
        "cover": "hd_cover_03.jpg",
        "bg": "bg_ep03.jpg",
        "series": "MYSTERY AUDIOBOOK",
        "title": ["IN MY OWN", "WORDS"],
        "grade": (0.58, 1.08, 0.95, 0.75),
    },
    {
        "n": 4,
        "audio": "04_hotline.mp3",
        "cover": "hd_cover_04.jpg",
        "bg": "bg_ep04.jpg",
        "series": "MYSTERY AUDIOBOOK",
        "title": ["THE BAKER", "STREET", "HOTLINE"],
        "grade": (0.52, 1.05, 0.92, 0.70),
    },
    {
        "n": 5,
        "audio": "05_real_holmes.mp3",
        "cover": "hd_cover_05.jpg",
        "bg": "bg_ep05.jpg",
        "series": "MYSTERY AUDIOBOOK",
        "title": ["WAS THERE A", "REAL SHERLOCK", "HOLMES?"],
        "grade": (0.48, 0.80, 0.88, 1.10),
    },
    {
        "n": 6,
        "audio": "06_violinist.mp3",
        "cover": "hd_cover_06.jpg",
        "bg": "bg_ep06.jpg",
        "series": "MYSTERY AUDIOBOOK",
        "title": ["HOW A DEAD", "VIOLINIST PLAYED", "ONE LAST NOTE"],
        "grade": (0.50, 1.10, 0.80, 0.78),
    },
    {
        "n": 7,
        "audio": "07_seven_days.mp3",
        "cover": "hd_cover_07.jpg",
        "bg": "bg_ep07.jpg",
        "series": "MYSTERY AUDIOBOOK",
        "title": ["SEVEN DAYS TO", "FIND THE MAN", "WHO WAS", "NEVER BORN"],
        "grade": (0.45, 0.90, 0.90, 0.90),
    },
    {
        "n": 8,
        "audio": "08_million.mp3",
        "cover": "hd_cover_08.jpg",
        "bg": "bg_ep08.jpg",
        "series": "MYSTERY AUDIOBOOK",
        "title": ["A MILLION", "POUNDS", "VANISHED"],
        "grade": (0.50, 0.75, 0.95, 1.08),
    },
    {
        "n": 9,
        "audio": "09_duchess.mp3",
        "cover": "hd_cover_09.jpg",
        "bg": "bg_ep09.jpg",
        "series": "MYSTERY AUDIOBOOK",
        "title": ["WHY THE DUCHESS", "BURNED HER OWN", "PORTRAIT"],
        "grade": (0.52, 1.05, 0.88, 0.72),
    },
    {
        "n": 10,
        "audio": "10_tuesdays.mp3",
        "cover": "hd_cover_10.jpg",
        "bg": "bg_ep10.jpg",
        "series": "MYSTERY AUDIOBOOK",
        "title": ["ONLY ON", "TUESDAYS"],
        "grade": (0.50, 0.85, 1.05, 0.80),
    },
]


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
    """Unique atmosphere plate: blur away any baked text, grade, vignette."""
    path = BG_DIR / ep["bg"]
    if not path.exists():
        path = BG_DIR / f"stock_{ep['n']}.jpg"
    if not path.exists():
        path = BG_DIR / "stock_1.jpg"
    im = Image.open(path).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    # Heavy blur kills accidental AI text on generated plates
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

    # right veil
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
    # scale title size for long stacks
    tsize = 100 if len(lines) <= 3 else (88 if len(lines) == 4 else 78)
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

    out = OUT / "masters" / f"master_{ep['n']:02d}.jpg"
    base.convert("RGB").save(out, quality=93)
    return out


def audio_dur(path: Path) -> float:
    return float(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nw=1:nk=1", str(path)],
            text=True,
        ).strip()
    )


def make_clip(ep: dict, master: Path) -> Path:
    """15s loopable plate: smoke + white mirrored audio bars (competitor style)."""
    clip = OUT / "clips" / f"clip_{ep['n']:02d}_15s.mp4"
    audio = AUDIO_DIR / ep["audio"]
    # Mirrored frequency bars (up + down from center) like the user's reference
    fc = (
        f"[0:v]scale={VW}:{VH},fps={FPS},format=rgba[bg];"
        f"[1:v]scale={VW}:{VH}:force_original_aspect_ratio=increase,"
        f"crop={VW}:{VH},fps={FPS},format=rgba,colorchannelmixer=aa=0.28[sm];"
        f"[bg][sm]overlay=0:0:format=auto[base];"
        f"[2:a]aformat=channel_layouts=mono,volume=14,asplit=2[a1][a2];"
        f"[a1]showfreqs=s=980x72:mode=bar:ascale=log:fscale=lin:"
        f"win_size=1024:overlap=0.5:averaging=1:colors=white[top];"
        f"[a2]showfreqs=s=980x72:mode=bar:ascale=log:fscale=lin:"
        f"win_size=1024:overlap=0.5:averaging=1:colors=white,vflip[bot];"
        f"[top][bot]vstack,format=rgba,colorchannelmixer=aa=0.98[viz];"
        f"[base][viz]overlay=(W-w)/2:H-h-22:format=auto,format=yuv420p[v]"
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


def make_full(ep: dict, clip: Path) -> Path:
    audio = AUDIO_DIR / ep["audio"]
    full = OUT / "full" / f"ep{ep['n']:02d}_full.mp4"
    preview = OUT / "previews" / f"ep{ep['n']:02d}_preview_30s.mp4"
    dur = audio_dur(audio)
    subprocess.check_call(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-stream_loop", "-1", "-i", str(clip),
            "-i", str(audio),
            "-map", "0:v", "-map", "1:a",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
            "-t", f"{dur:.3f}",
            "-movflags", "+faststart",
            str(full),
        ]
    )
    subprocess.check_call(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(full), "-t", "30", "-c", "copy", str(preview),
        ]
    )
    # chat preview frame
    frame = ART / f"series10_ep{ep['n']:02d}_preview.jpg"
    subprocess.check_call(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-ss", "6", "-i", str(preview), "-frames:v", "1", str(frame),
        ]
    )
    return full


def process_one(ep: dict) -> dict:
    print(f"EP{ep['n']:02d} master...", flush=True)
    master = build_master(ep)
    print(f"EP{ep['n']:02d} clip...", flush=True)
    clip = make_clip(ep, master)
    print(f"EP{ep['n']:02d} full...", flush=True)
    full = make_full(ep, clip)
    info = {
        "n": ep["n"],
        "title": " ".join(ep["title"]),
        "full": str(full),
        "size": full.stat().st_size,
        "duration": audio_dur(AUDIO_DIR / ep["audio"]),
        "preview": str(OUT / "previews" / f"ep{ep['n']:02d}_preview_30s.mp4"),
    }
    print(f"EP{ep['n']:02d} DONE {info['duration']:.0f}s {info['size']/1e6:.0f}MB", flush=True)
    return info


def main():
    results = []
    for ep in EPISODES:
        results.append(process_one(ep))

    # contact sheet of preview frames
    cols, tw = 5, 240
    sheet = Image.new("RGB", (cols * tw + 16, 2 * tw + 16), (8, 8, 10))
    for i in range(10):
        p = ART / f"series10_ep{i+1:02d}_preview.jpg"
        if not p.exists():
            continue
        r, c = divmod(i, cols)
        sheet.paste(Image.open(p).resize((tw - 6, tw - 6), Image.Resampling.LANCZOS), (8 + c * tw + 3, 8 + r * tw + 3))
    sheet.save(OUT / "series10_qa.jpg", quality=90)
    sheet.save(ART / "series10_qa.jpg", quality=90)

    (OUT / "manifest.json").write_text(json.dumps(results, indent=2))
    print("ALL DONE", json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
