#!/usr/bin/env python3
"""Install mark-bili-down runtime dependencies into a skill-local virtualenv."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import venv
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
VENV_DIR = SKILL_DIR / ".venv"


def step(message: str) -> None:
    print(f"[mark-bili-down] {message}", flush=True)


def venv_python() -> Path:
    if os.name == "nt":
        return VENV_DIR / "Scripts" / "python.exe"
    return VENV_DIR / "bin" / "python"


def run(cmd: list[str]) -> None:
    env = os.environ.copy()
    env.setdefault("PYTHONUTF8", "1")
    env.setdefault("PYTHONIOENCODING", "utf-8")
    subprocess.run(cmd, check=True, env=env)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Install mark-bili-down dependencies.")
    parser.add_argument(
        "--no-whisper",
        action="store_true",
        help="Install yt-dlp only. ASR fallback will be unavailable until Whisper is installed.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    if not VENV_DIR.exists():
        step(f"Creating local virtual environment at {VENV_DIR}")
        venv.EnvBuilder(with_pip=True).create(VENV_DIR)

    python = str(venv_python())
    step("Upgrading pip")
    run([python, "-m", "pip", "install", "--upgrade", "pip"])

    step("Installing yt-dlp and helper packages")
    run([python, "-m", "pip", "install", "yt-dlp", "ffmpeg-python"])

    if not args.no_whisper:
        step("Installing OpenAI Whisper and torch. This can take a while on first setup.")
        run([python, "-m", "pip", "install", "openai-whisper", "torch"])

    step("Checking ffmpeg")
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        step(f"ffmpeg found at {ffmpeg}")
    else:
        print(
            "[mark-bili-down] WARNING: ffmpeg was not found on PATH. "
            "Install ffmpeg before using ASR or audio extraction.",
            file=sys.stderr,
        )

    step("Done. Run scripts/mark_bili_down.py with a Bilibili URL.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
