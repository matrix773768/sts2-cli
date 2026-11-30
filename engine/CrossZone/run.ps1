param([ValidateSet('build','verify','audit','train','report','all')] [string]$Phase='all', [int]$Seconds=900)
$ErrorActionPreference='Stop'
$world=(Resolve-Path "$PSScriptRoot/../../..").Path
$toolsRoot="$world/infra3a-tools"
$bin=(Get-ChildItem "$toolsRoot/build-rustup/toolchains/*/bin" -Directory | Select-Object -First 1).FullName
$env:PATH="$bin;$env:PATH"
$env:CARGO_HOME="$toolsRoot/build-cargo"
$env:CARGO_TARGET_DIR="$world/rep0-probe-build/target"
$env:CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=(Get-ChildItem "$toolsRoot/build-rustup/toolchains" -Recurse -Filter '*gcc.exe' | Select-Object -First 1).FullName
$work="$world/rep3b-build"
$exp=(Resolve-Path "$PSScriptRoot/../../experiments").Path
$exe="$env:CARGO_TARGET_DIR/release/rep3b.exe"
if($Phase -in 'all','build'){
    python -B "$PSScriptRoot/stage.py"
    if($LASTEXITCODE){exit $LASTEXITCODE}
    cargo --config "$toolsRoot/local.toml" build --offline --release --features rep3-probe --bin rep3b --manifest-path "$work/engine/Cargo.toml"
    if($LASTEXITCODE){exit $LASTEXITCODE}
    & $exe export $exp $work
    if($LASTEXITCODE){exit $LASTEXITCODE}
}
if($Phase -in 'all','verify'){
    python -B "$PSScriptRoot/verify.py"
    if($LASTEXITCODE){exit $LASTEXITCODE}
    & $exe verify $exp $work
    if($LASTEXITCODE){exit $LASTEXITCODE}
}
if($Phase -in 'all','audit'){
    python -B "$PSScriptRoot/diagnostics.py"
    if($LASTEXITCODE){exit $LASTEXITCODE}
    python -B "$PSScriptRoot/credit_audit.py"
    if($LASTEXITCODE){exit $LASTEXITCODE}
}
if($Phase -in 'all','train'){
    python -B "$PSScriptRoot/ppo.py" --seconds $Seconds
    if($LASTEXITCODE){exit $LASTEXITCODE}
}
if($Phase -in 'all','report'){
    foreach($script in 'performance.py','endpoint.py','results.py'){
        python -B "$PSScriptRoot/$script"
        if($LASTEXITCODE){exit $LASTEXITCODE}
    }
}
