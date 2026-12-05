# REP-12I-HARD 复现

基点 c812daf，工作目录为 sts2-rep。外置原生二进制、冻结权重和原始经验位于相邻 sts2-assets。原运行使用本目录账本及 sts2-assets/experiment-logs/rep12i-hard/first。新的运行编号另存账本和资产。

先完成 Hard 面板冻结，再运行任何策略。入口由冻结 U5313、B-XL@32000 和 REP-5 局外策略生成，并以独立冻结原生程序重放。Hard 从预定的完整来源批中过滤精英／Boss 后，按事前固定的入口哈希各取 512。Natural 使用另 64 个预定来源世界的全部自然战斗。两面板使用不同来源世界。

PowerShell 中设置两个绝对截止。首轮开始于北京时间 2026-12-05 13:20:58，研究截止 14:10:58，总截止 14:20:58。正式作业按顺序运行。需要检查历史模型或演示时可用少量同面板病例先走一遍 `battle --limit-per-room 8`。

```powershell
$env:HARD_RUN = 'reproduction-01'
$start = Get-Date
$env:HARD_RESEARCH_END = $start.AddMinutes(50).ToString('o')
$env:FAST1_DEADLINE = $env:HARD_RESEARCH_END
$run = 'engine/HardBattle/launch.py'
$arms = 'A32','O64','O96','V16384','V65536','R1024','R4096','12G-B1','12G-C1','12C','12D-F','12F-B','12F-C'
$naturalArms = $arms[0..8]
python -X utf8 $run panel
python -X utf8 $run battle @arms
python -X utf8 $run parity
python -X utf8 $run inventory
python -X utf8 $run diagnose
python -X utf8 $run diagnose --eel
python -X utf8 $run speed
python -X utf8 $run panel --natural
python -X utf8 $run battle @naturalArms --natural
python -X utf8 $run battle @arms --room Elite --limit-per-room 32
python -X utf8 $run battle @arms --room Boss --limit-per-room 32
$env:FAST1_DEADLINE = $start.AddMinutes(60).ToString('o')
python -X utf8 $run report
python -X utf8 engine/HardBattle/seal.py
python -X utf8 engine/HardBattle/seal.py --verify
```

测试阶段采用 Windows Job Object。每个宿主挂入 Job 后才启动原生收集、评分和核验子进程。完成时查询 Job 活跃进程数并记录进程创建身份。原始共源物理入口、每臂实际公开边界、动作、结算、核验和计时按分片索引可定位。模型路径与全部资产的 SHA-256 由总账封存。

- [Hard 面板](panel.json) · [Natural 面板](natural-panel.json) · [分房间经验库存](inventory.json)
- [专项研究共识](../../docs/m1-rep-12i-research-contract.md) · [正式报告](../../docs/m1-rep-12i-hard-results.md) · [资产与回收总账](archive.json)
