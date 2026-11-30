[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('expression_fidelity', 'fault_identification')]
    [string]$Pilot,
    [switch]$DryRun,
    [switch]$Resume,
    [switch]$Pause,
    [string]$AnalyzeRun,
    [string]$OutputDir,
    [ValidateRange(1, 86400)]
    [int]$Timeout = 600,
    [string]$Python
)

$ErrorActionPreference = 'Stop'
if (($DryRun -and ($Resume -or $Pause -or $AnalyzeRun)) -or
    ($Resume -and ($Pause -or $AnalyzeRun)) -or ($Pause -and $AnalyzeRun)) {
    throw 'Choose only one of -DryRun, -Resume, -Pause, or -AnalyzeRun.'
}
if ($AnalyzeRun -and $OutputDir) {
    throw '-AnalyzeRun accepts its saved directory directly; omit -OutputDir.'
}

$projectRoot = Split-Path $PSScriptRoot -Parent
$candidates = [System.Collections.Generic.List[object]]::new()
if ($Python) {
    $candidates.Add(@{ Executable = $Python; Prefix = @() })
} else {
    $launcher = Get-Command py -ErrorAction SilentlyContinue
    if ($launcher) { $candidates.Add(@{ Executable = $launcher.Source; Prefix = @('-3') }) }
    foreach ($name in @('python3', 'python')) {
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
        & $candidate.Executable @prefixArguments -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' *> $null
        if ($LASTEXITCODE -eq 0) { $selected = $candidate; break }
    } catch { }
}
if (-not $selected) {
    throw 'Python 3.10+ was not found. Pass -Python C:\path\to\python.exe.'
}

$runnerArguments = @('-B', '-m', 'experiments.expression_pilots.runner', '--pilot', $Pilot)
if ($AnalyzeRun) {
    $runnerArguments += @('--analyze-run', $AnalyzeRun)
} else {
    if ($OutputDir) { $runnerArguments += @('--output-dir', $OutputDir) }
    if ($DryRun) { $runnerArguments += '--dry-run' }
    if ($Resume) { $runnerArguments += '--resume' }
    if ($Pause) { $runnerArguments += '--pause' }
    if (-not $Pause) { $runnerArguments += @('--timeout', $Timeout.ToString()) }
}

$prefixArguments = @($selected.Prefix)
Push-Location -LiteralPath $projectRoot
try {
    & $selected.Executable @prefixArguments @runnerArguments
    $runnerExitCode = $LASTEXITCODE
} finally {
    Pop-Location
}
exit $runnerExitCode
