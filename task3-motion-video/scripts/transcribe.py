"""Transcribe source avatar audio into segment + word-level timestamps using faster-whisper."""

from __future__ import annotations

import json
import wave
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel

BASE_DIR = Path(__file__).resolve().parent.parent
AUDIO_PATH = BASE_DIR / "assets" / "audio_16k.wav"
OUT_JSON = BASE_DIR / "transcript" / "captions.json"


def load_wav_16k_mono(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        pcm = wf.readframes(wf.getnframes())
    return np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0


def main() -> int:
    if not AUDIO_PATH.exists():
        raise FileNotFoundError(f"Missing audio file: {AUDIO_PATH}")
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)

    audio_np = load_wav_16k_mono(AUDIO_PATH)
    print(f"Loaded WAV: {len(audio_np)/16000:.2f}s. Loading Whisper model (base, int8 CPU)...", flush=True)
    model = WhisperModel("base", device="cpu", compute_type="int8")
    segments_gen, info = model.transcribe(
        audio_np,
        word_timestamps=True,
        vad_filter=True,
        beam_size=5,
    )

    segments: list[dict] = []
    words_all: list[dict] = []
    for idx, seg in enumerate(segments_gen):
        seg_words = []
        for w in seg.words or []:
            item = {
                "word": w.word.strip(),
                "start": round(w.start, 2),
                "end": round(w.end, 2),
            }
            seg_words.append(item)
            words_all.append(item)
        segments.append(
            {
                "id": idx,
                "start": round(seg.start, 2),
                "end": round(seg.end, 2),
                "text": seg.text.strip(),
                "words": seg_words,
            }
        )

    payload = {
        "language": info.language,
        "duration": round(info.duration, 2),
        "segments": segments,
        "words": words_all,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {len(segments)} segments and {len(words_all)} words to {OUT_JSON}")
    print("\n--- FULL TRANSCRIPT ---")
    for s in segments:
        print(f"[{s['start']:5.2f}s - {s['end']:5.2f}s] {s['text']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
