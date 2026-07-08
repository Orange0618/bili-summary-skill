import argparse
import json
import sys
from pathlib import Path


def fmt_time(seconds: float) -> str:
    seconds = max(0, int(seconds))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def write_srt(segments: list[dict], path: Path) -> None:
    def srt_time(value: float) -> str:
        ms_total = max(0, int(value * 1000))
        h, rem = divmod(ms_total, 3600_000)
        m, rem = divmod(rem, 60_000)
        s, ms = divmod(rem, 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

    blocks = []
    for index, segment in enumerate(segments, start=1):
        text = str(segment.get("text", "")).strip()
        if not text:
            continue
        blocks.append(
            f"{index}\n{srt_time(segment.get('start', 0))} --> {srt_time(segment.get('end', 0))}\n{text}"
        )
    path.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--model", default="small")
    parser.add_argument("--language", default="zh")
    args = parser.parse_args()

    try:
        import whisper
    except ModuleNotFoundError:
        print(
            "Missing Python package 'openai-whisper'. Run scripts/install-deps.ps1 first.",
            file=sys.stderr,
        )
        return 2

    src = Path(args.input)
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    language = None if args.language.lower() in {"auto", "detect"} else args.language
    model = whisper.load_model(args.model)
    result = model.transcribe(str(src), language=language, fp16=False, verbose=False)

    segments = result.get("segments", [])
    transcript_lines = []
    for segment in segments:
        text = str(segment.get("text", "")).strip()
        if text:
            transcript_lines.append(f"[{fmt_time(segment.get('start', 0))}] {text}")

    transcript = "\n".join(transcript_lines).strip()
    if not transcript:
        transcript = str(result.get("text", "")).strip()

    (out_dir / "transcript.txt").write_text(transcript + "\n", encoding="utf-8")
    (out_dir / "transcript_raw.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    write_srt(segments, out_dir / "transcript.srt")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

