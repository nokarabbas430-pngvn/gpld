# SS Listening-Card Video Mechanism (extracted)

Source: `nokarabbas430-pngvn/ss` · branch `cursor/english-unabridged-audio-analysis-cbf6`  
Agent: https://cursor.com/agents/bc-e59b500e-d580-50a7-9c2b-8904271fcbf6  
Projects: `listening-card/` · `social-ops/`

This is the **exact production method** that agent used for Agatha Christie listening-card videos (English / German / Spanish).

---

## Locked product look (README + SPANISH_BG_RULES)

| Rule | Value |
|------|-------|
| Canvas | **1920×1080** |
| Audio speed | **`atempo=0.96`** (pitch kept) |
| Cover | Unique **1:1** title cover, left/centered on plate |
| Background | Unique **non-copyright stock ambient** per episode |
| Dust | B&W **light mud/dust** PNG @ **~0.55** opacity (NOT black smoke) |
| Waveform | **NONE** in final locked style (Spanish final / default for new work) |
| Intro/outro | None |
| Forbidden BGs | cover-zoom, green/matrix “story” clips, black smoke |

Canonical rule file: `listening-card/SPANISH_BG_RULES.txt`  
Canonical README: `listening-card/README.md`

---

## Tools

- **ffmpeg / ffprobe** — encode, remux, stills
- **Python 3 + Pillow** — overlay PNG generation (`build_*_overlays.py`)
- **bash + xargs -P** — parallel encode workers (default 2)
- **GoFile API** — upload finished MP4s into **one folder** (`upload_*_one_folder.py`)
- Fonts: `BebasNeue-Regular.ttf`, `GreatVibes-Regular.ttf`, `Montserrat-Bold.ttf`

---

## Pipeline stages (full English encode)

Reference script: `listening-card/scripts/encode_all_fulls_0p96.sh`

### Stage 0 — Overlay art (once per episode)

Script: `scripts/build_all_overlays.py` (also `build_christie_overlays_01_05.py`, language variants)

1. Load 1:1 story cover art (`assets/ep/NN-cover.jpg`)
2. Dim overlay on cover
3. Draw **BBC letter blocks** (Montserrat on white rounded squares) at top of cover
4. Draw **“Agatha Christie”** in Great Vibes (script)
5. Draw **title lines** in Bebas Neue with metallic stroke treatment
6. Bottom strip / footer on cover
7. Place cover square on transparent **1920×1080** canvas  
   - Cover size **SQ=780**, **SQ_X=72**, vertically centered  
8. Save `assets/ep/NN-overlay.png`

### Stage 1 — Audio mix

```text
ffmpeg -i DRAMA.mp3 -stream_loop -1 -i mystery_bed.m4a
  [0:a]atempo=0.96,volume=1.0[drama];
  [1:a]volume=0.16[bed];
  [drama][bed]amix=inputs=2:duration=first:normalize=0[a]
→ AAC 160k / 44100 Hz mixed track
```

### Stage 2 — 12s visual plate (bitrate-capped)

Inputs: looping BG · mud PNG · overlay PNG · (legacy) waveform mov

```text
[0:v] scale+crop 1920x1080, fps=24,
      eq=brightness=-0.06:contrast=1.08:saturation=1.05 [bg]
[1:v] rgba, aa≈0.45–0.55 mud overlay [mudded]
[2:v] overlay UI [comp]
# FINAL locked style: NO waveform step
# Legacy English script also did:
#   waveform scale 1920x150 → overlay bottom center H-h-55
libx264 ultrafast · ~1200–1500k · 12s · no audio
→ _plate_NN.mp4
```

**Final Spanish replate** (`replate_spanish_stock_mud.sh`) uses mud **aa=0.55**, unique stock BG, **no waveform** — this is the standing visual chain.

### Stage 3 — Remux full length

```text
ffmpeg -stream_loop -1 -i plate.mp4 -i mixed.m4a
  -c:v copy -c:a copy -t DUR -shortest
→ NN-slug-FULL-0p96.mp4
```

Then grab a still at ~8s.

### Stage 4 — Delivery

`upload_*_one_folder.py` → all MP4s into **one GoFile folder**, single share link.

---

## Background rules (detail)

1. Every episode **different** BG  
2. Stock ambient only (mystery smoke, gold particles, nebula, purple smoke…)  
3. Mud/dust `stock/fx/light_mud_splatter.png` @ ~0.55  
4. No waveform in final style  
5. Unique cover overlay per episode  

---

## Parallelism & performance trick

- Workers via `xargs -P ${WORKERS:-2}`
- Long videos avoid hour-long H.264: encode **12s plate once**, then **`-c:v copy` loop** with pre-mixed audio (seconds, not minutes of re-encode)

---

## Already delivered (ss README — do not redo)

- English 54: https://gofile.io/d/p5ifvjER  
- German remaining 26: https://gofile.io/d/evFSeQfE  
- Spanish 29: https://gofile.io/d/prVyMieM  

---

## Inputs required to run here

| Input | Path / note |
|-------|-------------|
| Covers 1:1 | GoFile https://gofile.io/d/42V3qAVE → staged in `covers_1080/` |
| Overlays | Built into `overlays/` |
| Unique BGs | Mixkit/stock loops (must be unique per ep) |
| Mud PNG | `fx/light_mud_splatter.png` (may need restore from full ss assets) |
| Mystery bed | `stock/audio/mystery_bed.m4a` |
| Episode audio | **required** — Ep 02–50 missing in this workspace blocks full encodes |

---

## Relation to gpld “gold EQ” style

This SS mechanism is **different** from `agatha_cover_system/assets/STYLE_MECHANISM.md` (gold mirrored EQ @ 0.97).  
SS = **0.96 · mud dust · no EQ bars · listening-card overlay**.
