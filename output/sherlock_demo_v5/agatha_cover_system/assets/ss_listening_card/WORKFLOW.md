# Run order (SS listening-card)

1. Stage covers → `covers_1080/*_1080.jpg` (from GoFile `42V3qAVE` or local)
2. Build overlays → `overlays/NN-overlay.png` (`scripts/build_overlays_from_covers.py`)
3. Ensure unique BGs + mud PNG + mystery bed audio
4. Ensure episode MP3s present
5. Encode with 12s plate + remux @ `atempo=0.96` (see `SS_LISTENING_CARD_MECHANISM.md`)
6. Upload all MP4s to **one** GoFile folder
