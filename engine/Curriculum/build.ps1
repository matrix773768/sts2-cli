$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/../../..").Path
$tools="$root/infra3a-tools"
$env:PATH=(Get-ChildItem "$tools/build-rustup/toolchains/*/bin" -Directory | Select-Object -First 1).FullName + ";" + $env:PATH
$env:CARGO_HOME="$tools/build-cargo"
$env:CARGO_TARGET_DIR="$root/rep0-probe-build/target"
$env:CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=(Get-ChildItem "$tools/build-rustup/toolchains" -Recurse -Filter '*gcc.exe' | Select-Object -First 1).FullName
$dst="$root/rep4a-build/engine"
New-Item -ItemType Directory -Force $dst | Out-Null
Copy-Item "$root/rep3d-build/engine/*" $dst -Recurse -Force
Copy-Item "$PSScriptRoot/../CrossZone/collect.rs" "$dst/src/bin/collect.rs"
Copy-Item "$dst/src/bin/rep3d.rs" "$dst/src/bin/rep4a.rs"
Add-Content "$dst/Cargo.toml" "`n[[bin]]`nname='rep4a'`npath='src/bin/rep4a.rs'`nrequired-features=['rep3-probe']"
cargo --config "$tools/local.toml" build --offline --release --features rep3-probe --bin rep4a --manifest-path "$dst/Cargo.toml"
exit $LASTEXITCODE
