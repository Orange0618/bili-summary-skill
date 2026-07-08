import argparse
import re


WINDOWS_INVALID = r'<>:"/\\|?*'


def safe_name(text: str, fallback: str = "bili-video", max_len: int = 48) -> str:
    text = "".join("_" if ch in WINDOWS_INVALID or ord(ch) < 32 else ch for ch in text)
    text = re.sub(r"\s+", " ", text).strip(" .-_")
    if not text:
        text = fallback
    if len(text) > max_len:
        text = text[:max_len].strip(" .-_")
    return text or fallback


def condense_title(title: str, video_id: str) -> str:
    candidate = title or video_id
    candidate = re.sub(r"【[^】]*】", " ", candidate)
    candidate = re.sub(r"（[^）]*）", " ", candidate)
    candidate = re.sub(r"\([^)]*\)", " ", candidate)
    candidate = re.sub(r"\s+", " ", candidate).strip()

    patterns = [
        r"(?i)\bp\d{1,3}\s+\d{1,3}[-_ ]+(.+)$",
        r"(?i)\bp\d{1,3}\s+(.+)$",
        r"(?i)\b\d{1,3}[-_ ]+(.+)$",
    ]
    for pattern in patterns:
        match = re.search(pattern, candidate)
        if match and match.group(1).strip():
            candidate = match.group(1).strip()
            break

    candidate = re.sub(r"(?i)^p\d{1,3}[-_ .]*", "", candidate)
    candidate = re.sub(r"^\d{1,3}[-_ .]+", "", candidate)
    candidate = re.sub(
        r"(?i)[-_ ]*(4k|1080p|720p|高清|超清|字幕|精校|重制版|完整版)+$",
        "",
        candidate,
    )
    candidate = candidate.strip(" .-_")
    return safe_name(candidate, fallback=safe_name(video_id, max_len=48), max_len=48)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--title", required=True)
    parser.add_argument("--video-id", required=True)
    args = parser.parse_args()
    print(condense_title(args.title, args.video_id))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
