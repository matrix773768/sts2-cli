param([ValidateSet('build','model','native','smoke','all')] [string]$Phase='all')
$ErrorActionPreference='Stop'
$world=(Resolve-Path "$PSScriptRoot/../../..").Path
$toolRoot="$world/infra3a-tools"
$bin=(Get-ChildItem "$toolRoot/build-rustup/toolchains/*/bin" -Directory|Select-Object -First 1).FullName
$env:PATH="$bin;$env:PATH"
$env:CARGO_HOME="$toolRoot/build-cargo"
$env:CARGO_TARGET_DIR="$world/rep0-probe-build/target"
$env:CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=(Get-ChildItem "$toolRoot/build-rustup/toolchains" -Recurse -Filter '*gcc.exe'|Select-Object -First 1).FullName
$work="$world/rep3c-build"
$exp=(Resolve-Path "$PSScriptRoot/../../experiments").Path
if($Phase -in 'build','all'){
    python -B "$PSScriptRoot/stage.py"
    if($LASTEXITCODE){exit $LASTEXITCODE}
    cargo --config "$toolRoot/local.toml" build --offline --release --features rep3-probe --bin rep3c --manifest-path "$work/engine/Cargo.toml"
    if($LASTEXITCODE){exit $LASTEXITCODE}
}
if($Phase -in 'model','all'){python -B "$PSScriptRoot/verify_capacity.py";if($LASTEXITCODE){exit $LASTEXITCODE}}
if($Phase -in 'native','all'){python -B "$PSScriptRoot/native.py";if($LASTEXITCODE){exit $LASTEXITCODE}}
if($Phase -in 'smoke','all'){python -B "$PSScriptRoot/smoke.py";exit $LASTEXITCODE}
