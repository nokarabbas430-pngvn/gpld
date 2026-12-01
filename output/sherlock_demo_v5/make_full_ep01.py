#!/usr/bin/env python3
"""
Full-length ep01 video — locked BBC-style layout + non-copyright BG + looping smoke.
Competitor pattern (mystery audiobook channels): static title card, drifting smoke/fog,
cover plate left, centered typography right, full narration underneath.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path("/workspace/output/sherlock_demo_v5")
OUT = ROOT / "demo_ep01_full"
OUT.mkdir(parents=True, exist_ok=True)
ART = Path("/opt/cursor/artifacts")

MASTER = ROOT / "demo_ep01_2min" / "master_frame.png"
AUDIO = ROOT / "audio" / "01_jack_ripper.mp3"
SMOKE = ROOT / "stock" / "smoke.mp4"
DUST = ROOT / "stock" / "mud_dust.png"

# 720p for deliverable size; YouTube-friendly still-card longform
W, H, FPS = 1280, 720, 24


def audio_duration() -> float:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=nw=1:nk=1", str(AUDIO),
        ],
        text=True,
    ).strip()
    return float(out)


def main():
    assert MASTER.exists(), f"missing {MASTER}"
    dur = audio_duration()
    out_mp4 = OUT / "01_full_jack_ripper_notebook.mp4"
    preview = OUT / "01_full_preview_30s.mp4"

    # Smoke: portrait stock → landscape cover, soft additive mist (competitor fog plate)
    # Dust PNG: slow drift opacity pulse via overlay
    fc = (
        f"[0:v]scale={W}:{H},fps={FPS},format=rgba,setsar=1[bg];"
        f"[1:v]scale={W}:{H}:force_original_aspect_ratio=increase,"
        f"crop={W}:{H},fps={FPS},format=rgba,"
        f"colorchannelmixer=aa=0.32,setsar=1[sm];"
        f"[2:v]scale={W}:{H},format=rgba,colorchannelmixer=aa=0.12,setsar=1[dust];"
        f"[bg][sm]overlay=0:0:format=auto[m1];"
        f"[m1][dust]overlay=0:0:format=auto,format=yuv420p[v]"
    )

    common = [
        "ffmpeg", "-y",
        "-loop", "1", "-i", str(MASTER),
        "-stream_loop", "-1", "-i", str(SMOKE),
        "-loop", "1", "-i", str(DUST),
        "-i", str(AUDIO),
        "-filter_complex", fc,
        "-map", "[v]", "-map", "3:a",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart",
    ]

    # 30s preview first (for chat)
    print("Encoding 30s preview with smoke...")
    subprocess.check_call(common + ["-t", "30", str(preview)])
    (ART / "01_full_preview_30s.mp4").write_bytes(preview.read_bytes())

    # Full length
    print(f"Encoding FULL video ({dur:.1f}s)...")
    subprocess.check_call(common + ["-t", f"{dur:.3f}", str(out_mp4)])

    meta = {
        "duration_s": dur,
        "size_bytes": out_mp4.stat().st_size,
        "path": str(out_mp4),
        "layout": "cover left + BBC-style centered text right",
        "effects": "looping stock smoke + dust overlay on non-copyright space BG",
        "resolution": f"{W}x{H}",
        "fps": FPS,
    }
    (OUT / "meta.json").write_text(json.dumps(meta, indent=2))
    print("OK", json.dumps(meta, indent=2))
    # copy preview frame
    subprocess.check_call(
        [
            "ffmpeg", "-y", "-ss", "8", "-i", str(preview),
            "-frames:v", "1", str(ART / "01_full_smoke_preview.jpg"),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


if __name__ == "__main__":
    main()
