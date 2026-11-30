$ErrorActionPreference="Stop"
$root=(Resolve-Path "$PSScriptRoot/../../..").Path
$tools="$root/infra3a-tools"
$bin=(Get-ChildItem "$tools/build-rustup/toolchains/*/bin" -Directory|Select-Object -First 1).FullName
$env:PATH="$bin;$env:PATH"
$env:CARGO_HOME="$tools/build-cargo"
$env:CARGO_TARGET_DIR="$root/rep0-probe-build/target"
$env:CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=(Get-ChildItem "$tools/build-rustup/toolchains" -Recurse -Filter '*gcc.exe'|Select-Object -First 1).FullName
python -B "$PSScriptRoot/reward_fixture.py" stage
if($LASTEXITCODE){exit $LASTEXITCODE}
cargo --config "$tools/local.toml" build --offline --release --features rep3-probe --bin rep3d-reward-fixture --manifest-path "$root/rep3d-build/reward-fixture-engine/Cargo.toml"
if($LASTEXITCODE){exit $LASTEXITCODE}
python -B "$PSScriptRoot/reward_fixture.py"
exit $LASTEXITCODE
