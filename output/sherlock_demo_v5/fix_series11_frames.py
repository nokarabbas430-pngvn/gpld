#!/usr/bin/env python3
"""
Series-11 HD covers — preserve ORIGINAL ChatGPT text pixels.

- Clean-crop from user grid (no neighbor bleed)
- Real-ESRGAN x4 (original typography untouched)
- Fit into fixed 1024x1536 frame WITHOUT stretch
- Side-pad with edge-matched dark (no borders, no ghost text, no re-typeset)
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

sys.modules["torchvision.transforms.functional_tensor"] = types.SimpleNamespace(
    rgb_to_grayscale=TVF.rgb_to_grayscale
)

from basicsr.archs.rrdbnet_arch import RRDBNet  # noqa: E402
from realesrgan import RealESRGANer  # noqa: E402

ROOT = Path("/workspace/output/sherlock_demo_v5")
GRID = ROOT / "refs_series11_grid" / "user_grid_series11.jpg"
OUT = ROOT / "covers_series11_hd"
FRAMES = ROOT / "covers_series11_frames"
ART = Path("/opt/cursor/artifacts")
WEIGHTS = Path("/tmp/RealESRGAN_x4plus.pth")

OUT.mkdir(parents=True, exist_ok=True)
FRAMES.mkdir(parents=True, exist_ok=True)
ART.mkdir(parents=True, exist_ok=True)

# Fixed ChatGPT-style book frame
FW, FH = 1024, 1536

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


def trim_bleed(cell: Image.Image, max_trim: int = 10) -> Image.Image:
    a = np.asarray(cell).astype(np.float32)
    h, w, _ = a.shape

    def junk(strip: np.ndarray, ref: np.ndarray) -> bool:
        if strip.mean() < max(8.0, ref.mean() * 0.42):
            return True
        if abs(strip.mean() - ref.mean()) > 22:
            return True
        return False

    left = top = 0
    right, bot = w, h
    for i in range(max_trim):
        if junk(a[:, i], a[:, i + 3 : i + 12]):
            left = i + 1
        else:
            break
    for i in range(max_trim):
        j = w - 1 - i
        if junk(a[:, j], a[:, j - 12 : j - 3]):
            right = j
        else:
            break
    for i in range(max_trim):
        if junk(a[i, :], a[i + 3 : i + 12, :]):
            top = i + 1
        else:
            break
    for i in range(max_trim):
        j = h - 1 - i
        if junk(a[j, :], a[j - 12 : j - 3, :]):
            bot = j
        else:
            break
    if right - left < w * 0.75 or bot - top < h * 0.75:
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
            # Keep full ChatGPT cover including footer — only shave gutters
            x0 = xs[c] + (3 if c > 0 else 1)
            x1 = xs[c + 1] - (3 if c < 4 else 1)
            y0 = ys[r] + (2 if r > 0 else 1)
            y1 = ys[r + 1] - (2 if r < 1 else 1)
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
    return Image.fromarray(cv2.cvtColor(out, cv2.COLOR_BGR2RGB))


def edge_pad_color(im: Image.Image) -> tuple[int, int, int]:
    a = np.asarray(im.convert("RGB")).astype(np.float32)
    border = np.concatenate(
        [
            a[:10].reshape(-1, 3),
            a[-10:].reshape(-1, 3),
            a[:, :10].reshape(-1, 3),
            a[:, -10:].reshape(-1, 3),
        ],
        axis=0,
    )
    dark = border[border.mean(axis=1) < 40]
    sample = dark if len(dark) > 30 else border
    return tuple(int(x) for x in np.median(sample, axis=0))  # type: ignore


def frame_1024x1536(portrait: Image.Image) -> Image.Image:
    """
    Place original cover into 1024x1536 WITHOUT stretch.
    Scale uniformly to fit height, pad left/right with edge-matched dark.
    """
    im = portrait.convert("RGB")
    scale = FH / im.size[1]
    new_w = max(1, int(round(im.size[0] * scale)))
    new_h = FH

    if new_w > FW:
        # Rare: too wide — fit by width, pad top/bottom instead (still no stretch)
        scale = FW / im.size[0]
        new_w = FW
        new_h = max(1, int(round(im.size[1] * scale)))
        im = im.resize((new_w, new_h), Image.Resampling.LANCZOS)
        im = im.filter(ImageFilter.UnsharpMask(radius=1.0, percent=100, threshold=2))
        canvas = Image.new("RGB", (FW, FH), edge_pad_color(im))
        canvas.paste(im, (0, (FH - new_h) // 2))
        return canvas

    im = im.resize((new_w, new_h), Image.Resampling.LANCZOS)
    im = im.filter(ImageFilter.UnsharpMask(radius=1.0, percent=100, threshold=2))
    im = ImageEnhance.Sharpness(im).enhance(1.04)
    canvas = Image.new("RGB", (FW, FH), edge_pad_color(im))
    canvas.paste(im, ((FW - new_w) // 2, 0))
    return canvas


def qa_sheet(paths: list[Path], dest: Path, cell=(168, 252)) -> None:
    cols, tw, th = 5, cell[0], cell[1]
    sheet = Image.new("RGB", (cols * tw + 16, 2 * th + 16), (6, 6, 8))
    for i, p in enumerate(paths):
        im = Image.open(p).convert("RGB")
        im = ImageOps.fit(im, (tw - 6, th - 6), centering=(0.5, 0.5))
        r, c = divmod(i, cols)
        sheet.paste(im, (8 + c * tw + 3, 8 + r * th + 3))
    sheet.save(dest, quality=92)


def main() -> None:
    grid = Image.open(GRID).convert("RGB")
    cells = extract_cells(grid)
    assert len(cells) == 10
    upsampler = load_upsampler()

    paths = []
    for i, cell in enumerate(cells, 1):
        print(f"{i:02d} crop={cell.size} upscaling (text unchanged)…", flush=True)
        cell.save(FRAMES / f"raw_portrait_{i:02d}.jpg", quality=98)
        hd = upscale(cell, upsampler)
        hd.save(FRAMES / f"hd_portrait_{i:02d}.jpg", quality=95)

        framed = frame_1024x1536(hd)
        assert framed.size == (FW, FH)
        out = OUT / f"hd_cover_{i:02d}.jpg"
        framed.save(out, quality=95)
        try:
            framed.save(ART / f"series11_hd_cover_{i:02d}.jpg", quality=95)
        except OSError as e:
            print("artifact warn", e)
        paths.append(out)
        print(f"{i:02d} {TITLES[i-1][:40]:40s} -> {framed.size}", flush=True)

    qa = OUT / "hd_covers_qa.jpg"
    qa_sheet(paths, qa)
    try:
        qa_sheet(paths, ART / "series11_hd_covers_qa.jpg")
    except OSError as e:
        print("qa artifact warn", e)

    (OUT / "TITLES.txt").write_text(
        "\n".join(f"{i:02d}. {t}" for i, t in enumerate(TITLES, 1)) + "\n"
        + "\nNote: original ChatGPT text pixels preserved; framed 1024x1536 no stretch.\n"
    )
    print("DONE", qa)


if __name__ == "__main__":
    main()
