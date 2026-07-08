---
name: mark-bili-down
description: >
  Convert Bilibili/B站 videos, BV/av links, and Chinese course videos into
  readable Markdown study notes. Use this skill when the user wants an agent to
  understand, summarize, transcribe, extract notes from, or create learning
  material for a Bilibili video. It supports subtitle-first extraction, ignores
  danmaku, falls back to local Whisper ASR when subtitles are missing, and works
  on macOS, Linux, and Windows through cross-platform Python scripts.
---

# mark-bili-down

Turn a Bilibili video into a reusable Markdown learning document. Prefer real
subtitles when available; if no usable subtitle exists, download audio and use
Whisper ASR. The output should be a polished `.md` study note named from the
condensed video title, not a short chat summary.

This skill follows the Agent Skills `SKILL.md` convention and is intended to be
usable by Codex, Claude Code, OpenCode, and other agents that can load a skill
folder.

## Core Workflow

1. Identify the Bilibili URL or BV/av id from the user request.
2. Run the cross-platform preparation script from the user's current project
   directory. Use the same Python launcher that works on the machine:

   ```bash
   python scripts/mark_bili_down.py --url "<BILIBILI_URL>"
   ```

   On some systems the command is `python3`; on Windows it may be `py -3` or
   `python`.

3. If dependencies are missing, run:

   ```bash
   python scripts/install_deps.py
   ```

   Then rerun `scripts/mark_bili_down.py`.

4. Prefer browser cookies when the user is likely logged in and subtitles are
   hidden from anonymous requests:

   ```bash
   python scripts/mark_bili_down.py --url "<BILIBILI_URL>" --use-browser-cookies --browser chrome
   ```

5. Read the generated `transcript.txt`, `summary-input.md`, and `manifest.json`.
   Use the transcript as the primary source.
6. Create the final Markdown learning note at the exact `NOTE_PATH` printed by
   the script.
7. After confirming the final note exists and is complete, clean the output
   directory so only the Markdown note remains:

   ```bash
   python scripts/cleanup_output.py --work-dir "<WORK_DIR>" --keep-file "<NOTE_FILE>"
   ```

8. In the final response, return only a link to the final `.md` file unless the
   user explicitly asks to paste the document into chat.

## Output Location

By default, files are created under the current project:

```text
Notes/VideoSummaries/<timestamp>_<video-id>/
```

Temporary artifacts include:

- `transcript.txt`
- `summary-input.md`
- `manifest.json`
- `subtitles/`
- `media/`
- `transcript_raw.json`
- `transcript.srt`

Keep only the condensed-title Markdown file after the final note is created.

## Study Note Style

For knowledge videos, write Chinese Markdown that can be read directly as study
material. Prefer this structure unless the user asks for another format:

```markdown
# [Topic Title]

> 来源：[video title / URL]
> 整理方式：subtitle 或 ASR
> 说明：如果来自 ASR，列出明显识别修正

## 1. 本节课学习目标

## 2. 知识主线

## 3. 核心概念

## 4. 公式、图示、曲线或操作步骤

## 5. 应用与例子

## 6. 与当前项目或课程学习的关系

## 7. 复习任务

## 8. 易错点

## 9. 关键词
```

Use complete paragraphs. Add tables only when comparison is clearer. Include
timestamps when they help navigation, but do not turn the note into a raw
transcript.

## Important Rules

- Never treat Bilibili `danmaku` XML as subtitles or transcript content.
- If subtitles are missing, do not stop. Use audio download plus Whisper ASR.
- If ASR is used, correct obvious recognition errors in the final note,
  especially technical terms, formulas, names, and English abbreviations.
- If the user asks for raw transcript only, return the transcript path and a
  short confirmation instead of creating a study note.
- Do not publish copyrighted transcripts, downloaded media, or generated notes
  beyond the rights granted by the original creator or platform.

## Script Options

```bash
# Default subtitle-first workflow
python scripts/mark_bili_down.py --url "<BILIBILI_URL>"

# Use browser cookies for logged-in subtitle access
python scripts/mark_bili_down.py --url "<BILIBILI_URL>" --use-browser-cookies --browser chrome

# Force local ASR
python scripts/mark_bili_down.py --url "<BILIBILI_URL>" --force-asr

# Faster or more accurate Whisper models
python scripts/mark_bili_down.py --url "<BILIBILI_URL>" --model base
python scripts/mark_bili_down.py --url "<BILIBILI_URL>" --model medium
```

Model guidance:

- `base`: faster first attempt for clear lecture audio.
- `small`: recommended default.
- `medium`: slower, better for noisy audio and technical vocabulary.
