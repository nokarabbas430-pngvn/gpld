#!/usr/bin/env python3
"""Full videos for Sherlock episodes 13–50.

Ep12-approved template:
  unique Mixkit looping BG video → gblur + grade → fixed cover left / title right
  → smoke → mirrored audio bars → stream-loop under full narration.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path("/workspace/output/sherlock_demo_v5")
FONT = ROOT / "fonts"
COVER_DIR = ROOT / "covers_hd_from_user_grid"
AUDIO_DIR = ROOT / "audio"
BG_DIR = ROOT / "stock" / "bg_loops"
OUT = ROOT / "series13_50_full"
ART = Path("/opt/cursor/artifacts")
SMOKE = ROOT / "stock" / "smoke.mp4"
EPS_PATH = OUT / "episodes.json"

W, H = 1920, 1080
VW, VH, FPS = 1280, 720, 20
CLIP_SECS = 15

GV = str(FONT / "GreatVibes-Regular.ttf")
TITLE_F = str(FONT / "Anton-Regular.ttf")
SERIES_F = str(FONT / "Oswald-SemiBold.ttf")

for sub in ("masters", "ui", "clips", "previews", "full", "frames", "logs"):
    (OUT / sub).mkdir(parents=True, exist_ok=True)
ART.mkdir(parents=True, exist_ok=True)


def F(path: str, size: int):
    return ImageFont.truetype(path, size)


def wh(font, text: str):
    d = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    b = d.textbbox((0, 0), text, font=font)
    return b[2] - b[0], b[3] - b[1]


def ink_center(d, cx, y, text, font, fill, off=3):
    tw, _ = wh(font, text)
    x = int(cx - tw / 2)
    for dx, dy in ((off, off), (off + 1, off), (off, off + 1)):
        d.text((x + dx, y + dy), text, font=font, fill=(0, 0, 0, 230))
    d.text((x, y), text, font=font, fill=fill)


def audio_dur(path: Path) -> float:
    return float(
        subprocess.check_output(
            [
                "ffprobe", "-v", "error", "-show_entries", "format=duration",
                "-of", "default=nw=1:nk=1", str(path),
            ],
            text=True,
        ).strip()
    )


def build_ui(ep: dict) -> Path:
    """Transparent overlay: cover left + title right (fixed over moving BG)."""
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

    ui_path = OUT / "ui" / f"ui_{ep['n']:02d}.png"
    ui.save(ui_path)

    # Still master for QA (first frame of BG + UI)
    bg_video = BG_DIR / ep["bg_video"]
    still = OUT / "masters" / f"master_{ep['n']:02d}.jpg"
    subprocess.check_call(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(bg_video), "-frames:v", "1",
            "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},gblur=sigma=16",
            str(OUT / "masters" / f"bgstill_{ep['n']:02d}.jpg"),
        ]
    )
    base = Image.open(OUT / "masters" / f"bgstill_{ep['n']:02d}.jpg").convert("RGBA")
    Image.alpha_composite(base, ui).convert("RGB").save(still, quality=92)
    return ui_path


def make_clip(ep: dict, ui_path: Path) -> Path:
    bg_video = BG_DIR / ep["bg_video"]
    audio = AUDIO_DIR / ep["audio"]
    clip = OUT / "clips" / f"clip_{ep['n']:02d}_{CLIP_SECS}s.mp4"
    if not bg_video.exists():
        raise FileNotFoundError(bg_video)
    if not audio.exists():
        raise FileNotFoundError(audio)
    if not SMOKE.exists():
        raise FileNotFoundError(SMOKE)

    dark, r, g, b = [float(x) for x in ep["grade"]]
    fc = (
        f"[0:v]scale={VW}:{VH}:force_original_aspect_ratio=increase,"
        f"crop={VW}:{VH},fps={FPS},"
        f"gblur=sigma=16:steps=2,"
        f"eq=brightness=-0.16:contrast=1.14:saturation=0.58,"
        f"colorbalance=rs={r-1:.2f}:gs={g-1:.2f}:bs={b-1:.2f},"
        f"format=rgba[bg];"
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
            "-stream_loop", "-1", "-i", str(bg_video),
            "-loop", "1", "-i", str(ui_path),
            "-stream_loop", "-1", "-i", str(SMOKE),
            "-ss", "0", "-t", str(CLIP_SECS), "-i", str(audio),
            "-filter_complex", fc,
            "-map", "[v]", "-map", "3:a",
            "-t", str(CLIP_SECS),
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "24",
            "-c:a", "aac", "-b:a", "64k",
            str(clip),
        ]
    )
    return clip


def make_full(ep: dict, clip: Path) -> dict:
    audio = AUDIO_DIR / ep["audio"]
    full = OUT / "full" / f"ep{ep['n']:02d}_full.mp4"
    preview = OUT / "previews" / f"ep{ep['n']:02d}_preview_30s.mp4"
    frame = OUT / "frames" / f"ep{ep['n']:02d}_frame.jpg"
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
    subprocess.check_call(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-ss", "8", "-i", str(preview), "-frames:v", "1", "-q:v", "2", str(frame),
        ]
    )
    art_frame = ART / f"series13_50_ep{ep['n']:02d}_frame.jpg"
    subprocess.check_call(["cp", "-f", str(frame), str(art_frame)])
    info = {
        "n": ep["n"],
        "title": " ".join(ep["title"]),
        "full_title": ep.get("full_title", ""),
        "bg_video": ep["bg_video"],
        "cover": ep["cover"],
        "full": str(full),
        "preview": str(preview),
        "frame": str(frame),
        "size": full.stat().st_size,
        "duration": dur,
    }
    (OUT / "logs" / f"ep{ep['n']:02d}.json").write_text(json.dumps(info, indent=2))
    return info


def process_one(ep: dict) -> dict:
    n = ep["n"]
    print(f"EP{n:02d} UI...", flush=True)
    ui = build_ui(ep)
    print(f"EP{n:02d} clip (BG video+blur+smoke)...", flush=True)
    clip = make_clip(ep, ui)
    print(f"EP{n:02d} full encode...", flush=True)
    info = make_full(ep, clip)
    print(
        f"EP{n:02d} DONE {info['duration']:.0f}s {info['size']/1e6:.0f}MB "
        f"bg={ep['bg_video']}",
        flush=True,
    )
    return info


def load_episodes(only: list[int] | None) -> list[dict]:
    eps = json.loads(EPS_PATH.read_text())
    # sanitize grades to plain floats
    for ep in eps:
        ep["grade"] = [float(x) for x in ep["grade"]]
    if only:
        want = set(only)
        eps = [e for e in eps if e["n"] in want]
    return eps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", type=int, nargs="*", help="Episode numbers to build")
    ap.add_argument("--workers", type=int, default=1, help="Parallel episode workers")
    args = ap.parse_args()
    eps = load_episodes(args.only)
    if not eps:
        print("No episodes selected", file=sys.stderr)
        sys.exit(1)

    results = []
    if args.workers <= 1:
        for ep in eps:
            results.append(process_one(ep))
    else:
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = {ex.submit(process_one, ep): ep["n"] for ep in eps}
            for fut in as_completed(futs):
                results.append(fut.result())
        results.sort(key=lambda r: r["n"])

    manifest_path = OUT / "manifest.json"
    existing = []
    if manifest_path.exists():
        try:
            existing = json.loads(manifest_path.read_text())
        except Exception:
            existing = []
    by_n = {r["n"]: r for r in existing}
    for r in results:
        by_n[r["n"]] = r
    merged = [by_n[k] for k in sorted(by_n)]
    manifest_path.write_text(json.dumps(merged, indent=2))
    print("BATCH DONE", json.dumps(results, indent=2), flush=True)


if __name__ == "__main__":
    main()
