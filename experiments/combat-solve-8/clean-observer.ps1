# Dispose only the verified private Rust compiler cache created during this study.
$ErrorActionPreference='Stop'
$root=(Get-Item -LiteralPath $PSScriptRoot).Parent.Parent.Parent.FullName
$run=Join-Path $root 'sts2-assets\experiment-logs\combat-solve-8\run01'
if ((Resolve-Path -LiteralPath $run).Path -ne $run -or (Test-Path -LiteralPath "$run\closed.json") -or (Test-Path -LiteralPath "$run\observer-clean.json")) {throw 'run'}
$at=$root
foreach ($name in @('sts2-assets','experiment-logs','combat-solve-8','run01','observer-target')) {
    $at=Join-Path $at $name
    if ((Get-Item -LiteralPath $at).Attributes -band [IO.FileAttributes]::ReparsePoint) {throw 'redirect'}
}
$target=(Resolve-Path -LiteralPath $at).Path
if ($target -ne (Join-Path $run 'observer-target') -or (Split-Path -Parent $target) -ne $run) {throw 'wrong target'}
$meta=Get-Content -LiteralPath "$run\observer\life.json" -Raw | ConvertFrom-Json
if ((Get-FileHash -LiteralPath "$run\observer\life.exe").Hash -ne $meta.binary -or (Get-FileHash -LiteralPath "$target\release\rep22_act2_1.exe").Hash -ne $meta.binary) {throw 'copy'}
if (!(Test-Path -LiteralPath "$target\CACHEDIR.TAG" -PathType Leaf)) {throw 'cache'}
$files=New-Object System.Collections.Generic.List[object]
function Inspect-ObserverBuild([string]$path) {
    foreach ($item in (Get-ChildItem -LiteralPath $path -Force)) {
        if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -or !$item.FullName.StartsWith($target+'\')) {throw 'redirect'}
        if ($item.PSIsContainer) {Inspect-ObserverBuild $item.FullName}
        else {$files.Add(@{name=$item.FullName.Substring($target.Length+1);size=$item.Length})}
    }
}
Inspect-ObserverBuild $target
$total=($files|Measure-Object -Property size -Sum).Sum
if ($files.Count -ne 429 -or $total -ne 199998908) {throw 'cache changed'}
$log=@{at=(Get-Date -Format o);size=$total;copies=$meta.binary;items=$files}
$log|ConvertTo-Json -Depth 5 -Compress|Out-File -LiteralPath "$run\observer-inventory.json" -Encoding utf8NoBOM -NoClobber
Remove-Item -LiteralPath $target -Recurse -Force
if (Test-Path -LiteralPath $target) {throw 'cache remains'}
@{at=(Get-Date -Format o);size=$total;items=$files.Count;retained=(Get-FileHash -LiteralPath "$run\observer\life.exe").Hash}|ConvertTo-Json|Out-File -LiteralPath "$run\observer-clean.json" -Encoding utf8NoBOM -NoClobber
