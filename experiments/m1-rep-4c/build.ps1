param([switch]$Reference,[switch]$Ledger,[switch]$Audit,[switch]$Supplement)
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/../../..").Path
$work=if($env:REP4C_WORK){$env:REP4C_WORK}else{"$root/rep4c-work"}
$dst="$work/engine"
if (!(Test-Path $dst)) { Copy-Item "$root/rep4a1-build/engine" $dst -Recurse }
$src="$root/fw5-build/spire-engine/src/bin"
Copy-Item "$src/fw4_features.inc" "$dst/src/bin/fw4_features.inc"
$fw=[IO.File]::ReadAllText("$src/fw5.rs")
$i=$fw.IndexOf('const H:usize=40')
$j=$fw.IndexOf('#[derive(Deserialize)]',$i)
[IO.File]::WriteAllText("$dst/src/bin/fnet.inc",$fw.Substring($i,$j-$i))
Copy-Item "$PSScriptRoot/ledger.rs" "$dst/src/bin/ledger.rs"
Copy-Item "$PSScriptRoot/audit.rs" "$dst/src/bin/audit.rs"
Copy-Item "$PSScriptRoot/mixed.rs" "$dst/src/bin/mixed.rs"
Copy-Item "$PSScriptRoot/zero_heal.inc" "$dst/src/bin/zero_heal.inc"
$base=[IO.File]::ReadAllText("$PSScriptRoot/mixed.rs")
$anchor='    if t==0 {if let Some(id)=j.forced'
if (!$base.Contains($anchor)) { throw 'Missing diagnostic dispatch site' }
$supp=$base.Replace('if j.arm=="CC" {','if j.arm=="CC" || j.arm=="DD" {').Replace($anchor,
    '    if j.arm=="DD" {if let Some(next)=zero_heal(v,&phys,local,&logits){local=next;triggers+=1;changed=true;}}' + [Environment]::NewLine + $anchor)
[IO.File]::WriteAllText("$dst/src/bin/supplement.rs",$supp + [Environment]::NewLine + 'include!("zero_heal.inc");')
Copy-Item "$root/rep4a1-build/engine/src/bin/rep4a1.rs" "$dst/src/bin/golden.rs"
$p="$dst/src/bin/golden.rs"
[IO.File]::WriteAllText($p,[IO.File]::ReadAllText($p).Replace('mod collect;', '#[path="gold_collect.rs"] mod collect;'))
$s=[IO.File]::ReadAllText("$root/rep4a1-build/engine/src/bin/collect.rs").Replace('if task == "A" && train { tape.push(native); }','if task == "A" { tape.push(native); }').Replace('if task == "A" && train && status == "Victory"', 'if task == "A"')
[IO.File]::WriteAllText("$dst/src/bin/gold_collect.rs",$s)
Copy-Item "$root/rep4a1-build/engine/Cargo.toml" "$dst/Cargo.toml"
foreach ($bin in @('mixed','golden','ledger','audit','supplement')) { Add-Content "$dst/Cargo.toml" "`n[[bin]]`nname='$bin'`npath='src/bin/$bin.rs'" }
$tools="$root/infra3a-tools"
$env:PATH=(Get-ChildItem "$tools/build-rustup/toolchains/*/bin" -Directory | Select-Object -First 1).FullName + ";" + $env:PATH
$env:CARGO_HOME="$tools/build-cargo"
$env:CARGO_TARGET_DIR="$work/target"
$env:CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=(Get-ChildItem "$tools/build-rustup/toolchains" -Recurse -Filter '*gcc.exe' | Select-Object -First 1).FullName
$bin=if($Reference){'golden'}elseif($Ledger){'ledger'}elseif($Audit){'audit'}elseif($Supplement){'supplement'}else{'mixed'}
cargo --config "$tools/local.toml" build --offline --release --features rep3-probe --bin $bin --manifest-path "$dst/Cargo.toml"
exit $LASTEXITCODE
