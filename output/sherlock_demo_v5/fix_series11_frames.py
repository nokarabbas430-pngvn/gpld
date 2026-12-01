#!/usr/bin/env python3
"""
HD the user's series-11 covers WITHOUT rewriting typography.

1) Clean-crop each cover from the 5x2 grid (keep original art + text pixels)
2) Real-ESRGAN x4 upscale (CPU)
3) Place into 1024x1024 with dark edge-matched padding (no stretch, no re-typeset)
"""
from __future__ import annotations

import sys
import types
import urllib.request
from pathlib import Path

import cv2
import numpy as np
import torchvision.transforms.functional as TVF
from PIL import Image, ImageEnhance, ImageFilter, ImageOps

# basicsr/torchvision compatibility shim
sys.modules["torchvision.transforms.functional_tensor"] = types.SimpleNamespace(
    rgb_to_grayscale=TVF.rgb_to_grayscale
)

from basicsr.archs.rrdbnet_arch import RRDBNet  # noqa: E402
from realesrgan import RealESRGANer  # noqa: E402

ROOT = Path("/workspace/output/sherlock_demo_v5")
SRC = ROOT / "refs_series11_grid" / "user_grid_series11.jpg"
OUT = ROOT / "covers_series11_frames"
ART = Path("/opt/cursor/artifacts")
WEIGHTS = Path("/tmp/RealESRGAN_x4plus.pth")

OUT.mkdir(parents=True, exist_ok=True)
ART.mkdir(parents=True, exist_ok=True)
S = 1024

TITLES = [
    "NINE LETTERS, ONE LIAR",
    "WHEN THE THAMES GAVE BACK ITS DEAD",
    "AN HEIRESS, A HANGMAN, AND A MISSING WILL",
    "MYCROFT'S LAST REQUEST",
    "THE CASE I NEVER TOLD HOLMES I'D SOLVED",
    "A SURGEON'S HANDS",
    "THE PATIENT WHO KNEW TOMORROW'S NEWS",
    "WHAT THE DOG REFUSED TO SMELL",
    "MY WIFE'S FIRST CASE",
    "THREE FUNERALS AND NO BODY",
]


