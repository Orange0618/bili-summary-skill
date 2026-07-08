import argparse
import json
import re
from pathlib import Path


TAG_RE = re.compile(r"<[^>]+>|\{\\.*?\}")
TIME_RE = re.compile(
    r"(?P<h>\d{1,2}):(?P<m>\d{2}):(?P<s>\d{2})(?:[,.](?P<ms>\d{1,3}))?"
)


def clean_text(text: str) -> str:
    text = text.replace("\\N", " ").replace("\\n", " ")
    text = TAG_RE.sub("", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def fmt_time(seconds: float) -> str:
    seconds = max(0, int(seconds))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def time_to_seconds(text: str) -> float:
    match = TIME_RE.search(text)
    if not match:
        return 0.0
    h = int(match.group("h"))
    m = int(match.group("m"))
    s = int(match.group("s"))
    ms = match.group("ms") or "0"
    return h * 3600 + m * 60 + s + int(ms.ljust(3, "0")) / 1000


def parse_srt_or_vtt(content: str) -> list[tuple[float, str]]:
    content = content.replace("\r\n", "\n").replace("\r", "\n")
    blocks = re.split(r"\n\s*\n", content)
    segments: list[tuple[float, str]] = []

    for block in blocks:
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if not lines:
            continue
        time_index = next((i for i, line in enumerate(lines) if "-->" in line), None)
        if time_index is None:
            continue
        start = time_to_seconds(lines[time_index])
        text = clean_text(" ".join(lines[time_index + 1 :]))
        if text:
            segments.append((start, text))
    return segments


def parse_ass(content: str) -> list[tuple[float, str]]:
    segments: list[tuple[float, str]] = []
    for line in content.splitlines():
        if not line.startswith("Dialogue:"):
            continue
        payload = line.split(":", 1)[1].strip()
        parts = payload.split(",", 9)
        if len(parts) < 10:
            continue
        start = time_to_seconds(parts[1])
        text = clean_text(parts[9])
        if text:
            segments.append((start, text))
    return segments


def parse_json_subtitle(content: str) -> list[tuple[float, str]]:
    data = json.loads(content)
    segments: list[tuple[float, str]] = []

    bodies = None
    if isinstance(data, dict):
        if isinstance(data.get("body"), list):
            bodies = data["body"]
        elif isinstance(data.get("events"), list):
            for event in data["events"]:
                start = float(event.get("tStartMs", 0)) / 1000
                text = "".join(seg.get("utf8", "") for seg in event.get("segs", []))
                text = clean_text(text)
                if text:
                    segments.append((start, text))
            return segments
    elif isinstance(data, list):
        bodies = data

    if bodies:
        for item in bodies:
            if not isinstance(item, dict):
                continue
            start = float(item.get("from", item.get("start", item.get("tStartMs", 0))))
            if start > 100000:
                start = start / 1000
            text = item.get("content") or item.get("text") or item.get("utf8") or ""
            text = clean_text(str(text))
            if text:
                segments.append((start, text))
    return segments


def parse_subtitle(path: Path) -> list[tuple[float, str]]:
    content = path.read_text(encoding="utf-8-sig", errors="ignore")
    suffix = path.suffix.lower()
    if suffix in {".srt", ".vtt"}:
        return parse_srt_or_vtt(content)
    if suffix == ".ass":
        return parse_ass(content)
    if suffix in {".json", ".json3"}:
        return parse_json_subtitle(content)
    return []


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    src = Path(args.input)
    dst = Path(args.output)
    segments = parse_subtitle(src)
    if not segments:
        raw = src.read_text(encoding="utf-8-sig", errors="ignore")
        text = clean_text(raw)
        if not text:
            raise SystemExit("No subtitle text found.")
        dst.write_text(text + "\n", encoding="utf-8")
        return 0

    lines = [f"[{fmt_time(start)}] {text}" for start, text in segments]
    dst.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

