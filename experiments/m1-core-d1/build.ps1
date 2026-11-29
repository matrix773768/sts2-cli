$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot/../..").Path
$build = "$root/../core-d1-build"
$tool = (Resolve-Path "$root/../infra3a-tools").Path
python -B "$PSScriptRoot/prepare.py" $build
if ($LASTEXITCODE) { exit $LASTEXITCODE }
python -B "$PSScriptRoot/install.py" $build
if ($LASTEXITCODE) { exit $LASTEXITCODE }
$env:CARGO_HOME = "$tool/build-cargo"
$env:PATH = "$tool/build-rustup/toolchains/stable-x86_64-pc-windows-gnu/bin;$env:PATH"
$env:CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER = (Get-ChildItem "$tool/build-rustup/toolchains" -Recurse -Filter '*gcc.exe' | Select-Object -First 1).FullName
$env:CARGO_PROFILE_RELEASE_LTO = 'false'
$env:CARGO_PROFILE_RELEASE_CODEGEN_UNITS = '16'
cargo --config "$tool/local.toml" build -j 2 --release --offline --locked --manifest-path "$build/Cargo.toml" --bin d1
exit $LASTEXITCODE
