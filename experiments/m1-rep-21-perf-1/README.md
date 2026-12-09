# REP-21-PERF-1 可选研究入口

从 `sts2-rep` 的根目录运行。每个 ID 使用 `sts2-assets/experiment-logs/rep21-perf-1/<ID>` 下的独占目录。正式策略配置继续指向原 Release 产物。Python 原生工作者用项目 CPU Python，库存用已有 CUDA Python。所有命令可加 `--deadline <带时区截止时间>`。

```powershell
$entry = 'experiments/m1-rep-21-perf-1/bench.py'
$cuda = '../rep3e-build/venv/Scripts/python.exe'
python $entry local-proof native-build
python $entry local-search native-search
python $entry local-run native-run
python $entry local-dupes native-duplicates
python $entry proof-negatives negative local-proof
python $entry old-build trial build original none 6
python $entry fast-build trial build cache local-proof 6
python $entry old-meters trial build baseline-meters local-proof 6
python $entry fast-meters trial build cache-meters local-proof 6
python $entry battle-base trial battle original none 6
python $entry battle-off trial battle search-off local-search 6
python $entry battle-on trial battle search-on local-search 6
python $entry battle-dupes trial battle duplicates local-dupes 2 24
python $entry battle-actor-check trial battle actor-check local-search 2 12
python $entry official-base trial run original none 8
python $entry official-off trial run search-off local-run 8
& $cuda $entry local-inventory relabel all
& $cuda $entry next-relabel relabel reuse local-inventory latest cuda
& $cuda $entry checkpoint-relabel relabel reuse local-inventory checkpoints/rep20-outer-3/first/step-24576.pt cuda
& $cuda $entry same-weights relabel reuse local-inventory latest cuda checkpoint-relabel
```

`trial` 数字参数依次是工作器数和可选的固定名单前缀长度。RUN 复测仅运行 Official 臂。`relabel reuse` 从指定归档读取 L1，使用 `best`、`latest` 或 `sts2-assets` 目录下的相对 `.pt` 路径生成 L2/L3。显式权重需包含兼容 BV64-PROGRESS 的单臂或多臂检查点。末尾可选参数是此前 `reuse` 的输出 ID，L1、权重及模型合同相同的 L2 可以直接读取。源收据和当前归档指纹均复验。公开合同变化后应另建新库存，已有 L0 和曾产出的 L1/L2 由各自指纹保留。

L3 目录中的 `labels-train.json` 引用新训练张量及已核验的监督记录。可通过 `op_model.Panel("train", device, metadata=True, manifest_path=path)` 显式加载，沿用训练端现有的多分片索引与目标接口。

在其他研究生产入口中，可用 `proof_adapter.NativeBuildProof(open_pin(artifact["binary"]))` 显式替换 `StandardLab.check`，替换前关闭原证明器。`artifact.json` 须来自 `native-build`。`meters=True` 时调用者每 Query 可以取走并清空 `receipts`，默认关闭计数旁表。原 `StandardLab` 初始化仍用原验证器。

### O96 根内 Actor 缓存对照

```powershell
python $entry local-memo-battle native-actor-battle
python $entry local-memo-run native-actor-run
python $entry memo-battle-check trial battle memo-shadow local-memo-battle 6
python $entry memo-battle-baseline trial battle search-off local-memo-battle 6
python $entry memo-battle-measure trial battle memo-on local-memo-battle 6
python $entry memo-battle-count trial battle memo-metered local-memo-battle 6
python $entry memo-official-baseline trial run search-off local-memo-run 8
python $entry memo-official-measure trial run memo-on local-memo-run 8
```

`memo-shadow` 在每次缓存命中时重新执行前向并逐位比较，`memo-metered` 记录真实前向数和缓存耗时。无插桩执行窗用 `search-off` 和 `memo-on` 比较，两者从同一二进制启动。开关仅用于显式隔离的研究运行。

`python experiments/m1-rep-21-perf-1/report_perf1.py --verify` 核对总账和外置文件指纹。外置资产存于相邻 `sts2-assets/experiment-logs/rep21-perf-1`，包括 Windows Job 收据、原生计数、逐项独立核验结果、源文件快照、可执行文件及库存数据。

[性能合同](../../docs/m1-rep-21-perf-1-contract.md) · [最终报告](../../docs/m1-rep-21-perf-1-results.md) · [归档身份](archive.json) · [测量总账](summary.json) · [外置资产索引](external-index.json) · [原面板](../m1-rep-21-perf-0/panels.json)
