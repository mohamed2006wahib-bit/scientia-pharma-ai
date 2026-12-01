param([string]$VenvDir = '.venv')
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$python = Join-Path $PSScriptRoot (Join-Path $VenvDir 'Scripts/python.exe')
if (-not (Test-Path -LiteralPath $python)) { throw 'Run .\setup.ps1 first.' }
New-Item -ItemType Directory -Force -Path outputs/phase5 | Out-Null
& $python -m pytest tests -q 2>&1 | Tee-Object -FilePath outputs/phase5/pytest_final.log
exit $LASTEXITCODE
