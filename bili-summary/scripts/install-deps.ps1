param(
    [string]$Python = "python",
    [switch]$SkipWhisper
)

$ErrorActionPreference = "Stop"

$ScriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$SkillRoot = Split-Path -Parent $ScriptRoot
$VenvDir = Join-Path $SkillRoot ".venv"
$VenvPython = Join-Path $VenvDir "Scripts\python.exe"

function Write-Step {
    param([string]$Message)
    Write-Host "[bili-summary] $Message"
}

Write-Step "Creating local virtual environment at $VenvDir"
if (-not (Test-Path -LiteralPath $VenvPython)) {
    & $Python -m venv $VenvDir
}

Write-Step "Upgrading pip"
& $VenvPython -m pip install -U pip

Write-Step "Installing yt-dlp and helper packages"
& $VenvPython -m pip install -U yt-dlp ffmpeg-python

if (-not $SkipWhisper) {
    Write-Step "Installing OpenAI Whisper and torch. This can take a while on first setup."
    & $VenvPython -m pip install -U openai-whisper torch
}

Write-Step "Checking ffmpeg"
$Ffmpeg = Get-Command ffmpeg -ErrorAction SilentlyContinue
if (-not $Ffmpeg) {
    Write-Warning "ffmpeg was not found in PATH. Install ffmpeg before ASR fallback can work."
} else {
    Write-Step "ffmpeg found at $($Ffmpeg.Source)"
}

Write-Step "Done. Rerun scripts\bili-summary.ps1 with a Bilibili URL."