def detect_splits(gray: np.ndarray) -> tuple[list[int], list[int]]:
    def smooth(x, k=11):
        k = max(1, k | 1)
        return np.convolve(x, np.ones(k) / k, mode="same")

    cb = smooth(gray.mean(axis=0))
    rb = smooth(gray.mean(axis=1))
    H, W = gray.shape

    def valleys(x, distance, expect):
        mins = []
        for i in range(distance, len(x) - distance):
            window = x[i - distance : i + distance + 1]
            if x[i] == window.min() and x[i] < np.percentile(x, 35):
                if not mins or i - mins[-1] >= distance:
                    mins.append(i)
                elif x[i] < x[mins[-1]]:
                    mins[-1] = i
        if len(mins) > expect:
            mins = sorted(i for _, i in sorted((x[i], i) for i in mins)[:expect])
        return mins

    xs = [0] + valleys(cb, W // 12, 4) + [W]
    ys = [0] + valleys(rb, H // 5, 1) + [H]
    return xs, ys


def trim_bleed(cell: Image.Image, max_trim: int = 14) -> Image.Image:
    a = np.asarray(cell).astype(np.float32)
    h, w, _ = a.shape

    def junk(strip: np.ndarray, ref: np.ndarray) -> bool:
        if strip.mean() < max(8.0, ref.mean() * 0.42):
            return True
        if abs(strip.mean() - ref.mean()) > 24:
            return True
        return False

    left = top = 0
    right, bot = w, h
    for i in range(max_trim):
        if junk(a[:, i], a[:, i + 4 : i + 14]):
            left = i + 1
        else:
            break
    for i in range(max_trim):
        j = w - 1 - i
        if junk(a[:, j], a[:, j - 14 : j - 4]):
            right = j
        else:
            break
    for i in range(max_trim):
        if junk(a[i, :], a[i + 4 : i + 14, :]):
            top = i + 1
        else:
            break
    for i in range(max_trim):
        j = h - 1 - i
        if junk(a[j, :], a[j - 14 : j - 4, :]):
            bot = j
        else:
            break
    if right - left < w * 0.7 or bot - top < h * 0.7:
        return cell
    return cell.crop((left, top, right, bot))


def extract_cells(grid: Image.Image) -> list[Image.Image]:
    gray = np.asarray(grid.convert("RGB")).astype(np.float32).mean(axis=2)
    xs, ys = detect_splits(gray)
    print("xs", xs)
    print("ys", ys)
    cells = []
    for r in range(2):
        for c in range(5):
            # Tight gutters only — keep full cover text (header + footer)
            x0 = xs[c] + (4 if c > 0 else 1)
            x1 = xs[c + 1] - (4 if c < 4 else 1)
            y0 = ys[r] + (3 if r > 0 else 1)
            y1 = ys[r + 1] - (3 if r < 1 else 1)
            cells.append(trim_bleed(grid.crop((x0, y0, x1, y1)), max_trim=8))
    return cells


def load_upsampler() -> RealESRGANer:
    if not WEIGHTS.exists():
        print("downloading RealESRGAN weights…", flush=True)
        urllib.request.urlretrieve(
            "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth",
            WEIGHTS,
        )
    model = RRDBNet(
        num_in_ch=3, num_out_ch=3, num_feat=64, num_block=23, num_grow_ch=32, scale=4
    )
    return RealESRGANer(
        scale=4,
        model_path=str(WEIGHTS),
        model=model,
        tile=200,
        tile_pad=10,
        pre_pad=0,
        half=False,
        device="cpu",
    )


def upscale(cell: Image.Image, upsampler: RealESRGANer) -> Image.Image:
    bgr = cv2.cvtColor(np.asarray(cell.convert("RGB")), cv2.COLOR_RGB2BGR)
    out, _ = upsampler.enhance(bgr, outscale=4)
    rgb = cv2.cvtColor(out, cv2.COLOR_BGR2RGB)
    return Image.fromarray(rgb)


def edge_pad_color(im: Image.Image) -> tuple[int, int, int]:
    a = np.asarray(im.convert("RGB")).astype(np.float32)
    border = np.concatenate(
        [
            a[:8].reshape(-1, 3),
            a[-8:].reshape(-1, 3),
            a[:, :8].reshape(-1, 3),
            a[:, -8:].reshape(-1, 3),
        ],
        axis=0,
    )
    dark = border[border.mean(axis=1) < 45]
    sample = dark if len(dark) > 20 else border
    return tuple(int(x) for x in sample.mean(axis=0))  # type: ignore


def to_square_hd(portrait_hd: Image.Image, size: int = S) -> Image.Image:
    """Keep original cover intact; pad to square (no stretch, no text rewrite)."""
    im = portrait_hd.convert("RGB")
    scale = size / im.size[1]
    new_w = max(1, int(round(im.size[0] * scale)))
    if new_w > size:
        scale = size / im.size[0]
        new_w = size
        new_h = max(1, int(round(im.size[1] * scale)))
        im = im.resize((new_w, new_h), Image.Resampling.LANCZOS)
        canvas = Image.new("RGB", (size, size), edge_pad_color(im))
        canvas.paste(im, (0, (size - new_h) // 2))
        return canvas

    im = im.resize((new_w, size), Image.Resampling.LANCZOS)
    im = im.filter(ImageFilter.UnsharpMask(radius=1.1, percent=105, threshold=2))
    im = ImageEnhance.Sharpness(im).enhance(1.05)
    canvas = Image.new("RGB", (size, size), edge_pad_color(im))
    canvas.paste(im, ((size - new_w) // 2, 0))
    return canvas


def qa_sheet(paths: list[Path], dest: Path) -> None:
    cols, tw = 5, 220
    sheet = Image.new("RGB", (cols * tw + 16, 2 * tw + 16), (8, 8, 10))
    for i, p in enumerate(paths):
        im = ImageOps.fit(Image.open(p).convert("RGB"), (tw - 8, tw - 8))
        r, c = divmod(i, cols)
        sheet.paste(im, (8 + c * tw + 4, 8 + r * tw + 4))
    sheet.save(dest, quality=92)


def main() -> None:
    grid = Image.open(SRC).convert("RGB")
    cells = extract_cells(grid)
    assert len(cells) == 10
    upsampler = load_upsampler()

    paths = []
    for i, cell in enumerate(cells, 1):
        raw = OUT / f"raw_portrait_{i:02d}.jpg"
        cell.save(raw, quality=98)
        print(f"{i:02d} upscaling (original text kept)…", flush=True)
        hd = upscale(cell, upsampler)
        hd.save(OUT / f"hd_portrait_{i:02d}.jpg", quality=95)

        square = to_square_hd(hd, S)
        out = OUT / f"frame_cover_{i:02d}.jpg"
        square.save(out, quality=95)
        square.save(ART / f"series11_frame_{i:02d}.jpg", quality=95)
        # also export pure portrait HD to artifacts for chat
        hd.save(ART / f"series11_hd_portrait_{i:02d}.jpg", quality=95)
        paths.append(out)
        print(
            f"{i:02d} {TITLES[i-1][:36]:36s} "
            f"raw={cell.size} hd={hd.size} sq={square.size}",
            flush=True,
        )

    qa_sheet(paths, OUT / "frames_qa.jpg")
    qa_sheet(paths, ART / "series11_frames_qa.jpg")
    # portrait QA too
    pq = [OUT / f"hd_portrait_{i:02d}.jpg" for i in range(1, 11)]
    cols, tw = 5, 160
    sheet = Image.new("RGB", (cols * tw + 16, 2 * int(tw * 1.65) + 16), (8, 8, 10))
    th = int(tw * 1.6)
    for i, p in enumerate(pq):
        im = Image.open(p).convert("RGB")
        im.thumbnail((tw - 8, th - 8), Image.Resampling.LANCZOS)
        r, c = divmod(i, cols)
        ox = 8 + c * tw + (tw - 8 - im.size[0]) // 2
        oy = 8 + r * th + (th - 8 - im.size[1]) // 2
        sheet.paste(im, (ox, oy))
    sheet.save(OUT / "portraits_qa.jpg", quality=92)
    sheet.save(ART / "series11_portraits_qa.jpg", quality=92)

    (OUT / "TITLES.txt").write_text(
        "\n".join(f"{i:02d}. {t}" for i, t in enumerate(TITLES, 1)) + "\n"
    )
    print("DONE — original covers HD'd, text untouched")


if __name__ == "__main__":
    main()
