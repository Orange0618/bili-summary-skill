param(
    [Parameter(Mandatory = $true)]
    [string]$Url,

    [string]$OutDir = "",

    [ValidateSet("tiny", "base", "small", "medium", "large")]
    [string]$Model = "small",

    [string]$Language = "zh",

    [switch]$UseBrowserCookies,

    [ValidateSet("chrome", "edge", "firefox", "brave")]
    [string]$Browser = "chrome",

    [switch]$ForceAsr,

    [switch]$KeepMedia
)

$ErrorActionPreference = "Stop"
$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"
try {
    $Utf8NoBom = New-Object System.Text.UTF8Encoding $false
    [Console]::OutputEncoding = $Utf8NoBom
    $OutputEncoding = $Utf8NoBom
} catch {
    Write-Warning "Failed to switch console encoding to UTF-8: $($_.Exception.Message)"
}

$ScriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$SkillRoot = Split-Path -Parent $ScriptRoot
$VenvPython = Join-Path $SkillRoot ".venv\Scripts\python.exe"
$PythonExe = if (Test-Path -LiteralPath $VenvPython) { $VenvPython } else { "python" }

function Write-Step {
    param([string]$Message)
    Write-Host "[bili-summary] $Message"
}

function Test-PythonModule {
    param([string]$Module)
    & $PythonExe -c "import $Module" 2>$null
    return ($LASTEXITCODE -eq 0)
}

function Invoke-YtDlp {
    param([string[]]$Arguments)

    if (Test-PythonModule "yt_dlp") {
        $Output = & $PythonExe -m yt_dlp @Arguments
    } else {
        $YtDlp = Get-Command yt-dlp -ErrorAction SilentlyContinue
        if (-not $YtDlp) {
            throw "yt-dlp is missing. Run scripts\install-deps.ps1 first."
        }
        $Output = & $YtDlp.Source @Arguments
    }

    if ($LASTEXITCODE -ne 0) {
        throw "yt-dlp failed with exit code $LASTEXITCODE."
    }
    return $Output
}

function Get-SafeName {
    param([string]$Name)

    if ([string]::IsNullOrWhiteSpace($Name)) {
        return "bili-video"
    }

    $Invalid = [Regex]::Escape((-join [IO.Path]::GetInvalidFileNameChars()))
    $Safe = [Regex]::Replace($Name, "[$Invalid]", "_")
    $Safe = [Regex]::Replace($Safe, "\s+", " ").Trim()
    if ($Safe.Length -gt 80) {
        $Safe = $Safe.Substring(0, 80).Trim()
    }
    if ([string]::IsNullOrWhiteSpace($Safe)) {
        return "bili-video"
    }
    return $Safe
}

if (-not $OutDir) {
    $OutDir = Join-Path (Get-Location) "Notes\VideoSummaries"
}
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

Write-Step "Reading video metadata"
$CookieArgs = @()
if ($UseBrowserCookies) {
    $CookieArgs = @("--cookies-from-browser", $Browser)
}

$InfoArgs = @("--print", "%(id)s`t%(title)s", "--skip-download") + $CookieArgs + @($Url)
$Info = Invoke-YtDlp -Arguments $InfoArgs | Select-Object -First 1
if (-not $Info) {
    throw "Failed to read video metadata from URL: $Url"
}

$Parts = $Info -split "`t", 2
$VideoId = if ($Parts.Count -ge 1) { $Parts[0] } else { "unknown" }
$Title = if ($Parts.Count -ge 2) { $Parts[1] } else { $VideoId }
$NoteTitle = (& $PythonExe (Join-Path $ScriptRoot "title_to_filename.py") --title $Title --video-id $VideoId)
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($NoteTitle)) {
    $NoteTitle = Get-SafeName $VideoId
}
$NoteFile = "$NoteTitle.md"
$Stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$WorkDir = Join-Path $OutDir ("{0}_{1}" -f $Stamp, (Get-SafeName $VideoId))
$SubtitleDir = Join-Path $WorkDir "subtitles"
$MediaDir = Join-Path $WorkDir "media"

New-Item -ItemType Directory -Force -Path $WorkDir, $SubtitleDir, $MediaDir | Out-Null

$TranscriptPath = Join-Path $WorkDir "transcript.txt"
$SummaryInputPath = Join-Path $WorkDir "summary-input.md"
$ManifestPath = Join-Path $WorkDir "manifest.json"
$NotePath = Join-Path $WorkDir $NoteFile
$SourceMode = ""
$SubtitlePath = $null
$AudioPath = $null

