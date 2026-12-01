param([string]$VenvDir = '.venv', [ValidateSet('replay','recompute')][string]$Mode = 'replay')
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$python = Join-Path $PSScriptRoot (Join-Path $VenvDir 'Scripts/python.exe')
if (-not (Test-Path -LiteralPath $python)) { throw 'Run .\setup.ps1 first.' }
$env:SCIENTIA_OFFLINE = '1'
if ($Mode -eq 'recompute') { & $python -m scripts.phase5_demo }
else { & $python -m scripts.replay_release_demo }
exit $LASTEXITCODE
