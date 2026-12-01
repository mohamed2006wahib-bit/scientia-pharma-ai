param([string]$VenvDir = '.venv', [string]$HostAddress = '127.0.0.1', [int]$Port = 8001)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$python = Join-Path $PSScriptRoot (Join-Path $VenvDir 'Scripts/python.exe')
if (-not (Test-Path -LiteralPath $python)) { throw 'Run .\setup.ps1 first.' }
& $python -m scripts.check_release
if ($LASTEXITCODE -ne 0) { throw 'Required artifacts missing or incompatible.' }
if ($env:SCIENTIA_API_HOST) { $HostAddress = $env:SCIENTIA_API_HOST }
if ($env:SCIENTIA_API_PORT) { $Port = [int]$env:SCIENTIA_API_PORT }
Write-Host "API: http://${HostAddress}:${Port}"
Write-Host "Docs: http://${HostAddress}:${Port}/docs"
& $python -m uvicorn main:app --host $HostAddress --port $Port --log-level $(if ($env:SCIENTIA_LOG_LEVEL) { $env:SCIENTIA_LOG_LEVEL } else { 'info' })
exit $LASTEXITCODE
