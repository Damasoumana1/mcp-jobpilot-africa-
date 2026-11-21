param(
    [string]$GreenhouseSourcesJson = $env:GREENHOUSE_SOURCES
)

$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
Set-Location $repo

if ($GreenhouseSourcesJson) {
    $env:GREENHOUSE_SOURCES = $GreenhouseSourcesJson
}

python -m jobpilot.services.source_service --refresh-configured
exit $LASTEXITCODE
