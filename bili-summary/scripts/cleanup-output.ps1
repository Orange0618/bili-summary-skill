param(
    [Parameter(Mandatory = $true)]
    [string]$WorkDir,

    [string]$KeepFile = "study-note.md"
)

$ErrorActionPreference = "Stop"

function Write-Step {
    param([string]$Message)
    Write-Host "[bili-summary] $Message"
}

function Resolve-ExistingPath {
    param([string]$Path)
    return (Resolve-Path -LiteralPath $Path).ProviderPath
}

$ResolvedWorkDir = Resolve-ExistingPath $WorkDir
if (-not (Test-Path -LiteralPath $ResolvedWorkDir -PathType Container)) {
    throw "WorkDir is not a directory: $ResolvedWorkDir"
}

$KeepPath = Join-Path $ResolvedWorkDir $KeepFile
if (-not (Test-Path -LiteralPath $KeepPath -PathType Leaf)) {
    throw "Refusing to clean because $KeepFile does not exist in: $ResolvedWorkDir"
}

$RootWithSeparator = $ResolvedWorkDir.TrimEnd('\') + '\'
$Items = Get-ChildItem -LiteralPath $ResolvedWorkDir -Force

foreach ($Item in $Items) {
    if ($Item.Name -eq $KeepFile) {
        continue
    }

    $ResolvedItem = Resolve-ExistingPath $Item.FullName
    if (-not $ResolvedItem.StartsWith($RootWithSeparator, [System.StringComparison]::OrdinalIgnoreCase)) {
        throw "Refusing to remove a path outside WorkDir: $ResolvedItem"
    }

    Write-Step "Removing intermediate artifact: $($Item.Name)"
    Remove-Item -LiteralPath $ResolvedItem -Recurse -Force
}

Write-Step "Cleaned output directory. Kept only $KeepFile"
