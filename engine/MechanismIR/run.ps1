param([ValidateSet("build","catalog","scan","bench","verify")][string]$Mode="build",
      [string]$World=(Resolve-Path "$PSScriptRoot/../../..").Path)
$ErrorActionPreference="Stop"
$tools=Join-Path $World 'infra3a-tools'
$bin=(Get-ChildItem "$tools/build-rustup/toolchains/*/bin" -Directory | Select-Object -First 1).FullName
$env:PATH="$bin;$env:PATH"
$env:CARGO_HOME="$tools/build-cargo"
$env:CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=(Get-ChildItem "$tools/build-rustup/toolchains" -Recurse -Filter '*gcc.exe' | Select-Object -First 1).FullName
$src=(Resolve-Path "$World/fw5-build").Path
$work="$World/rep0-probe-build"
$out="$PSScriptRoot/../../experiments/m1-rep-0"
New-Item "$work/src/bin",$out -ItemType Directory -Force | Out-Null
Copy-Item "$PSScriptRoot/*.rs" "$work/src/bin/"
Copy-Item "$src/spire-engine/src/bin/fw4_features.inc" "$work/src/bin/"
Copy-Item "$src/spire-engine/src/bin/fw4_rest.inc" "$work/src/bin/"
python "$PSScriptRoot/split_baseline.py" "$work/src/bin/fw4_features.inc"
if ($LASTEXITCODE) {exit $LASTEXITCODE}
python "$PSScriptRoot/fixtures.py" $src "$work/src/bin/verify.rs"
if ($LASTEXITCODE) {exit $LASTEXITCODE}
$r=$src.Replace('\','/')
@"
[package]
name="mechanism-probes"
version="0.1.0"
edition="2021"
[dependencies]
spire-engine={path="$r/spire-engine"}
sts2-content={path="$r/crates/sts2-content"}
sts2-core={path="$r/crates/sts2-core"}
smallvec="1"
serde_json="1"
syn={version="2",features=["full","visit"]}
quote="1"
proc-macro2={version="1",features=["span-locations"]}
[profile.release]
opt-level=2
codegen-units=16
"@ | Set-Content "$work/Cargo.toml" -Encoding ascii
& cargo --config "$tools/local.toml" build --offline --release --manifest-path "$work/Cargo.toml"
if ($LASTEXITCODE) {exit $LASTEXITCODE}
if ($Mode -ne 'build') {
    & "$work/target/release/$Mode.exe" $src $out
    exit $LASTEXITCODE
}