if (-not $ForceAsr) {
    Write-Step "Trying subtitle extraction first"
    $SubtitleTemplate = Join-Path $SubtitleDir "%(title).150B.%(id)s.%(ext)s"
    $SubArgs = @(
        "--skip-download",
        "--write-subs",
        "--write-auto-subs",
        "--sub-langs", "all",
        "--convert-subs", "srt",
        "-o", $SubtitleTemplate
    ) + $CookieArgs + @($Url)

    try {
        Invoke-YtDlp -Arguments $SubArgs | Out-Host
    } catch {
        Write-Warning "Subtitle extraction failed: $($_.Exception.Message)"
    }

    $SubtitleExtensions = @(".srt", ".vtt", ".ass", ".json", ".json3")
    $SubtitleFiles = Get-ChildItem -LiteralPath $SubtitleDir -Recurse -File -ErrorAction SilentlyContinue |
        Where-Object {
            $SubtitleExtensions -contains $_.Extension.ToLowerInvariant() -and
            $_.Name -notmatch "danmaku"
        }
    if ($SubtitleFiles) {
        $SubtitlePath = $SubtitleFiles |
            Sort-Object @{
                Expression = {
                    $n = $_.Name.ToLowerInvariant()
                    if ($n -match "zh|chs|chi|cn|hans") { 0 }
                    elseif ($n -match "en") { 1 }
                    else { 2 }
                }
            }, Length |
            Select-Object -First 1 -ExpandProperty FullName

        Write-Step "Normalizing subtitle transcript"
        & $PythonExe (Join-Path $ScriptRoot "subtitle_to_text.py") --input $SubtitlePath --output $TranscriptPath
        if ($LASTEXITCODE -ne 0) {
            throw "Subtitle normalization failed."
        }
        $SourceMode = "subtitle"
    }
}

if (-not (Test-Path -LiteralPath $TranscriptPath)) {
    Write-Step "No usable subtitle found; downloading audio for Whisper ASR"
    $AudioTemplate = Join-Path $MediaDir "%(title).150B.%(id)s.%(ext)s"
    $AudioArgs = @(
        "-f", "bestaudio/best",
        "-x",
        "--audio-format", "mp3",
        "-o", $AudioTemplate
    ) + $CookieArgs + @($Url)

    Invoke-YtDlp -Arguments $AudioArgs | Out-Host

    $AudioPath = Get-ChildItem -LiteralPath $MediaDir -Recurse -File -Include *.mp3, *.m4a, *.wav, *.webm, *.aac, *.opus -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTime -Descending |
        Select-Object -First 1 -ExpandProperty FullName

    if (-not $AudioPath) {
        throw "Audio download failed; no audio file found in $MediaDir"
    }

    Write-Step "Transcribing audio with Whisper model '$Model'"
    & $PythonExe (Join-Path $ScriptRoot "transcribe_with_whisper.py") `
        --input $AudioPath `
        --output-dir $WorkDir `
        --model $Model `
        --language $Language

    if ($LASTEXITCODE -ne 0) {
        throw "Whisper transcription failed. Run scripts\install-deps.ps1, then retry."
    }
    $SourceMode = "asr"
}

if (-not $KeepMedia -and $SourceMode -eq "asr" -and (Test-Path -LiteralPath $AudioPath)) {
    Write-Step "Removing downloaded audio. Use -KeepMedia to preserve media files."
    Remove-Item -LiteralPath $AudioPath -Force -ErrorAction SilentlyContinue
}

$SummaryInput = @(
    "# Bilibili Video Study Note Input",
    "",
    "Title: $Title",
    "Condensed title: $NoteTitle",
    "Video ID: $VideoId",
    "URL: $Url",
    "Transcript source: $SourceMode",
    "Transcript path: $TranscriptPath",
    "Final note file: $NoteFile",
    "Final note path: $NotePath",
    "",
    "## Suggested study-note task",
    "",
    "Use transcript.txt as the primary source. Create a polished Markdown learning document named $NoteFile. Prefer a study-note style for a learner who wants concepts, reasoning, key terms, review tasks, and optional connections to their current project when the project context is available.",
    "",
    "Recommended document sections:",
    "",
    "1. Learning goals",
    "2. Knowledge thread",
    "3. Core concepts",
    "4. Formulas, curves, and physical meaning",
    "5. Device/circuit applications",
    "6. Relationship to the learner's project or course context",
    "7. Review tasks",
    "8. Common mistakes",
    "9. Keywords",
    "",
    "Cleanup rule: after $NoteFile is created and checked, run scripts/cleanup-output.ps1 for this output directory with -KeepFile `"$NoteFile`" so only this Markdown file remains.",
    "Final response rule: return only a Markdown link to $NoteFile unless the user explicitly asks to paste the full document.",
    "",
    "## Transcript",
    "",
    "See transcript.txt in the same directory."
) -join [Environment]::NewLine

Set-Content -LiteralPath $SummaryInputPath -Value $SummaryInput -Encoding UTF8

$Manifest = [ordered]@{
    url = $Url
    title = $Title
    condensed_title = $NoteTitle
    video_id = $VideoId
    source_mode = $SourceMode
    transcript_path = $TranscriptPath
    summary_input_path = $SummaryInputPath
    note_file = $NoteFile
    note_path = $NotePath
    subtitle_path = $SubtitlePath
    audio_path = if ($KeepMedia) { $AudioPath } else { $null }
    work_dir = $WorkDir
    created_at = (Get-Date).ToString("s")
}

$Manifest | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $ManifestPath -Encoding UTF8

Write-Host ""
Write-Step "Done"
Write-Host "WORK_DIR=$WorkDir"
Write-Host "TRANSCRIPT=$TranscriptPath"
Write-Host "SUMMARY_INPUT=$SummaryInputPath"
Write-Host "MANIFEST=$ManifestPath"
Write-Host "NOTE_FILE=$NoteFile"
Write-Host "NOTE_PATH=$NotePath"
