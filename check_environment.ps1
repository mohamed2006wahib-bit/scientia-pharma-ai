param([string]$VenvDir = '.venv')
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$python = Join-Path $PSScriptRoot (Join-Path $VenvDir 'Scripts/python.exe')
if (-not (Test-Path -LiteralPath $python)) { throw "Missing environment: $python. Run .\setup.ps1 first." }
& $python -m scripts.check_release
exit $LASTEXITCODE
