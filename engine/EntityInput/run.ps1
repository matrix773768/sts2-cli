param([switch]$BuildOnly)
$ErrorActionPreference = "Stop"
$world=(Resolve-Path "$PSScriptRoot/../../..").Path
$tools="$world/infra3a-tools"
$bin=(Get-ChildItem "$tools/build-rustup/toolchains/*/bin" -Directory | Select-Object -First 1).FullName
$env:PATH="$bin;$env:PATH"
$env:CARGO_HOME="$tools/build-cargo"
$env:CARGO_TARGET_DIR="$world/rep0-probe-build/target"
$env:CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=(Get-ChildItem "$tools/build-rustup/toolchains" -Recurse -Filter '*gcc.exe' | Select-Object -First 1).FullName
python -B "$PSScriptRoot/stage.py"
if ($LASTEXITCODE) {exit $LASTEXITCODE}
$manifest="$world/rep2-build/engine/Cargo.toml"
& cargo --config "$tools/local.toml" build --offline --release --manifest-path $manifest --bin rep2_read
if ($LASTEXITCODE -or $BuildOnly) {exit $LASTEXITCODE}
& "$env:CARGO_TARGET_DIR/release/rep2_read.exe"
if ($LASTEXITCODE) {exit $LASTEXITCODE}
python -B "$PSScriptRoot/probe.py"
exit $LASTEXITCODE
