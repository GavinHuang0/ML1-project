[CmdletBinding()]
param(
    [switch]$DryRun, [switch]$Resume, [switch]$Pause,
    [string]$AnalyzeRun, [string]$OutputDir,
    [ValidateRange(1, 86400)][int]$Timeout = 600,
    [string]$Python
)
& (Join-Path $PSScriptRoot 'run_expression_pilot.ps1') -Pilot fault_identification @PSBoundParameters
exit $LASTEXITCODE
