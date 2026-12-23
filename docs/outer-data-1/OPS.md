# Windows 作业与只读入口

在项目工作区执行。以下命令按当前 Python 3.10 和项目同级的 OUTER-DATA-1 工作目录编写。所有控制命令使用同一单写者锁或原子请求。关账后生产入口会拒绝再次启动。

```powershell
Set-Location -LiteralPath 'C:\Users\31830\Documents\ChatGPT\Slay the Spire 2 AI\OUTER-DATA-1'
$py = 'C:\Users\31830\AppData\Local\Programs\Python\Python310\python.exe'
& $py -B -X utf8 control.py status
& $py -B -X utf8 reader.py pilot 16
```

- `..\sts2-assets\experiment-logs\outer-data-1\run01\progress.json` 为连续已发布数量。`pulse.json` 是在途块，r、q、v、z 依次表示物理文件或故障票、独立原生证明、公开视图、第二读者。不能把在途数字与合格数相加。
- `events.jsonl`、`meter\*.jsonl`、`issued` 和 `blocks` 分别记录运行日志、作业树、已占用身份、已处置分片。`snapshots` 下的 .gz 按名称读取。`interim` 是采集序预览，`n` 是固定比较用子集，`fresh` 是全新来源的合格子集。
- 在运行中请求停靠后等待作业树排空。重复运行时系统会拒绝第二个写者。无在途写者、资源恢复且仍未关账时才运行恢复命令。不要删除任何占用单、故障票、未发布物理轨迹或半成品。遇到不一致先保留现场，按日志查明原因。

```powershell
# 停靠
& $py -B -X utf8 control.py pause
# 在安全停靠后查看
& $py -B -X utf8 control.py status
# 仅在仍需继续同轮的情况下执行
& $py -B -X utf8 -u dispatch.py resume
```

生产固定使用 dispatch.py 隔离旧模块的导入路径。恢复时校验原身份单、作业代码、旧源清单、完整身份集合、每块父链和末块文件。续办首个未结清身份块，复用落盘轨迹并重做未决的工程验真。原生故障与步数上限不重玩。发现设备断电、内存不足或可用空间低于预警线时，停止发放新工作并排空现有作业，可能以异常退出记录断点。紧急保护只针对本作业树。

仓库内的 experiments/outer-data-1 为封存副本。读取命令可在该目录执行，不允许从封存副本恢复生产。定位数据默认使用仓库同级的 sts2-assets，迁移后可设置 STS2_ASSET_ROOT 指向实际根目录。
