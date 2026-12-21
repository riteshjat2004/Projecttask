# Task 3: Motion Design for Avatar Voiceover Video

Code-driven **Remotion (React)** motion-graphics pipeline layered over the provided `1080×1080` (`1:1`), `25 fps`, `76.08s` avatar voiceover video—preserving the original audio and exact duration while exporting **both `16:9` (`1920×1080`) and `9:16` (`1080×1920`)** MP4s.

## Outputs
- `out/final-16x9.mp4` — Landscape 1080p (`1920×1080`, 25 fps, 76.08s, original AAC voiceover)
- `out/final-9x16.mp4` — Portrait 1080p (`1080×1920`, 25 fps, 76.08s, original AAC voiceover)
- `out/preview-16x9-npa.png` & `out/preview-9x16-twist.png` — Quick layout inspection stills

## Workflow (Reusable Template)
1. **Download & probe:** `python scripts/fetch_and_probe.py`
2. **Word-level transcription:** `python scripts/transcribe.py` (uses `faster-whisper` `base` int8 CPU + stdlib WAV reader)
3. **Clean transcript casing:** `python scripts/clean_captions.py` (fixes `"access bank"` → `"Axis Bank"`)
4. **Edit scenes:** [`src/data/scenes.json`](src/data/scenes.json) drives all 7 synced chapters (hook, 2.8% NPA trend chart, ~15% credit growth drivers, SBI/ICICI/Axis leaders, deposit war twist bars, ICICI/Kotak winners, closing timeline).
5. **Visual palette:** [`src/theme.ts`](src/theme.ts) matches the presenter's walnut shelves, gold trophy, and sage plants.
6. **Render:**
   ```powershell
   npm install
   npm run render:all
   ```
   Or preview interactively with `npm run studio`.
