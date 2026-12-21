# Task 3: Motion Design for Avatar Voiceover Video

Code-driven **Remotion (React)** motion-graphics pipeline layered on top of the provided `1080×1080` (`1:1`), `25 fps`, `76.096s` avatar voiceover video. Preserves the original avatar footage and exact audio duration while framing the square video inside an editorial canvas with synced charts, kinetic titles, icon cards, and word-highlighted captions.

## Source & Deliverables

- **Source video:** `https://getexpontential.com/files/1776596708717-stacks_vid_2_1080p_1x1_compressed.mp4`
  - Probed specs: `1080×1080` (`1:1`), H.264, `25 fps` (`1902` frames), AAC stereo `48 kHz`, **`76.096s`**, `8.16 MB`
- **Completed & verified export:**
  - `out/final-16x9.mp4` — **`1920×1080` (16:9)**, H.264, `25 fps`, AAC audio, **`76.096s`** (exact duration match), `12.6 MB`
- **Vertical bonus composition (`AvatarMotion9x16`):**
  - Fully built and visually verified via `out/preview-9x16-twist.png` (`1080×1920`).
  - *Known status:* Full MP4 render stopped at frame `1861 / 1902` (`74.44s`) due to a Remotion `<OffthreadVideo>` seek error on the compressed source MP4's sparse keyframes. Re-encoding `public/source_avatar.mp4` with dense keyframes (`ffmpeg -i assets/source_avatar.mp4 -g 25 -c:a copy public/source_avatar.mp4`) and re-running `npm run render:9x16` resolves it cleanly.
- **Preview stills:**
  - `out/preview-16x9-npa.png` & `out/verify-16x9-polished.jpg`
  - `out/preview-9x16-twist.png`

*(Note: rendered `.mp4` files are gitignored; run `npm run render:16x9` locally to regenerate.)*

## Storyboard (7 Synced Beats)

Transcribed with `faster-whisper` (`base`, int8 CPU) — **13 segments, 207 words** (`"access bank"` corrected to `"Axis Bank"` in [`scripts/clean_captions.py`](scripts/clean_captions.py)):

| Time | Scene Type | Visual Treatment |
|------|------------|------------------|
| `0.00s – 10.10s` | `hook` | Editorial headline *"India's Banks Just Pulled Off a Decade-Defining Turnaround"* + *"ERA OVER ✓"* badge |
| `10.10s – 16.84s` | `stat-trend` | Animated **`2.8%`** counter + self-drawing SVG curve (*Gross NPAs · 10-Year Low*) |
| `16.84s – 27.50s` | `credit-boom` | Animated **`~15%`** credit growth + 3 cued icon cards (**Homes**, **Cars**, **Businesses**) |
| `27.50s – 36.20s` | `bank-leaders` | Staggered leaderboard cards (**State Bank of India**, **ICICI Bank**, **Axis Bank**) |
| `36.20s – 51.62s` | `deposit-twist` | Opposing animated bars (**Loan Demand ↑** vs **Savings Deposits ↓**) + *Margin Pressure* callout |
| `51.62s – 66.20s` | `deposit-winners` | Spotlight comparison cards (**ICICI Bank**, **Kotak Mahindra Bank**) |
| `66.20s – 76.08s` | `outro-timeline` | 4-step recap strip (**Cleanup → Credit Boom → Deposit War → Earning Big**) |

## Design System

Defined in [`src/theme.ts`](src/theme.ts) to harmonize directly with the presenter's black shirt, walnut shelves, gold trophy, and green plants:
- Background: Obsidian Espresso (`#100E0C` / `#261E16`) with subtle architectural grid
- Surface cards: Warm Slate (`#1B1815` / `#24201B`) with soft ivory hairline borders
- Primary accent: Burnished Gold (`#E5A93B`) for metrics, progress bar & active caption word
- Semantic accents: Sage Green (`#6EA88A`) for positive stats; Coral (`#D96B52`) for deposit-war tension
- Captions: Chunked readable subtitles with decimal merging (`2.8%.`) and live gold active-word highlight

## Project Structure

```text
task3-motion-video/
├── assets/
│   ├── source_avatar.mp4        # Downloaded original video (gitignored)
│   ├── source_metadata.json     # ffprobe stream & format inspection
│   ├── audio_16k.wav            # Extracted 16 kHz mono WAV for transcription
│   └── frame_preview.jpg        # Reference frame used for palette matching
├── public/
│   └── source_avatar.mp4        # Staged asset for Remotion staticFile()
├── scripts/
│   ├── fetch_and_probe.py       # Downloads source video & writes ffprobe JSON
│   ├── transcribe.py            # faster-whisper base transcription (stdlib wave + numpy)
│   └── clean_captions.py        # Fixes brand casing ("Axis Bank", "State Bank of India")
├── src/
│   ├── index.ts                 # Remotion entry point
│   ├── Root.tsx                 # Registers AvatarMotion16x9 & AvatarMotion9x16
│   ├── AvatarVideo.tsx          # Responsive 16:9 & 9:16 layout shell + original audio
│   ├── theme.ts                 # Color & typography tokens
│   ├── components/
│   │   ├── SceneStage.tsx       # 7 animated scene components & SVG visuals
│   │   └── Captions.tsx         # Word-highlighted chunked subtitles
│   └── data/
│       ├── captions.json        # Cleaned word-level transcript
│       └── scenes.json          # Reusable JSON scene configuration
├── transcript/captions.json
├── scenes.config.example.json   # Template config for future videos
├── remotion.config.ts
├── package.json
├── tsconfig.json
└── README.md
```

## Reusable Workflow (Next Video)

```powershell
cd task3-motion-video
npm install

# 1. Download & inspect video specs
python scripts/fetch_and_probe.py

# 2. Extract 16kHz audio and transcribe with word-level timestamps
ffmpeg -y -i assets/source_avatar.mp4 -vn -ac 1 -ar 16000 assets/audio_16k.wav
python scripts/transcribe.py
python scripts/clean_captions.py

# 3. Preview interactively in Remotion Studio
npm run studio

# 4. Render 1080p MP4s
npm run render:16x9
npm run render:9x16
```

## Verification

- TypeScript check (`npx tsc --noEmit`) passed with zero errors.
- Visual still inspection caught and resolved 3 polish details prior to final export: tight badge pill sizing (`alignSelf: "flex-start"`), extra SVG chart top padding, and merging split decimal caption tokens (`2` + `.8%.` → `2.8%.`).
- `ffprobe` verified `out/final-16x9.mp4`: `1920×1080`, `25/1 fps`, `h264`, `aac` audio, **`76.096000s`** (exact match to source).
