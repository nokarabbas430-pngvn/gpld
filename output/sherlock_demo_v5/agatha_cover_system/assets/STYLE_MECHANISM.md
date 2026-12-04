# Video Style Mechanism (Locked — Ep01 Approved)

Yeh file poora editing system describe karti hai. Nayi videos isi mechanism se banti hain. Style simplify / still-image mat karo.

## 1) Canvas

| Item | Value |
|------|-------|
| Resolution | **1920 × 1080** (never 720p) |
| FPS | **20** |
| Color | yuv420p |
| Encode | libx264, preset `ultrafast` (fast batch) or `veryfast`, CRF **24** |
| Audio | AAC 160k, **atempo=0.97** (pitch kept by ffmpeg atempo) |

## 2) Layers (bottom → top)

```
[A] Mixkit looping background (full-bleed, blurred, darkened)
[B] Optional smoke overlay (low opacity)
[C] UI plate: cover (left) + right text stack + gold rule
[D] Gold mirrored EQ bars (below text, live from audio)
```

## 3) Background (Mixkit — non-copyright stock)

- Source folder: `stock/bg_loops/mixkit_*_loop.mp4`
- **Har episode ka UNIQUE background** — koi BG repeat nahi
- Treatment:
  - scale+crop to 1920×1080
  - `gblur=sigma=14:steps=2`
  - `eq=brightness=-0.16:contrast=1.12:saturation=0.62`
- Optional smoke: `stock/smoke.mp4` @ alpha ≈ 0.16
- Stage A builds a **12-second plated loop** (BG + UI, no spectrum yet)

## 4) Cover (left side)

| Item | Value |
|------|-------|
| Source | `covers/NN_*_1080.jpg` (1:1 square, story-unique) |
| Display size | **700 × 700** |
| Position | `x=70`, vertically centered `(1080-700)/2` |
| Shadow | soft black blur under cover (offset down-right) |
| Rule | Cover **must match that episode’s title/story** — no reuse |

## 5) Right text panel

- Dark gradient veil from x≈780 → right edge (helps white text read)
- Text center X: middle of right half ≈ `780 + (1920-780)/2` = **1350**
- All text **white** (unless noted), centered, with soft black ink shadow

### Text stack (top → bottom)

1. **Series eyebrow** — Oswald SemiBold 28 — white  
   Configurable label (default pipeline string was series label)
2. **Detective line** (optional) — Oswald SemiBold 24 — **gold** `#D4AF6E`  
   e.g. `HERCULE POIROT IN` / `MISS MARPLE IN`
3. **Title lines** — Anton Regular  
   - size **96** if longest line ≤ 18 chars, else **82**  
   - 1–3 ALL-CAPS lines from `title_lines`
4. **Gold rule** — 240px wide × 2px, centered under title
5. **Author brand** — Great Vibes 88 — white — `Agatha Christie`
6. **Footer sub** — Oswald SemiBold 22 — white — series footer line

## 6) Gold EQ bars (Retro Audio Spectrum)

**Locked look:** mirrored gold frequency bars under the text — NOT jagged white oscilloscope.

| Item | Value |
|------|-------|
| Color | `#D4AF6E` |
| Size | 560 × 42 top + 560 × 42 flipped bottom (vstack) |
| Position | overlay at **x=1040, y=960** |
| Filter | `showfreqs` bar mode, log amplitude, lin freq |
| Alpha | ≈ 0.95 |
| Input | mono split of atempo’d audio, volume boost ×10 for viz only |

## 7) Two-stage encode pipeline

### Stage A — plate loop (12s)
1. Build transparent UI PNG (`ui/NN_ui.png`) with cover + text
2. Composite Mixkit BG (+ smoke) + UI → `loops/NN_plate_12s.mp4`

### Stage B — full video
1. Loop plate for full duration
2. Audio `atempo=0.97`
3. Overlay live gold EQ bars
4. Output `full/NN_*.mp4` @ 1920×1080

## 8) Asset folders

```
agatha_cover_system/
  assets/                 ← THIS mechanism (read first)
  covers/                 ← 50× *_1080.jpg
  audio/                  ← episode mp3s
  series50_full/
    episodes.json         ← per-ep title/cover/bg map
    ui/ loops/ full/ frames/ logs/
stock/
  bg_loops/               ← unique Mixkit loops
  smoke.mp4
fonts/
  Anton-Regular.ttf
  Oswald-SemiBold.ttf
  GreatVibes-Regular.ttf
```

## 9) Delivery rules

- Upload finished videos into **ONE GoFile folder** (single link)
- Do not re-encode Ep01 if already approved/ok
- Fast batch: `ultrafast` + up to **3 workers** on this 4-core VM
- Duplicate detection: no two output files identical (hash check)

## 10) Machine config

See `style.json` in this folder — numbers locked for scripts.
See `layout_diagram.txt` for a quick ASCII map.
