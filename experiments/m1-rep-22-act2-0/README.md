# REP-22-ACT2-0 复现入口

从 `sts2-rep` 根目录运行。每个 ID 都需要唯一目录。Windows Job 收据、原生源码和二进制、实际经验与审计记录存于相邻 `sts2-assets/experiment-logs/rep22-act2-0`。可对所有运行传入带时区的 `--deadline`。

```powershell
$entry = 'experiments/m1-rep-22-act2-0/act2_entry.py'
python $entry local-backend build-complete
python $entry local-pilot pilot local-backend 64 8 all full
python $entry local-confirm confirm local-backend 1024 8 all full local-pilot --minutes 130
python $entry local-analysis analysis local-confirm 4 --minutes 40
python $entry local-query query local-backend local-analysis
python $entry local-history history
python $entry local-build-audit verification local-backend build 96 6
python $entry local-run-audit verification local-backend run 32 8
python $entry local-clock-build build-profile local-backend
python $entry local-clock profile local-clock-build local-pilot 16 6
```

`confirm` 依赖同后端的至少 64 个完成且无系统性证明失败的工程开局。`analysis` 提供自然场面板、分幕 O96 计数、构筑指标和自然 C 分数。`query` 读取面板里的合法第二幕局外前缀做独立满血、实际 HP 和低血复验。`verification` 只在成熟的第一幕负载上运行，结果标有逐条实际等级和单列的影子 FULL。`profile` 使用同一插桩二进制做开关配对，记录 Actor 打包量、公开状态序列化体积以及复制与计算时间。

已有归档用 `python experiments/m1-rep-22-act2-0/act2_archive.py --verify` 核对。

[任务合同](../../docs/m1-rep-22-act2-0-contract.md) · [架构](../../docs/m1-rep-22-act2-0-architecture.md) · [验证制度](../../docs/m1-rep-22-verification-policy.md) · [结果](../../docs/m1-rep-22-act2-0-results.md) · [外置资产索引](external-index.json)
