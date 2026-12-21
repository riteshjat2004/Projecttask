"""Environment & workspace readiness checker for the 5-task interview repo."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TASK_DIRS = [
    "task1-support-agent",
    "task2-stock-news",
    "task3-motion-video",
    "task4-hiring-page",
    "task5-news-rag",
]


def load_dotenv_simple(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        values[k.strip()] = v.strip()
    return values


def main() -> int:
    print(f"Workspace root: {ROOT}")
    print("\n[Runtimes]")
    for tool in ["python", "pip", "node", "npm", "ffmpeg", "ffprobe", "git"]:
        found = shutil.which(tool)
        status = found if found else "MISSING"
        print(f"  - {tool:8s}: {status}")

    print("\n[Task Directories]")
    all_present = True
    for name in TASK_DIRS:
        exists = (ROOT / name).is_dir()
        if not exists:
            all_present = False
        print(f"  - {name:22s}: {'OK' if exists else 'MISSING'}")

    print("\n[Configuration]")
    env_example = ROOT / ".env.example"
    env_file = ROOT / ".env"
    print(f"  - .env.example : {'OK' if env_example.exists() else 'MISSING'}")
    print(f"  - .env         : {'OK' if env_file.exists() else 'NOT CREATED (using defaults)'}")

    env_vars = {**load_dotenv_simple(env_file), **os.environ}
    provider = env_vars.get("LLM_PROVIDER", "mock")
    has_gemini = bool(env_vars.get("GEMINI_API_KEY"))
    has_openai = bool(env_vars.get("OPENAI_API_KEY"))
    print(f"  - LLM_PROVIDER : {provider}")
    print(f"  - GEMINI key   : {'SET' if has_gemini else 'not set'}")
    print(f"  - OPENAI key   : {'SET' if has_openai else 'not set'}")

    print(f"\nPython version: {sys.version.split()[0]}")
    return 0 if all_present else 1


if __name__ == "__main__":
    raise SystemExit(main())
