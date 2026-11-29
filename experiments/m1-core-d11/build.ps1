$ErrorActionPreference = 'Stop'
$root=(Resolve-Path "$PSScriptRoot/../..").Path
$b="$root/../core-d11-build"
if (!(Test-Path $b)) {
    python -B "$root/experiments/m1-core-d1/prepare.py" $b
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
    python -B "$root/experiments/m1-core-d1/install.py" $b
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
}
Copy-Item -LiteralPath "$root/engine/EnemyMechanics/export.rs" -Destination "$b/spire-engine/src/bin/enemy_export.rs"
$t=(Resolve-Path "$root/../infra3a-tools").Path
$env:CARGO_HOME="$t/build-cargo"
$env:PATH="$t/build-rustup/toolchains/stable-x86_64-pc-windows-gnu/bin;$env:PATH"
$env:CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=(Get-ChildItem "$t/build-rustup/toolchains" -Recurse -Filter '*gcc.exe' | Select-Object -First 1).FullName
$env:CARGO_PROFILE_RELEASE_LTO='false'
$env:CARGO_PROFILE_RELEASE_CODEGEN_UNITS='16'
cargo --config "$t/local.toml" build -j 2 --release --offline --locked --manifest-path "$b/Cargo.toml" --bin enemy_export --bin d1
exit $LASTEXITCODE
