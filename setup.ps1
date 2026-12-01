param([string]$VenvDir = '.venv', [string]$PythonExecutable = 'python', [switch]$InstallAdmet, [switch]$InstallDocking)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
& $PythonExecutable -c 'import sys; assert sys.version_info[:2] == (3, 12)'
if ($LASTEXITCODE -ne 0) { throw 'Python 3.12 is required. Pass -PythonExecutable if it is not on PATH.' }
& $PythonExecutable -m venv $VenvDir
if ($LASTEXITCODE -ne 0) { throw 'Virtual environment creation failed.' }
$python = Join-Path $PSScriptRoot (Join-Path $VenvDir 'Scripts/python.exe')
& $python -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Core dependency installation failed.' }
if ($InstallAdmet) {
    & $python -m pip install --target .phase3_admet -r requirements-admet.txt
    if ($LASTEXITCODE -ne 0) { throw 'Optional ADMET installation failed.' }
}
if ($InstallDocking) {
    & $python -m pip install --target .phase3_docking -r requirements-docking.txt
    if ($LASTEXITCODE -ne 0) { throw 'Optional Meeko installation failed.' }
    Write-Host 'Download and verify the official Vina executable separately; see INSTALLATION_GUIDE.md.'
}
& $python -m scripts.check_release
if ($LASTEXITCODE -ne 0) { throw 'Required model or dataset verification failed.' }
