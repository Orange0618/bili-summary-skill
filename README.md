# mark-bili-down

`mark-bili-down` is a general Agent Skill for turning Bilibili/B站 course videos into readable Markdown study notes.

It tries subtitles first, ignores danmaku, and falls back to local Whisper ASR when no usable subtitles are available. It is designed for Codex, Claude Code, OpenCode, and other tools that support the Agent Skills `SKILL.md` convention.

## Why

过去很多人的自学方式，是在 B 站反复观看优质网课，再手动整理笔记。到了 AI 时代，这些公开的优质课程资源可以进一步沉淀为结构化 Markdown 学习文档：既方便直接阅读、复习和归档，也更适合继续交给大模型辅助提问、梳理知识体系、生成练习题，或结合自己的项目进行理解。

`mark-bili-down` 就是为这个学习流程准备的：把视频内容转成可长期保存、可检索、可继续被 AI 加工的学习资料。

## Features

- Agent Skill format: `mark-bili-down/SKILL.md`
- Works on macOS, Linux, and Windows
- Subtitle-first extraction with ASR fallback
- Bilibili danmaku filtering
- Condensed-title Markdown filename generation
- Cross-platform Python CLI scripts
- Cleanup script that keeps only the final note

## Repository Layout

```text
mark-bili-down/
├── SKILL.md
├── requirements.txt
├── evals/
│   └── evals.json
└── scripts/
    ├── mark_bili_down.py
    ├── install_deps.py
    ├── cleanup_output.py
    ├── subtitle_to_text.py
    ├── title_to_filename.py
    └── transcribe_with_whisper.py
```

## Install The Skill

Clone the repository:

```bash
git clone https://github.com/Orange0618/mark-bili-down.git
```

Copy the `mark-bili-down/` skill folder into the skill directory used by your agent.

Common locations:

| Agent/tool | User-level skill location |
| --- | --- |
| Claude Code | `~/.claude/skills/mark-bili-down` |
| OpenCode | `~/.config/opencode/skills/mark-bili-down` |
| OpenCode project-local | `<project>/.opencode/skills/mark-bili-down` |
| Codex | `~/.codex/skills/mark-bili-down` |
| Generic Agent Skills | `~/.agents/skills/mark-bili-down` |

macOS/Linux example:

```bash
mkdir -p ~/.agents/skills
cp -R mark-bili-down/mark-bili-down ~/.agents/skills/mark-bili-down
```

Windows PowerShell example:

```powershell
New-Item -ItemType Directory -Force "$env:USERPROFILE\.agents\skills" | Out-Null
Copy-Item -Recurse -Force .\mark-bili-down\mark-bili-down "$env:USERPROFILE\.agents\skills\mark-bili-down"
```

## Install Runtime Dependencies

`mark-bili-down` needs Python and ffmpeg. The helper installer creates a skill-local `.venv` and installs `yt-dlp`, `openai-whisper`, and `torch`.

macOS/Linux:

```bash
python3 ~/.agents/skills/mark-bili-down/scripts/install_deps.py
```

Windows PowerShell:

```powershell
py -3 "$env:USERPROFILE\.agents\skills\mark-bili-down\scripts\install_deps.py"
```

Install ffmpeg if it is not already on `PATH`:

```bash
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt install ffmpeg

# Windows
winget install Gyan.FFmpeg
```

## Use As A Skill

Ask your agent to use `mark-bili-down` with a Bilibili URL:

```text
Use mark-bili-down to summarize this Bilibili course video into a Markdown study note:
https://www.bilibili.com/video/BVxxxxxx?p=1
```

The agent should:

1. Run `scripts/mark_bili_down.py`.
2. Read `transcript.txt`, `summary-input.md`, and `manifest.json`.
3. Create the final Markdown note at `NOTE_PATH`.
4. Run `scripts/cleanup_output.py` to keep only the final note.
5. Return the final `.md` file link.

## CLI Usage

You can also run the preparation workflow manually.

```bash
python ~/.agents/skills/mark-bili-down/scripts/mark_bili_down.py --url "https://www.bilibili.com/video/BVxxxxxx?p=1"
```

For videos where subtitles are only available while logged in:

```bash
python ~/.agents/skills/mark-bili-down/scripts/mark_bili_down.py \
  --url "https://www.bilibili.com/video/BVxxxxxx?p=1" \
  --use-browser-cookies \
  --browser chrome
```

By default, output goes under:

```text
Notes/VideoSummaries/<timestamp>_<video-id>/
```

## Copyright And Privacy

This project is intended for personal learning workflows. Do not publish copyrighted transcripts, downloaded media, or generated notes that exceed the rights granted by the original video creator or platform.

Do not commit browser cookies, downloaded audio, subtitles, transcripts, generated notes, or `.venv` directories.

## References

- [Claude Code Skills](https://docs.anthropic.com/en/docs/claude-code/skills)
- [Agent Skills open standard](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills)
- [OpenCode Skills](https://opencode.ai/docs/skills/)

## License

MIT
