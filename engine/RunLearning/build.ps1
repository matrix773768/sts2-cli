$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/../../..").Path
$work="$root/rep5-work"
$dst="$work/engine"
New-Item -ItemType Directory -Force $work | Out-Null
if (!(Test-Path $dst)) {
    Copy-Item "$root/rep4a1-build/engine" $dst -Recurse
}
git -C $dst apply --reverse --check --ignore-space-change "$PSScriptRoot/native.patch" 2>$null
if ($LASTEXITCODE -ne 0) {
    git -C $dst apply --ignore-space-change "$PSScriptRoot/native.patch"
    if ($LASTEXITCODE -ne 0) {throw "Unexpected collector source"}
}
Copy-Item "$PSScriptRoot/collect.rs","$PSScriptRoot/preview.rs" "$dst/src/bin" -Force
$tools="$root/infra3a-tools"
$env:PATH=(Get-ChildItem "$tools/build-rustup/toolchains/*/bin" -Directory | Select-Object -First 1).FullName+";"+$env:PATH
$env:CARGO_HOME="$tools/build-cargo"
$env:CARGO_TARGET_DIR="$work/target"
$env:CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=(Get-ChildItem "$tools/build-rustup/toolchains" -Recurse -Filter '*gcc.exe' | Select-Object -First 1).FullName
cargo --config "$tools/local.toml" build --offline --release --features rep3-probe --bin rep4a1 --manifest-path "$dst/Cargo.toml"
exit $LASTEXITCODE

