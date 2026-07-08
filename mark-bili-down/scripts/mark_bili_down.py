#!/usr/bin/env python3
"""Cross-platform Bilibili-to-Markdown preparation workflow."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Iterable

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
DEFAULT_OUTPUT_ROOT = Path.cwd() / "Notes" / "VideoSummaries"

sys.path.insert(0, str(SCRIPT_DIR))
from title_to_filename import condense_title, safe_name  # noqa: E402


def step(message: str) -> None:
    print(f"[mark-bili-down] {message}", flush=True)


def warn(message: str) -> None:
    print(f"[mark-bili-down] WARNING: {message}", file=sys.stderr, flush=True)


def venv_python() -> Path | None:
    if os.name == "nt":
        candidate = SKILL_DIR / ".venv" / "Scripts" / "python.exe"
    else:
        candidate = SKILL_DIR / ".venv" / "bin" / "python"
    return candidate if candidate.exists() else None


def runtime_python() -> str:
    return str(venv_python() or Path(sys.executable))


def run(
    cmd: list[str],
    *,
    capture: bool = False,
    check: bool = True,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    merged_env = os.environ.copy()
    merged_env.setdefault("PYTHONUTF8", "1")
    merged_env.setdefault("PYTHONIOENCODING", "utf-8")
    if env:
        merged_env.update(env)

    result = subprocess.run(
        cmd,
        text=True,
        encoding="utf-8",
        errors="replace",
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.PIPE if capture else None,
        env=merged_env,
    )
    if check and result.returncode != 0:
        stderr = (result.stderr or "").strip()
        raise RuntimeError(
            f"Command failed with exit code {result.returncode}: {' '.join(cmd)}"
            + (f"\n{stderr}" if stderr else "")
        )
    return result


def module_available(python: str, module: str) -> bool:
    result = run([python, "-c", f"import {module}"], capture=True, check=False)
    return result.returncode == 0


def yt_dlp_base_cmd() -> list[str]:
    python = runtime_python()
    if module_available(python, "yt_dlp"):
        return [python, "-m", "yt_dlp"]

    exe = shutil.which("yt-dlp")
    if exe:
        return [exe]

    raise RuntimeError(
        "yt-dlp is missing. Run scripts/install_deps.py first, or install yt-dlp on PATH."
    )


def invoke_yt_dlp(args: Iterable[str], *, capture: bool = False, check: bool = True):
    return run(yt_dlp_base_cmd() + list(args), capture=capture, check=check)


def cookie_args(use_browser_cookies: bool, browser: str) -> list[str]:
    return ["--cookies-from-browser", browser] if use_browser_cookies else []


def read_metadata(url: str, cookies: list[str]) -> tuple[str, str]:
    result = invoke_yt_dlp(
        ["--print", "%(id)s\t%(title)s", "--skip-download", *cookies, url],
        capture=True,
    )
    line = next((item for item in result.stdout.splitlines() if item.strip()), "")
    if not line:
        raise RuntimeError(f"Failed to read video metadata from URL: {url}")
    parts = line.split("\t", 1)
    video_id = parts[0].strip() or "unknown"
    title = parts[1].strip() if len(parts) > 1 else video_id
    return video_id, title


def subtitle_priority(path: Path) -> tuple[int, int]:
    name = path.name.lower()
    if any(tag in name for tag in ("zh", "chs", "chi", "cn", "hans", "中文")):
        lang_rank = 0
    elif "en" in name:
        lang_rank = 1
    else:
        lang_rank = 2
    return (lang_rank, path.stat().st_size)


def find_subtitle(subtitle_dir: Path) -> Path | None:
    extensions = {".srt", ".vtt", ".ass", ".json", ".json3"}
    files = [
        path
        for path in subtitle_dir.rglob("*")
        if path.is_file()
        and path.suffix.lower() in extensions
        and "danmaku" not in path.name.lower()
    ]
    return sorted(files, key=subtitle_priority)[0] if files else None


def normalize_subtitle(subtitle_path: Path, transcript_path: Path) -> None:
    run(
        [
            str(Path(sys.executable)),
            str(SCRIPT_DIR / "subtitle_to_text.py"),
            "--input",
            str(subtitle_path),
            "--output",
            str(transcript_path),
        ]
    )


def find_audio(media_dir: Path) -> Path | None:
    extensions = {".mp3", ".m4a", ".wav", ".webm", ".aac", ".opus"}
    files = [
        path
        for path in media_dir.rglob("*")
        if path.is_file() and path.suffix.lower() in extensions
    ]
    return max(files, key=lambda path: path.stat().st_mtime) if files else None


def transcribe_audio(audio_path: Path, work_dir: Path, model: str, language: str) -> None:
    if not module_available(runtime_python(), "whisper"):
        raise RuntimeError(
            "openai-whisper is missing. Run scripts/install_deps.py first, "
            "or install openai-whisper and torch in the active Python environment."
        )
    run(
        [
            runtime_python(),
            str(SCRIPT_DIR / "transcribe_with_whisper.py"),
            "--input",
            str(audio_path),
            "--output-dir",
            str(work_dir),
            "--model",
            model,
            "--language",
            language,
        ]
    )


def write_summary_input(
    path: Path,
    *,
    title: str,
    note_title: str,
    video_id: str,
    url: str,
    source_mode: str,
    transcript_path: Path,
    note_file: str,
    note_path: Path,
) -> None:
    content = "\n".join(
        [
            "# Bilibili Video Study Note Input",
            "",
            f"Title: {title}",
            f"Condensed title: {note_title}",
            f"Video ID: {video_id}",
            f"URL: {url}",
            f"Transcript source: {source_mode}",
            f"Transcript path: {transcript_path}",
            f"Final note file: {note_file}",
            f"Final note path: {note_path}",
            "",
            "## Suggested study-note task",
            "",
            "Use transcript.txt as the primary source. Create a polished Markdown learning document named "
            f"{note_file}. Prefer a study-note style for a learner who wants concepts, reasoning, key terms, "
            "review tasks, and optional connections to their current project when project context is available.",
            "",
            "Recommended document sections:",
            "",
            "1. Learning goals",
            "2. Knowledge thread",
            "3. Core concepts",
            "4. Formulas, diagrams, curves, or procedures",
            "5. Applications and examples",
            "6. Relationship to the learner's project or course context",
            "7. Review tasks",
            "8. Common mistakes",
            "9. Keywords",
            "",
            "Cleanup rule: after the final Markdown note is created and checked, run "
            "scripts/cleanup_output.py for this output directory with --keep-file so only the note remains.",
            "Final response rule: return only a Markdown link to the final note unless the user asks otherwise.",
            "",
            "## Transcript",
            "",
            "See transcript.txt in the same directory.",
            "",
        ]
    )
    path.write_text(content, encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Prepare Bilibili subtitles or ASR transcript for a Markdown study note."
    )
    parser.add_argument("--url", required=True, help="Bilibili URL, BV/av URL, or supported yt-dlp URL.")
    parser.add_argument(
        "--out-dir",
        default=str(DEFAULT_OUTPUT_ROOT),
        help="Output root directory. Defaults to Notes/VideoSummaries under the current directory.",
    )
    parser.add_argument(
        "--model",
        default="small",
        choices=["tiny", "base", "small", "medium", "large"],
        help="Whisper model used when ASR is needed.",
    )
    parser.add_argument("--language", default="zh", help="Whisper language hint, e.g. zh, en, ja.")
    parser.add_argument("--force-asr", action="store_true", help="Skip subtitles and force Whisper ASR.")
    parser.add_argument("--keep-media", action="store_true", help="Keep downloaded audio files.")
    parser.add_argument(
        "--use-browser-cookies",
        action="store_true",
        help="Pass browser cookies to yt-dlp. Useful when Bilibili hides subtitles anonymously.",
    )
    parser.add_argument(
        "--browser",
        default="chrome",
        choices=["chrome", "edge", "firefox", "brave", "chromium", "safari"],
        help="Browser name for yt-dlp --cookies-from-browser.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    cookies = cookie_args(args.use_browser_cookies, args.browser)

    out_root = Path(args.out_dir).expanduser().resolve()
    out_root.mkdir(parents=True, exist_ok=True)

    step("Reading video metadata")
    video_id, title = read_metadata(args.url, cookies)
    note_title = condense_title(title, video_id)
    note_file = f"{note_title}.md"

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    work_dir = out_root / f"{stamp}_{safe_name(video_id, max_len=80)}"
    subtitle_dir = work_dir / "subtitles"
    media_dir = work_dir / "media"
    subtitle_dir.mkdir(parents=True, exist_ok=True)
    media_dir.mkdir(parents=True, exist_ok=True)

    transcript_path = work_dir / "transcript.txt"
    summary_input_path = work_dir / "summary-input.md"
    manifest_path = work_dir / "manifest.json"
    note_path = work_dir / note_file

    source_mode = ""
    subtitle_path: Path | None = None
    audio_path: Path | None = None

    if not args.force_asr:
        step("Trying subtitle extraction first")
        template = str(subtitle_dir / "%(title).150B.%(id)s.%(ext)s")
        subtitle_args = [
            "--skip-download",
            "--write-subs",
            "--write-auto-subs",
            "--sub-langs",
            "all",
            "--convert-subs",
            "srt",
            "-o",
            template,
            *cookies,
            args.url,
        ]
        result = invoke_yt_dlp(subtitle_args, capture=True, check=False)
        if result.returncode != 0:
            warn((result.stderr or "Subtitle extraction failed.").strip())

        subtitle_path = find_subtitle(subtitle_dir)
        if subtitle_path:
            step("Normalizing subtitle transcript")
            normalize_subtitle(subtitle_path, transcript_path)
            source_mode = "subtitle"

    if not transcript_path.exists():
        step("No usable subtitle found; downloading audio for Whisper ASR")
        audio_template = str(media_dir / "%(title).150B.%(id)s.%(ext)s")
        invoke_yt_dlp(
            [
                "-f",
                "bestaudio/best",
                "-x",
                "--audio-format",
                "mp3",
                "-o",
                audio_template,
                *cookies,
                args.url,
            ]
        )
        audio_path = find_audio(media_dir)
        if not audio_path:
            raise RuntimeError(f"Audio download failed; no audio file found in {media_dir}")

        step(f"Transcribing audio with Whisper model '{args.model}'")
        transcribe_audio(audio_path, work_dir, args.model, args.language)
        source_mode = "asr"

    if audio_path and not args.keep_media and audio_path.exists():
        step("Removing downloaded audio. Use --keep-media to preserve media files.")
        audio_path.unlink()

    write_summary_input(
        summary_input_path,
        title=title,
        note_title=note_title,
        video_id=video_id,
        url=args.url,
        source_mode=source_mode,
        transcript_path=transcript_path,
        note_file=note_file,
        note_path=note_path,
    )

    manifest = {
        "url": args.url,
        "title": title,
        "condensed_title": note_title,
        "video_id": video_id,
        "source_mode": source_mode,
        "transcript_path": str(transcript_path),
        "summary_input_path": str(summary_input_path),
        "note_file": note_file,
        "note_path": str(note_path),
        "subtitle_path": str(subtitle_path) if subtitle_path else None,
        "audio_path": str(audio_path) if args.keep_media and audio_path else None,
        "work_dir": str(work_dir),
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    print()
    step("Done")
    print(f"WORK_DIR={work_dir}")
    print(f"TRANSCRIPT={transcript_path}")
    print(f"SUMMARY_INPUT={summary_input_path}")
    print(f"MANIFEST={manifest_path}")
    print(f"NOTE_FILE={note_file}")
    print(f"NOTE_PATH={note_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
