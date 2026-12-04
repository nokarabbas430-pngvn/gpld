#!/usr/bin/env python3
"""Encode all 50 Agatha BBC Radio Drama full videos (fast 2-stage).

Stage A: 12s plated loop = Mixkit BG (blurred) + fixed cover/title UI
Stage B: loop plate for full audio, atempo=0.97, Retro Audio Spectrum overlay

Layout locked from Styles demo.
"""
from __future__ import annotations

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path("/workspace/output/sherlock_demo_v5")
SYS = ROOT / "agatha_cover_system"
FONT = ROOT / "fonts"
COVER_DIR = SYS / "covers"
AUDIO_DIR = SYS / "audio"
BG_DIR = ROOT / "stock" / "bg_loops"
SMOKE = ROOT / "stock" / "smoke.mp4"
OUT = SYS / "series50_full"
FULL = OUT / "full"
UI = OUT / "ui"
LOOPS = OUT / "loops"
LOGS = OUT / "logs"
FRAMES = OUT / "frames"
ART = Path("/opt/cursor/artifacts")

for d in (FULL, UI, LOOPS, LOGS, FRAMES, ART):
    d.mkdir(parents=True, exist_ok=True)

# Full videos MUST be 1920x1080 (user-locked). Compress with CRF, never downscale to 720.
W, H = 1920, 1080
VW, VH = 1920, 1080
FPS = 20
LOOP_SECS = 12
ATEMPO = 0.97
CRF = 24

GV = str(FONT / "GreatVibes-Regular.ttf")
TITLE_F = str(FONT / "Anton-Regular.ttf")
SERIES_F = str(FONT / "Oswald-SemiBold.ttf")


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


def build_ui(ep: dict) -> Path:
    ui_path = UI / f"{ep['n']:02d}_ui.png"
    if ui_path.exists() and ui_path.stat().st_size > 10000:
        return ui_path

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
        a = int(100 * ((x - 780) / (W - 780)) ** 0.7)
        pd.line([(x, 0), (x, H)], fill=(0, 0, 0, min(a, 125)))
    ui.alpha_composite(panel)

    text_cx = 780 + (W - 780) // 2
    white = (255, 255, 255, 255)
    gold = (212, 175, 110, 255)

    lines = ep["title_lines"]
    tsize = 96 if max(len(x) for x in lines) <= 18 else 82
    f_series = F(SERIES_F, 28)
    f_title = F(TITLE_F, tsize)
    f_brand = F(GV, 88)
    f_sub = F(SERIES_F, 22)
    f_det = F(SERIES_F, 24)

    line_h = int(tsize * 1.06)
    det = (ep.get("detective") or "").strip()
    extra = 50 if det else 0
    total_h = 36 + 64 + extra + len(lines) * line_h + 36 + 24 + 90 + 40
    y = max(80, (H - total_h) // 2 - 70)

    ink_center(d, text_cx, y, "BBC RADIO DRAMA", f_series, white, 2)
    y += 54
    if det:
        ink_center(d, text_cx, y, det, f_det, gold, 2)
        y += 46
    for line in lines:
        ink_center(d, text_cx, y, line, f_title, white, 5)
        y += line_h
    y += 28
    d.rectangle([text_cx - 120, y, text_cx + 120, y + 2], fill=(212, 175, 110, 200))
    y += 26
    ink_center(d, text_cx, y, "Agatha Christie", f_brand, white, 4)
    y += 92
    ink_center(d, text_cx, y, "A BBC RADIO 4 FULL-CAST DRAMATISATION", f_sub, white, 2)

    ui.save(ui_path)
    return ui_path


def audio_duration(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=nw=1:nk=1", str(path),
        ],
        text=True,
    ).strip()
    return float(out)


def make_loop(ep: dict, ui_path: Path, force: bool = False) -> Path:
    """Stage A: short plated BG+UI loop (no spectrum)."""
    loop = LOOPS / f"{ep['n']:02d}_plate_{LOOP_SECS}s.mp4"
    if loop.exists() and loop.stat().st_size > 200_000 and not force:
        return loop
    bg = BG_DIR / ep["bg_video"]
    smoke = SMOKE if SMOKE.exists() else None
    if smoke:
        fc = (
            f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,"
            f"crop={W}:{H},fps={FPS},"
            f"gblur=sigma=14:steps=2,"
            f"eq=brightness=-0.16:contrast=1.12:saturation=0.62,"
            f"format=rgba[bg];"
            f"[2:v]scale={W}:{H}:force_original_aspect_ratio=increase,"
            f"crop={W}:{H},fps={FPS},format=rgba,colorchannelmixer=aa=0.16[sm];"
            f"[bg][sm]overlay=0:0:format=auto[atmos];"
            f"[1:v]scale={W}:{H},format=rgba[ui];"
            f"[atmos][ui]overlay=0:0:format=auto,format=yuv420p[v]"
        )
        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-stream_loop", "-1", "-i", str(bg),
            "-loop", "1", "-i", str(ui_path),
            "-stream_loop", "-1", "-i", str(smoke),
            "-filter_complex", fc,
            "-map", "[v]",
            "-t", str(LOOP_SECS),
            "-an",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-pix_fmt", "yuv420p",
            str(loop),
        ]
    else:
        fc = (
            f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,"
            f"crop={W}:{H},fps={FPS},"
            f"gblur=sigma=14:steps=2,"
            f"eq=brightness=-0.16:contrast=1.12:saturation=0.62,"
            f"format=rgba[bg];"
            f"[1:v]scale={W}:{H},format=rgba[ui];"
            f"[bg][ui]overlay=0:0:format=auto,format=yuv420p[v]"
        )
        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-stream_loop", "-1", "-i", str(bg),
            "-loop", "1", "-i", str(ui_path),
            "-filter_complex", fc,
            "-map", "[v]",
            "-t", str(LOOP_SECS),
            "-an",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-pix_fmt", "yuv420p",
            str(loop),
        ]
    subprocess.check_call(cmd)
    return loop


