$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/../../..").Path
$tools="$root/infra3a-tools"
$env:PATH=(Get-ChildItem "$tools/build-rustup/toolchains/*/bin" -Directory | Select-Object -First 1).FullName + ";" + $env:PATH
$env:CARGO_HOME="$tools/build-cargo"
$env:CARGO_TARGET_DIR="$root/rep0-probe-build/target"
$env:CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=(Get-ChildItem "$tools/build-rustup/toolchains" -Recurse -Filter '*gcc.exe' | Select-Object -First 1).FullName
$dst="$root/rep3d-build/engine"
New-Item -ItemType Directory -Force $dst | Out-Null
Copy-Item "$root/rep3c-build/engine/*" $dst -Recurse -Force
Copy-Item "$PSScriptRoot/replay.inc" "$dst/src/bin/replay.inc"
Copy-Item "$PSScriptRoot/model.rs" "$dst/src/capacity/model.rs"
Copy-Item "$PSScriptRoot/probe.rs" "$dst/src/bin/rep3d.rs"
Copy-Item "$PSScriptRoot/../CrossZone/collect.rs" "$dst/src/bin/collect.rs"
Copy-Item "$PSScriptRoot/../CrossZone/graph.rs" "$dst/src/cross_zone/graph.rs"
Copy-Item "$PSScriptRoot/early_reward.rs" "$dst/src/bin/early_reward.rs"
Add-Content "$dst/Cargo.toml" "`n[[bin]]`nname='rep3d'`npath='src/bin/rep3d.rs'`nrequired-features=['rep3-probe']"
cargo --config "$tools/local.toml" build --offline --release --features rep3-probe --bin rep3d --manifest-path "$dst/Cargo.toml"
exit $LASTEXITCODE
