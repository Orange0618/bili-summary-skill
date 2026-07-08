# bili-summary-skill

A Codex skill that turns Bilibili/B站 course videos into readable Markdown study notes.

It tries subtitles first, ignores danmaku, and falls back to local Whisper ASR when no usable subtitles are available. The final output is a condensed-title `.md` note; intermediate audio, subtitle, transcript, and manifest files can be cleaned automatically.

## Why

过去很多人的自学方式，是在 B 站反复观看优质网课，再手动整理笔记。到了 AI 时代，这些公开的优质课程资源可以进一步沉淀为结构化 Markdown 学习文档：既方便直接阅读、复习和归档，也更适合继续交给大模型辅助提问、梳理知识体系、生成练习题，或结合自己的项目进行理解。

`bili-summary` 就是为这个学习流程准备的：把视频内容转成可长期保存、可检索、可继续被 AI 加工的学习资料。

## Features

- Subtitle-first workflow with ASR fallback.
- Title-based Markdown filename generation.
- Chinese study-note output guidance for knowledge/course videos.
- PowerShell workflow scripts for Windows-first Codex usage.
- Cleanup script that keeps only the final note.

## Install

Clone this repository and copy the skill folder into your Codex skills directory:

```powershell
git clone https://github.com/Orange0618/bili-summary-skill.git
Copy-Item -Recurse -Force .\bili-summary-skill\bili-summary "$env:USERPROFILE\.codex\skills\bili-summary"
```

Install runtime dependencies:

```powershell
powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\.codex\skills\bili-summary\scripts\install-deps.ps1"
```

You also need `ffmpeg` available on `PATH`. `yt-dlp` and `openai-whisper` are installed into the skill-local `.venv` by the install script.

## Usage

Ask Codex with the skill and a Bilibili URL:

```text
[$bili-summary](C:\Users\<you>\.codex\skills\bili-summary\SKILL.md) https://www.bilibili.com/video/BVxxxxxx?p=1
```

The skill runs:

```powershell
powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\.codex\skills\bili-summary\scripts\bili-summary.ps1" -Url "<BILIBILI_URL>"
```

For videos where subtitles are only visible while logged in, try browser cookies:

```powershell
powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\.codex\skills\bili-summary\scripts\bili-summary.ps1" -Url "<BILIBILI_URL>" -UseBrowserCookies -Browser chrome
```

## Output

By default, files are created under the current project:

```text
Notes/VideoSummaries/<timestamp>_<video-id>/
```

After Codex creates the final Markdown note, clean the output directory:

```powershell
powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\.codex\skills\bili-summary\scripts\cleanup-output.ps1" -WorkDir "<OUTPUT_DIR>" -KeepFile "<NOTE_FILE>"
```

## Notes

This project is intended for personal learning workflows. Do not publish copyrighted transcripts, downloaded media, or generated notes that exceed the rights granted by the original video creator or platform. Do not commit browser cookies, downloaded audio, subtitles, transcripts, or generated outputs.

## License

MIT