def encode_one(ep: dict, force: bool = False) -> dict:
    audio = AUDIO_DIR / ep["audio"]
    bg = BG_DIR / ep["bg_video"]
    out = FULL / ep["out"]
    log = LOGS / f"{ep['n']:02d}.log"

    if not audio.exists() or audio.stat().st_size < 500_000:
        return {"n": ep["n"], "status": "missing_audio", "audio": str(audio)}
    if not bg.exists():
        return {"n": ep["n"], "status": "missing_bg", "bg": str(bg)}
    if out.exists() and out.stat().st_size > 5_000_000 and not force:
        return {"n": ep["n"], "status": "exists", "out": str(out), "size": out.stat().st_size}

    ui_path = build_ui(ep)
    try:
        loop = make_loop(ep, ui_path, force=force)
    except Exception as e:
        return {"n": ep["n"], "status": "loop_fail", "error": str(e)}

    src_dur = audio_duration(audio)
    out_dur = src_dur / ATEMPO

    # Stage B: 1080p + atempo + Retro Audio Spectrum (mirrored EQ bars)
    # Gold mirrored frequency bars below text — same family as approved demo bars
    # (NOT the jagged white oscilloscope line the user rejected)
    viz_x, viz_y = 1040, 960
    fc = (
        f"[0:v]scale={VW}:{VH},fps={FPS},format=rgba[base];"
        f"[1:a]atempo={ATEMPO},asplit=2[aout][aspec];"
        f"[aspec]aformat=channel_layouts=mono,volume=10,asplit=2[a1][a2];"
        f"[a1]showfreqs=s=560x42:mode=bar:ascale=log:fscale=lin:"
        f"win_size=2048:overlap=0.7:averaging=2:colors=0xD4AF6E[top];"
        f"[a2]showfreqs=s=560x42:mode=bar:ascale=log:fscale=lin:"
        f"win_size=2048:overlap=0.7:averaging=2:colors=0xD4AF6E,vflip[bot];"
        f"[top][bot]vstack,format=rgba,colorchannelmixer=aa=0.95[viz];"
        f"[base][viz]overlay={viz_x}:{viz_y}:format=auto,format=yuv420p[v]"
    )
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-stream_loop", "-1", "-i", str(loop),
        "-i", str(audio),
        "-filter_complex", fc,
        "-map", "[v]", "-map", "[aout]",
        "-t", f"{out_dur:.3f}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", str(CRF),
        "-c:a", "aac", "-b:a", "160k",
        "-movflags", "+faststart",
        str(out),
    ]
    with open(log, "w") as lf:
        lf.write(" ".join(cmd) + "\n")
        r = subprocess.run(cmd, stdout=lf, stderr=subprocess.STDOUT)
    if r.returncode != 0 or not out.exists() or out.stat().st_size < 1_000_000:
        return {"n": ep["n"], "status": "encode_fail", "log": str(log)}

    frame = FRAMES / f"{ep['n']:02d}_frame.jpg"
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-ss", "12", "-i", str(out), "-frames:v", "1", "-q:v", "2", str(frame),
        ],
        check=False,
    )
    if ep["n"] == 1 and frame.exists():
        subprocess.run(["cp", "-f", str(frame), str(ART / "agatha50_ep01_frame.jpg")], check=False)
        subprocess.run(["cp", "-f", str(out), str(ART / "01_mysterious_affair_at_styles_FULL.mp4")], check=False)

    return {
        "n": ep["n"],
        "status": "ok",
        "out": str(out),
        "size": out.stat().st_size,
        "src_dur": round(src_dur, 2),
        "out_dur": round(out_dur, 2),
        "atempo": ATEMPO,
        "frame": str(frame),
        "loop": str(loop),
    }


def main(argv: list[str]):
    eps = json.loads((OUT / "episodes.json").read_text())
    only = None
    force = "--force" in argv
    workers = 1
    for a in argv:
        if a.startswith("--only="):
            only = {int(x) for x in a.split("=", 1)[1].split(",") if x.strip()}
        if a.startswith("--workers="):
            workers = max(1, int(a.split("=", 1)[1]))

    todo = [e for e in eps if only is None or e["n"] in only]
    print(f"Encoding {len(todo)} episode(s), atempo={ATEMPO}, workers={workers}", flush=True)

    results = []
    if workers == 1:
        for e in todo:
            print(f"START {e['n']:02d} {e['title']}", flush=True)
            r = encode_one(e, force=force)
            print(f"DONE  {e['n']:02d} {r}", flush=True)
            results.append(r)
    else:
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futs = {ex.submit(encode_one, e, force): e for e in todo}
            for f in as_completed(futs):
                r = f.result()
                print(f"DONE  {r}", flush=True)
                results.append(r)

    (OUT / "encode_status.json").write_text(json.dumps(sorted(results, key=lambda x: x["n"]), indent=2))
    ok = sum(1 for r in results if r.get("status") in {"ok", "exists"})
    miss = [r["n"] for r in results if r.get("status") == "missing_audio"]
    print(f"SUMMARY ok/exists={ok}/{len(results)} missing_audio={miss}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
