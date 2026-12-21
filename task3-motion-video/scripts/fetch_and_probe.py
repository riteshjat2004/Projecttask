"""Download the provided Task 3 avatar video and inspect its stream metadata."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
ASSET_DIR = BASE_DIR / "assets"
TARGET_VIDEO = ASSET_DIR / "source_avatar.mp4"
DEFAULT_URL = "https://getexpontential.com/files/1776596708717-stacks_vid_2_1080p_1x1_compressed.mp4"


def download_video(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {url} -> {dest}")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as resp, dest.open("wb") as out:
        shutil.copyfileobj(resp, out)
    size_mb = dest.stat().st_size / (1024 * 1024)
    print(f"Saved {size_mb:.2f} MB")


def probe_video(path: Path) -> dict:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return {"warning": "ffprobe not found on PATH; install full ffmpeg build to probe metadata"}
    cmd = [
        ffprobe,
        "-v",
        "quiet",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def main() -> int:
    url = os.getenv("TASK3_VIDEO_URL", DEFAULT_URL)
    if not TARGET_VIDEO.exists():
        download_video(url, TARGET_VIDEO)
    else:
        print(f"Source video already present: {TARGET_VIDEO}")

    meta = probe_video(TARGET_VIDEO)
    out_meta = ASSET_DIR / "source_metadata.json"
    out_meta.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Metadata written to {out_meta}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
