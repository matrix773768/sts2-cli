# Only the three build directories created by this run, before sealing.
$ErrorActionPreference='Stop'
$workspace=(Get-Item -LiteralPath $PSScriptRoot).Parent.Parent.Parent.FullName
$run=Join-Path $workspace 'sts2-assets\experiment-logs\combat-solve-6\run01'
if ((Resolve-Path -LiteralPath $run).Path -ne $run) {throw 'unexpected root'}
foreach($d in @('sts2-assets','sts2-assets\experiment-logs','sts2-assets\experiment-logs\combat-solve-6','sts2-assets\experiment-logs\combat-solve-6\run01')) {
    if ((Get-Item -LiteralPath (Join-Path $workspace $d)).Attributes -band [IO.FileAttributes]::ReparsePoint) {throw 'redirect'}
}
if ((Test-Path -LiteralPath "$run\closed.json") -or (Test-Path -LiteralPath "$run\cleanup.json")) {throw 'closed'}
foreach($p in @('perf.gz','lock.json','build\b1\service.exe','build\r2\service.exe','target\CACHEDIR.TAG','target-clean\CACHEDIR.TAG','cold\b1\G28.gz')) {
    if (-not (Test-Path -LiteralPath (Join-Path $run $p) -PathType Leaf)) {throw $p}
}
$expected=(Get-Content -Raw -LiteralPath "$run\lock.json" | ConvertFrom-Json).binary
foreach($name in @("build\b1\service.exe","build\r2\service.exe","target\release\combat-research.exe")){
    if((Get-FileHash -LiteralPath (Join-Path $run $name)).Hash -ne $expected){throw 'unverified binary'}
}
function Confirm-BuildItems($path){
    $item=Get-Item -Force -LiteralPath $path
    if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {throw 'redirect'}
    if ($item.PSIsContainer) {
        foreach ($child in (Get-ChildItem -Force -LiteralPath $item.FullName)) {Confirm-BuildItems $child.FullName}
    } else {
        if ($item.Extension -notin @('','.cargo-artifact-lock','.cargo-build-lock','.cargo-lock','.d','.exe','.gitattributes','.global-cache','.json','.lock','.package-cache','.package-cache-mutate','.rlib','.rmeta','.rs','.TAG','.timestamp','.toml')) {throw $item.FullName}
        [pscustomobject]@{name=$item.FullName.Substring($run.Length+1);size=$item.Length;sha=(Get-FileHash -LiteralPath $item.FullName).Hash}
    }
}
$targets=@("$run\target","$run\cargo-home","$run\target-clean")
$files=foreach ($dir in $targets) {
    $abs=(Resolve-Path -LiteralPath $dir).Path
    if ($dir -ne $abs -or (Split-Path -Parent $abs) -ne $run) {throw 'unexpected target'}
    Confirm-BuildItems $abs
}
$bytes=($files|Measure-Object -Property size -Sum).Sum
if ($bytes -ne 8515030 -or $files.Count -ne 44) {throw 'unexpected size'}
$ledger=@{bytes=$bytes;count=$files.Count;files=$files;before=(Get-PSDrive C).Free}
if(Test-Path -LiteralPath "$run\disposable.json"){throw 'already registered'}
$ledger | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath "$run\disposable.json" -Encoding utf8NoBOM
Remove-Item -LiteralPath $targets -Recurse -Force
foreach ($p in $targets){if(Test-Path -LiteralPath $p){throw 'still present'}}
$summary=@{before=$ledger.before;after=(Get-PSDrive C).Free;logical=$bytes;count=$files.Count;at=(Get-Date -Format o)}
$summary|ConvertTo-Json|Set-Content -LiteralPath "$run\cleanup.json" -Encoding utf8NoBOM
$summary
