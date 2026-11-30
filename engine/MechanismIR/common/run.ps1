$ErrorActionPreference="Stop"
$base=(Resolve-Path "$PSScriptRoot/..").Path
$world=(Resolve-Path "$base/../../..").Path
$tools="$world/infra3a-tools"
$toolbin=(Get-ChildItem "$tools/build-rustup/toolchains/*/bin" -Directory | Select-Object -First 1).FullName
$env:PATH="$toolbin;$env:PATH"
$env:CARGO_HOME="$tools/build-cargo"
$env:CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=(Get-ChildItem "$tools/build-rustup/toolchains" -Recurse -Filter '*gcc.exe' | Select-Object -First 1).FullName
$src="$world/fw5-build"
$work="$world/rep1-probe-build"
$out="$base/../../experiments/m1-rep-1"
$env:CARGO_TARGET_DIR="$world/rep0-probe-build/target"
New-Item "$work/src/bin","$work/engine/src",$out -ItemType Directory -Force | Out-Null
python -B "$PSScriptRoot/extract.py"
if ($LASTEXITCODE) {exit $LASTEXITCODE}
# The copied library exposes its original public projection for rule fixtures.
Copy-Item "$src/spire-engine/src/*" "$work/engine/src/" -Recurse -Force
Add-Content "$work/engine/src/lib.rs" (Get-Content "$PSScriptRoot/fixture_engine.inc" -Raw)
$r=$src.Replace('\','/')
@"
[package]
name="spire-engine"
version="0.1.0"
edition="2021"
[dependencies]
sts2-core={path="$r/crates/sts2-core"}
sts2-content={path="$r/crates/sts2-content"}
serde={version="1",features=["derive"]}
serde_json="1"
rand="0.8"
"@ | Set-Content "$work/engine/Cargo.toml" -Encoding ascii
@"
[package]
name="rep1-probes"
version="0.1.0"
edition="2021"
[dependencies]
spire-engine={path="engine"}
sts2-core={path="$r/crates/sts2-core"}
sts2-content={path="$r/crates/sts2-content"}
serde_json="1"
smallvec="1"
[profile.release]
opt-level=2
codegen-units=16
"@ | Set-Content "$work/Cargo.toml" -Encoding ascii
Copy-Item "$base/bench.rs","$PSScriptRoot/online.rs","$PSScriptRoot/rep1_bench.rs","$src/spire-engine/src/bin/fw4_features.inc","$src/spire-engine/src/bin/fw4_rest.inc" "$work/src/bin/"
python "$base/split_baseline.py" "$work/src/bin/fw4_features.inc"
if ($LASTEXITCODE) {exit $LASTEXITCODE}
python "$base/fixtures.py" $src "$work/src/bin/rep1_verify.rs" "$PSScriptRoot/witnesses.inc"
if ($LASTEXITCODE) {exit $LASTEXITCODE}
& cargo --config "$tools/local.toml" build --offline --release --bin rep1_bench --bin rep1_verify --manifest-path "$work/Cargo.toml"
if ($LASTEXITCODE) {exit $LASTEXITCODE}
foreach ($probe in "rep1_verify","rep1_bench") {
    & "$env:CARGO_TARGET_DIR/release/$probe.exe" $src $out
    if ($LASTEXITCODE) {exit $LASTEXITCODE}
}
python -B "$PSScriptRoot/check.py"
exit $LASTEXITCODE
