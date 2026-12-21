"""Fix Whisper brand-name casing in captions.json and sync into src/data/captions.json."""

from __future__ import annotations

import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SRC = BASE_DIR / "transcript" / "captions.json"
DST = BASE_DIR / "src" / "data" / "captions.json"


def fix_text(text: str) -> str:
    return (
        text.replace("access bank", "Axis Bank")
        .replace("Access Bank", "Axis Bank")
        .replace("state bank of India", "State Bank of India")
    )


def main() -> None:
    data = json.loads(SRC.read_text(encoding="utf-8"))
    for seg in data.get("segments", []):
        seg["text"] = fix_text(seg["text"])
        words = seg.get("words", [])
        for i, w in enumerate(words):
            if w["word"].lower() == "access" and i + 1 < len(words) and words[i + 1]["word"].lower() == "bank":
                w["word"] = "Axis"
                words[i + 1]["word"] = "Bank"
            if w["word"].lower() == "state" and i + 1 < len(words) and words[i + 1]["word"].lower() == "bank":
                w["word"] = "State"
                words[i + 1]["word"] = "Bank"
    # Fix top-level flat words array too
    flat = data.get("words", [])
    for i, w in enumerate(flat):
        if w["word"].lower() == "access" and i + 1 < len(flat) and flat[i + 1]["word"].lower() == "bank":
            w["word"] = "Axis"
            flat[i + 1]["word"] = "Bank"
        if w["word"].lower() == "state" and i + 1 < len(flat) and flat[i + 1]["word"].lower() == "bank":
            w["word"] = "State"
            flat[i + 1]["word"] = "Bank"

    out_txt = json.dumps(data, indent=2, ensure_ascii=False)
    SRC.write_text(out_txt, encoding="utf-8")
    DST.parent.mkdir(parents=True, exist_ok=True)
    DST.write_text(out_txt, encoding="utf-8")
    print("Captions cleaned and staged to", DST)


if __name__ == "__main__":
    main()
