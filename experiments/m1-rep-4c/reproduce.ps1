# Re-run the frozen evaluation in independent output and build directories.
param([switch]$VerifyArchive)
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/../../..").Path
$py="$root/rep3e-build/venv/Scripts/python.exe"
if ($VerifyArchive) {
    & $py -B "$PSScriptRoot/verify.py" --digests
    exit $LASTEXITCODE
}
$base=Join-Path $root ("rep4c-replay-"+(Get-Date -Format "yyyyMMdd-HHmmss-fff"))
$work=Join-Path $base 'work'
$evidence=Join-Path $base 'evidence'
New-Item -Path $base -ItemType Directory | Out-Null
New-Item -Path $work,$evidence -ItemType Directory | Out-Null
$env:REP4C_WORK=$work
$env:REP4C_OUTPUT=$evidence
$env:OPENBLAS_NUM_THREADS='1'
foreach ($options in @('Mixed','Reference','Ledger','Audit','Supplement')) {
    $switch=@{}
    if ($options -ne 'Mixed') {$switch[$options]=$true}
    & "$PSScriptRoot/build.ps1" @switch
    if ($LASTEXITCODE -ne 0) {throw "Build failed: $options"}
}
foreach ($stage in @('run','roots','calibration','precision','resource','audit','mechanisms','supplement','stats','value','onpolicy','replication','tables','verify')) {
    & $py -B "$PSScriptRoot/$stage.py"
    if ($LASTEXITCODE -ne 0) {throw "Evaluation failed: $stage"}
}
Write-Output $evidence
