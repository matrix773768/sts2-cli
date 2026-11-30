$ErrorActionPreference="Stop"
$root=(Resolve-Path "$PSScriptRoot/../../..").Path
$tools="$root/infra3a-tools"
$env:PATH=(Get-ChildItem "$tools/build-rustup/toolchains/*/bin" -Directory|Select-Object -First 1).FullName+";"+$env:PATH
$env:CARGO_HOME="$tools/build-cargo"
$env:CARGO_TARGET_DIR="$root/rep0-probe-build/target"
$env:CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=(Get-ChildItem "$tools/build-rustup/toolchains" -Recurse -Filter '*gcc.exe'|Select-Object -First 1).FullName
foreach($graph in 'old-graph','indexed'){
    python -B "$PSScriptRoot/stage_factors.py" $graph
    if($LASTEXITCODE){exit $LASTEXITCODE}
    cargo --config "$tools/local.toml" build --offline --release --features rep3-probe --bin rep3d-factor --manifest-path "$root/rep3d-build/ablation-engine/Cargo.toml"
    if($LASTEXITCODE){exit $LASTEXITCODE}
    python -B "$PSScriptRoot/measure_factors.py" $graph
    if($LASTEXITCODE){exit $LASTEXITCODE}
}
