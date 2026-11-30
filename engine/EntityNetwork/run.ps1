param([ValidateSet("all","export","learn","verify")] [string]$Phase="all")
$ErrorActionPreference="Stop"
$world=(Resolve-Path "$PSScriptRoot/../../..").Path
$bin=(Get-ChildItem "$world/infra3a-tools/build-rustup/toolchains/*/bin" -Directory | Select-Object -First 1).FullName
$env:PATH="$bin;$env:PATH"
$env:CARGO_HOME="$world/infra3a-tools/build-cargo"
$env:CARGO_TARGET_DIR="$world/rep0-probe-build/target"
$env:CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=(Get-ChildItem "$world/infra3a-tools/build-rustup/toolchains" -Recurse -Filter '*gcc.exe' | Select-Object -First 1).FullName
$exp=(Resolve-Path "$PSScriptRoot/../../experiments").Path
$work="$world/rep3a-build"
$exe="$env:CARGO_TARGET_DIR/release/rep3a.exe"
if ($Phase -in "export","all") {
    python -B "$PSScriptRoot/stage.py"
    if ($LASTEXITCODE) {exit $LASTEXITCODE}
}
$key=(Get-FileHash "$exp/m1-rep-3a/mechanisms.json").Hash.ToLowerInvariant()
if ($Phase -in "export","all") {
    & $exe export $exp $work $key
    if ($LASTEXITCODE) {exit $LASTEXITCODE}
}
if ($Phase -in "learn","all") {
    python -B "$PSScriptRoot/train.py" $work "$exp/m1-rep-3a"
    if ($LASTEXITCODE) {exit $LASTEXITCODE}
}
if ($Phase -in "verify","all") {
    & $exe verify $exp $work $key
    if ($LASTEXITCODE) {exit $LASTEXITCODE}
}
