# Read only. Only numeric resource fields and aggregate metadata leave the collector.
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[System.Text.Encoding]::UTF8
$from=[datetime]'2026-12-26T13:24:00'
$to=[datetime]'2026-12-26T13:38:59'
$lo=[datetime]'2026-12-26T12:50:00'
$hi=[datetime]'2026-12-26T14:10:00'
$report=[ordered]@{at=(Get-Date -Format o);logs=@{};temp=@()}
foreach($log in 'System','Application'){
    try {
        $rows=@(Get-WinEvent -FilterHashtable @{LogName=$log;StartTime=$from;EndTime=$to} -MaxEvents 1500)
        $out=@()
        foreach($row in $rows){
            if($row.ProviderName -notmatch 'Resource-Exhaustion|Memory-Diagnostics|volmgr|Pagefile|Kernel-Memory'){continue}
            $values=@{}
            $xml=[xml]$row.ToXml()
            foreach($item in $xml.SelectNodes('//*[not(*)]')){
                $key=$item.LocalName
                if($key -match '^(SystemCommitLimit|SystemCommitCharge|ProcessCommitCharge|PhysicalMemorySize|PhysicalMemoryUsage|PagedPoolUsage|NonPagedPoolUsage|PagefileSize|Pages|CommitLimit|CommitCharge|AvailablePhysicalMemory)$' -and $item.InnerText -match '^[0-9]+$'){$values[$key]=$item.InnerText}
            }
            $out+=@{time=$row.TimeCreated.ToString('o');id=$row.Id;provider=$row.ProviderName;values=$values}
        }
        $report.logs[$log]=@{sampled=$rows.Count;events=$out}
    } catch {$report.logs[$log]=@{error=$_.Exception.Message;code=$_.FullyQualifiedErrorId}}
}
try {
    $procs=@(Get-CimInstance Win32_Process -Filter "Name='python.exe' OR Name='pythonw.exe' OR Name='lab.exe' OR Name='math.exe' OR Name='roll.exe' OR Name='rustc.exe' OR Name='cargo.exe'")
    $hits=@($procs | Where-Object {($_.ExecutablePath+' '+$_.CommandLine) -match '(?i)combat-math-2|[\\/](replay2|pilot2|time2|read2|transfer2|p_arm|forks2|review2|battles|notes2)\.py'})
    $report.processes=@{checked=$procs.Count;unreadable=@($procs|Where-Object {-not $_.CommandLine}).Count;matches=$hits.Count}
} catch {$report.process_error=$_.Exception.Message}
try {
    $report.shadows=@(Get-CimInstance Win32_ShadowCopy | Where-Object {$_.InstallDate -ge $lo -and $_.InstallDate -le $hi} | ForEach-Object {$_.InstallDate.ToString('o')})
} catch {$report.shadow_error=$_.Exception.Message}
$labels=@{temp=$env:TEMP;tmp=$env:TMP;localtemp="$env:LOCALAPPDATA\Temp";crash="$env:LOCALAPPDATA\CrashDumps";minidump="$env:SystemRoot\Minidump";perf="$env:SystemDrive\PerfLogs";osTemp="$env:SystemRoot\Temp"}
foreach($g in ($labels.GetEnumerator()|Group-Object Value)){
    $record=@{kind=($g.Group.Key -join '+');drive=[IO.Path]::GetPathRoot($g.Name)}
    try {
        $root=Get-Item -Force -LiteralPath $g.Name
        if($root.Attributes -band 1024){throw 'root reparse'}
        $items=@(Get-ChildItem -LiteralPath $root.FullName -Force | Where-Object {($_.LastWriteTime -ge $lo -and $_.LastWriteTime -le $hi) -or ($_.CreationTime -ge $lo -and $_.CreationTime -le $hi)})
        $regular=@($items|Where-Object {-not $_.PSIsContainer -and -not ($_.Attributes -band 1024)})
        $record.window=$items.Count
        $record.files=$regular.Count
        $record.logical=($regular|Measure-Object Length -Sum).Sum
        $record.big=@($regular|Where-Object {$_.Length -ge 100000000}).Count
        $record.names=@($items|Where-Object {$_.Name -match 'combat-math-2|replay2|cm2[-_.]|math\.exe.*\.dmp|lab\.exe.*\.dmp'}).Count
        $record.counterlogs=@($regular|Where-Object {$_.Extension -eq '.blg'}).Count
    }catch{$record.error=$_.FullyQualifiedErrorId}
    $report.temp+=$record
}
try {
    $dump=Get-Item -LiteralPath "$env:SystemRoot\MEMORY.DMP" -Force
    $report.os_dump_in_window=($dump.LastWriteTime -ge $lo -and $dump.LastWriteTime -le $hi)
}catch{$report.os_dump_error=$_.FullyQualifiedErrorId}
$report|ConvertTo-Json -Depth 8 -Compress
