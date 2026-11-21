param(
    [Parameter(Mandatory = $true)]
    [string]$GreenhouseSourcesJson,
    [string]$TaskName = "JobPilot Africa Job Refresh",
    [string]$StartTime = "02:00"
)

$ErrorActionPreference = "Stop"
$scriptPath = Join-Path $PSScriptRoot "refresh_job_sources.ps1"
if (-not (Test-Path $scriptPath)) {
    throw "Refresh script not found: $scriptPath"
}

$escapedJson = $GreenhouseSourcesJson.Replace("'", "''")
$action = "powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$scriptPath`" -GreenhouseSourcesJson '$escapedJson'"

& schtasks.exe /Create /TN $TaskName /TR $action /SC DAILY /ST $StartTime /F
if ($LASTEXITCODE -ne 0) {
    throw "Unable to create the Windows scheduled task"
}

Write-Output "Scheduled task '$TaskName' created for every day at $StartTime."
