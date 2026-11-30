$ErrorActionPreference = "Stop"
& "$PSScriptRoot/run.ps1" build
if ($LASTEXITCODE) {exit $LASTEXITCODE}
$world = (Resolve-Path "$PSScriptRoot/../../..").Path
$src = "$world/fw5-build"
$out = (Resolve-Path "$PSScriptRoot/../../experiments/m1-rep-0").Path
$bin = "$world/rep0-probe-build/target/release"
foreach ($mode in "catalog","scan","verify") {
    & "$bin/$mode.exe" $src $out
    if ($LASTEXITCODE) {exit $LASTEXITCODE}
}
python -B "$PSScriptRoot/compile.py"
if ($LASTEXITCODE) {exit $LASTEXITCODE}
& "$bin/bench.exe" $src $out
if ($LASTEXITCODE) {exit $LASTEXITCODE}
python -B "$PSScriptRoot/check.py"
exit $LASTEXITCODE
