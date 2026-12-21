# Task 3: Motion Design for Avatar Voiceover Video

Code-driven motion graphics pipeline using **Remotion** (React) + **FFmpeg** that layers synced titles, key callouts, icons, charts, captions, and transitions on top of the provided square (`1x1`) 1080p avatar video while preserving the exact original voiceover and duration.

## Source Video
- URL: `https://getexpontential.com/files/1776596708717-stacks_vid_2_1080p_1x1_compressed.mp4`
- Output targets: `out/final-16x9.mp4` (1920×1080) and `out/final-9x16.mp4` (1080×1920)

## Planned Pipeline
1. `scripts/fetch_and_probe.py` — Downloads the source video into `assets/source_avatar.mp4` and prints exact duration, FPS, resolution, and audio stream specs via `ffprobe`.
2. Transcribe voiceover to word-level timestamps in `transcript/captions.json`.
3. Author scene timings & visual cues in `scenes.config.json` (templated so future videos only swap JSON + video).
4. Render `16:9` and `9:16` 1080p compositions with Remotion keeping the original audio untouched.

## Design System
- Palette & typography defined in one theme token file so captions, badges, lower-thirds, and charts stay visually consistent.
- Because the source avatar is `1:1` square, both layouts frame it inside a designed editorial card/split layout rather than cropping or stretching.
