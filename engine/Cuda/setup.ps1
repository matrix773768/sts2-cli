$ErrorActionPreference = 'Stop'
$world = (Resolve-Path "$PSScriptRoot/../../..").Path
$base = "$env:LOCALAPPDATA/Programs/Python/Python310/python.exe"
$venv = "$world/rep3e-build/venv"
& $base -m venv $venv
if ($LASTEXITCODE) { exit $LASTEXITCODE }
& "$venv/Scripts/python.exe" -m pip install --only-binary=:all: -r "$PSScriptRoot/requirements.txt" --index-url https://pypi.org/simple
if ($LASTEXITCODE) { exit $LASTEXITCODE }
& "$venv/Scripts/python.exe" -m pip install --no-deps --index-url https://download.pytorch.org/whl/cu130 torch==2.12.0+cu130
if ($LASTEXITCODE) { exit $LASTEXITCODE }
& "$venv/Scripts/python.exe" -m pip check
if ($LASTEXITCODE) { exit $LASTEXITCODE }
& "$venv/Scripts/python.exe" -B "$PSScriptRoot/verify_gpu.py" environment
exit $LASTEXITCODE
