---
name: bili-summary
description: >
  Summarize Bilibili videos into one readable Markdown study note named from a
  condensed version of the video title, especially Chinese knowledge/course
  videos. Use this skill whenever the user provides a Bilibili/B站 link, BV/av
  id, or says they are watching a B站 teaching video and wants the agent to
  understand, summarize, extract notes, create study material, or answer
  questions about the video. This skill handles both videos with subtitles and
  videos without subtitles by falling back to audio download plus Whisper ASR.
  The final output directory should keep only the title-named `.md` file and
  delete intermediate artifacts after the note is created.
---

# bili-summary

This skill turns a Bilibili video into a reusable learning document. It prefers
official or uploaded subtitles when available, and falls back to audio
transcription when subtitles are missing. It is designed for study workflows
where the user needs concepts, formulas, intuition, review tasks, and optional
project connections rather than a short chat-style recap.

## Workflow

When the user asks to summarize or understand a Bilibili video:

1. Identify the video URL or BV/av id. If the user is referring to the current
   browser page and no URL is provided, use browser/Chrome tooling to get the
   current Bilibili URL.
2. Run the bundled workflow script from the user's current project directory.
   It obtains the Bilibili title with `yt-dlp`, condenses it into a readable
   note filename, and prints `NOTE_FILE` / `NOTE_PATH` at the end.

   For Bilibili course videos, prefer Chrome cookies when the user is likely
   logged in, because Bilibili often hides subtitle tracks from anonymous
   requests:

   ```powershell
   powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\.codex\skills\bili-summary\scripts\bili-summary.ps1" -Url "<BILIBILI_URL>" -UseBrowserCookies -Browser chrome
   ```

3. If browser-cookie extraction fails, rerun without cookies. If no real
   subtitle is available, the script should use audio download plus Whisper ASR.
4. If the script reports missing dependencies, run:

   ```powershell
   powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\.codex\skills\bili-summary\scripts\install-deps.ps1"
   ```

   Then rerun the workflow script.
5. Read `transcript.txt`, `summary-input.md`, and `manifest.json` in the output
   directory. Use the transcript as the primary source.
6. Create the polished learning note at the exact `NOTE_PATH` printed by the
   script. The filename should be the condensed video title, for example:

   ```text
   PN与二极管的特性.md
   ```

7. After confirming the title-named Markdown file exists and contains the final
   learning document, clean the output directory so only that Markdown file
   remains:

   ```powershell
   powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\.codex\skills\bili-summary\scripts\cleanup-output.ps1" -WorkDir "<OUTPUT_DIR>" -KeepFile "<NOTE_FILE>"
   ```

8. In the final response, output only a clickable Markdown link to the final
   title-named `.md` file, unless the user explicitly asks to paste the full
   document into chat.

## Title Naming Rule

The workflow script can obtain the Bilibili title. It then creates a condensed
filename by removing noisy course/package text:

- Remove leading decorative tags such as `【4K精品】`.
- Remove long parenthetical descriptions such as edition/source notes.
- Prefer the part title after `p03 03-`, `P3`, or similar page markers.
- Remove trailing quality labels such as `_4K`, `高清`, `字幕`, `重制版`.
- Sanitize characters that are invalid in Windows filenames.

For example:

```text
Full title:
【4K精品】模拟电子技术基础 上交大 郑益慧主讲（精校版字幕...） p03 03-PN与二极管的特性_4K

Final note filename:
PN与二极管的特性.md
```

## Output Location

By default, generated files go under the current project:

```text
Notes/VideoSummaries/<timestamp>_<video-id>/
```

Final output rule:

- Keep only the condensed-title Markdown file in the video output directory.
- Treat `transcript.txt`, `summary-input.md`, `manifest.json`, `subtitles/`,
  `media/`, `transcript_raw.json`, `transcript.srt`, and similar files as
  temporary artifacts.
- Delete temporary artifacts after the final Markdown note has been created and
  checked.

## Study Note Format

For knowledge videos, create a Chinese Markdown document that can be read
directly as study material. Do not write a short chat summary. Use this general
shape unless the user asks for another format:

```markdown
# [Topic Title]

> 来源：[video title / URL]
> 整理方式：字幕或 ASR
> 说明：如果来自 ASR，列出明显识别修正

## 1. 本节课学习目标

## 2. 知识主线

## 3. 核心概念

## 4. 公式、曲线与物理意义

## 5. 器件/电路应用

## 6. 与当前项目或课程学习的关系

## 7. 复习任务

## 8. 易错点

## 9. 关键词
```

The note should explain ideas in complete paragraphs. Use tables only when they
make comparisons clearer. Include timestamps where useful, but avoid turning the
note into a transcript. The document should be useful even when read later
without watching the video.

## Notes For The Agent

- Prefer subtitles over ASR because subtitles are faster and usually cleaner.
- Never treat Bilibili `danmaku` XML as subtitles or transcript content.
- If subtitles are missing, do not stop. If the first attempt did not use
  browser cookies, retry once with `-UseBrowserCookies -Browser chrome`; if
  cookies fail or subtitles are still unavailable, use audio transcription.
- If the transcript came from ASR, mention likely recognition corrections inside
  the final Markdown note, especially for formulas, component names, and English
  abbreviations.
- For a course series with multiple parts, ask whether to summarize the current
  part only or batch-process several links.
- When summarizing analog electronics content, preserve technical terms such as
  BJT, MOSFET, 静态工作点, 小信号模型, 差分放大, 频率响应, 负反馈, 运放,
  比较器, LDO, 整流, 储能电容, and impedance-related concepts.
- Do not rely on comments or AI-generated platform descriptions as the main
  source when a transcript is available.
- If the user asks for raw subtitles/transcript only, return the transcript path
  and a short excerpt rather than creating a study note.
- For a normal "summarize this video" request, create the title-named Markdown
  note, clean the output directory with `-KeepFile "<NOTE_FILE>"`, and return
  only a link to that file.

## Script Options

Common options:

```powershell
# Use browser cookies if the video needs login.
powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\.codex\skills\bili-summary\scripts\bili-summary.ps1" `
  -Url "<BILIBILI_URL>" -UseBrowserCookies -Browser chrome

# Force audio transcription even if subtitles exist.
powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\.codex\skills\bili-summary\scripts\bili-summary.ps1" `
  -Url "<BILIBILI_URL>" -ForceAsr

# Use a smaller/faster or larger/more accurate Whisper model.
powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\.codex\skills\bili-summary\scripts\bili-summary.ps1" `
  -Url "<BILIBILI_URL>" -Model base

# Clean a finished output directory, keeping only the title-named note.
powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\.codex\skills\bili-summary\scripts\cleanup-output.ps1" `
  -WorkDir "<OUTPUT_DIR>" -KeepFile "<NOTE_FILE>"
```

Model guidance:

- `base`: faster first attempt; acceptable for clear Chinese lecture audio.
- `small`: recommended default for study notes.
- `medium`: slower, better for technical vocabulary and noisy audio.
