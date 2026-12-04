# Kaam kaise karna hai (operator checklist)

## Har nayi episode ke liye inputs

1. **Audio** → `audio/NN_slug.mp3` (clear / rights-ok source)
2. **Cover** → `covers/NN_slug_1080.jpg` (1:1, us story se match)
3. **Background** → `episodes.json` mein unique `bg_video` (Mixkit loop, no repeat)
4. **Text** → `title_lines`, optional `detective`, series/footer labels

## Encode

```bash
# Fast mode (recommended on 4-core VM)
python3 agatha_cover_system/make_series50_full.py --only=2,3 --workers=3
# (script should use ultrafast when fast mode is enabled)
```

## Quality locks (mat todo)

- 1080p only
- atempo 0.97
- gold mirrored EQ bars (not white jagged line)
- cover left + white text right
- unique Mixkit BG per episode
- single GoFile folder for all outputs

## Reference implementation

`agatha_cover_system/make_series50_full.py` — Ep01 approved look.

## Config source of truth

`assets/style.json` + `assets/STYLE_MECHANISM.md`
