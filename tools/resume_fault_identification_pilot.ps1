[CmdletBinding()]
param(
    [switch]$Prepare, [switch]$DryRun, [switch]$AnalyzeRun,
    [switch]$Pause, [switch]$Resume,
    [string]$OutputDir, [string]$Python,
    [ValidateRange(1,86400)][int]$Timeout = 600
)
$ErrorActionPreference = 'Stop'
$modes = @($Prepare, $DryRun, $AnalyzeRun, $Pause, $Resume) | Where-Object { $_ }
if ($modes.Count -gt 1) { throw 'Choose only one continuation mode.' }
$projectRoot = Split-Path $PSScriptRoot -Parent
$candidates = [System.Collections.Generic.List[object]]::new()
if ($Python) {
    $candidates.Add(@{ Executable = $Python; Prefix = @() })
} else {
    $launcher = Get-Command py -ErrorAction SilentlyContinue
    if ($launcher) { $candidates.Add(@{ Executable = $launcher.Source; Prefix = @('-3') }) }
    foreach ($name in @('python3','python')) {
        $command = Get-Command $name -ErrorAction SilentlyContinue
        if ($command -and $command.Source -notlike '*\Microsoft\WindowsApps\*') {
            $candidates.Add(@{ Executable = $command.Source; Prefix = @() })
        }
    }
    if ($env:LOCALAPPDATA) {
        $installedPython = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python313\python.exe'
        if (Test-Path -LiteralPath $installedPython -PathType Leaf) {
            $candidates.Add(@{ Executable = $installedPython; Prefix = @() })
        }
    }
    $nodeCommand = Get-Command node -ErrorAction SilentlyContinue
    if ($nodeCommand) {
        $bundledPython = Join-Path (Split-Path $nodeCommand.Source -Parent) '..\..\python\python.exe'
        if (Test-Path -LiteralPath $bundledPython -PathType Leaf) {
            $candidates.Add(@{ Executable = $bundledPython; Prefix = @() })
        }
    }
}
$selected = $null
foreach ($candidate in $candidates) {
    try {
        $prefixArguments = @($candidate.Prefix)
        & $candidate.Executable @prefixArguments -c 'import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)' *> $null
        if ($LASTEXITCODE -eq 0) { $selected = $candidate; break }
    } catch { }
}
if (-not $selected) { throw 'Python 3.10+ was not found; use -Python C:\path\to\python.exe.' }
$runnerArguments = @('-B','-m','experiments.expression_pilots.os_continuation')
if ($OutputDir) { $runnerArguments += @('--output-dir', $OutputDir) }
if ($Prepare) { $runnerArguments += '--prepare' }
if ($DryRun) { $runnerArguments += '--dry-run' }
if ($AnalyzeRun) { $runnerArguments += '--analyze-run' }
if ($Pause) { $runnerArguments += '--pause' }
if ($Resume) { $runnerArguments += '--resume' }
$runnerArguments += @('--timeout', $Timeout.ToString())
$prefixArguments = @($selected.Prefix)
Push-Location -LiteralPath $projectRoot
try {
    & $selected.Executable @prefixArguments @runnerArguments
    $runnerExitCode = $LASTEXITCODE
} finally { Pop-Location }
exit $runnerExitCode
