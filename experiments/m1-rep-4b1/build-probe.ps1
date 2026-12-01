# Stage an instrumented copy. Both the source and the frozen worker executable stay read-only.
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/../../..").Path
$dst="$root/rep4b1-work/engine"
New-Item -ItemType Directory -Force "$root/rep4b1-work" | Out-Null
if (!(Test-Path $dst)) { Copy-Item "$root/rep4a1-build/engine" $dst -Recurse }
Copy-Item "$root/rep4a1-build/engine/src/capacity/model.rs" "$dst/src/capacity/model.rs"
Copy-Item "$root/rep4a1-build/engine/Cargo.toml" "$dst/Cargo.toml"
Copy-Item "$PSScriptRoot/probe.rs" "$dst/src/bin/probe4b1.rs"
Add-Content "$dst/Cargo.toml" "`n[[bin]]`nname='probe4b1'`npath='src/bin/probe4b1.rs'"
git -C $dst apply --ignore-space-change "$PSScriptRoot/probe.patch"
if ($LASTEXITCODE -ne 0) { throw 'Native trace patch does not match frozen source' }
$tools="$root/infra3a-tools"
$env:PATH=(Get-ChildItem "$tools/build-rustup/toolchains/*/bin" -Directory | Select-Object -First 1).FullName + ";" + $env:PATH
$env:CARGO_HOME="$tools/build-cargo"
$env:CARGO_TARGET_DIR="$root/rep4b1-work/target"
$env:CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=(Get-ChildItem "$tools/build-rustup/toolchains" -Recurse -Filter '*gcc.exe' | Select-Object -First 1).FullName
cargo --config "$tools/local.toml" build --offline --release --features rep3-probe --bin probe4b1 --manifest-path "$dst/Cargo.toml"
exit $LASTEXITCODE
