$ErrorActionPreference='Stop'
$out=@()
foreach ($id in 'Microsoft-Windows-Resource-Exhaustion-Detector/Operational','Microsoft-Windows-Resource-Exhaustion-Resolver/Operational','Microsoft-Windows-Kernel-Memory/Operational') {
    $t=[ordered]@{channel=$id}
    try{
        $s=Get-WinEvent -ListLog $id
        $t.enabled=$s.IsEnabled
        $t.events=@(Get-WinEvent -FilterHashtable @{LogName=$id; StartTime=[datetime]'2026-12-26T13:24:00'; EndTime=[datetime]'2026-12-26T13:38:59'} -MaxEvents 64|ForEach-Object{
            $values=@{}
            foreach($n in ([xml]$_.ToXml()).SelectNodes('//*[not(*)]')){
                if($n.LocalName -match '^(SystemCommitLimit|SystemCommitCharge|ProcessCommitCharge|PhysicalMemorySize|PhysicalMemoryUsage|PagefileSize|Pages|CommitLimit|CommitCharge|AvailablePhysicalMemory)$' -and $n.InnerText -match '^[0-9]+$'){$values[$n.LocalName]=$n.InnerText}
            }
            @{id=$_.Id;time=$_.TimeCreated.ToString('o');measurements=$values}
        })
    }catch{$t.error=$_.FullyQualifiedErrorId}
    $out+=$t
}
ConvertTo-Json -InputObject $out -Depth 6 -Compress
