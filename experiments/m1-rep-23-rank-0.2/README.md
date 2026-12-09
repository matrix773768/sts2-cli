# REP-23-RANK-0.2

配对原生条件键，核对独立证据，在冻结结果上回放自适应预算。所有路径从仓库根执行，外置证据位于相邻的 `sts2-assets/experiment-logs/rep23-rank-0.2`。

[合同](../../docs/m1-rep-23-rank-0.2-contract.md) · [结果](../../docs/m1-rep-23-rank-0.2-results.md) · [归档](archive.json) · [证据索引](external-index.json)

```powershell
$entry = 'experiments/m1-rep-23-rank-0.2/run.py'
$deadline = (Get-Date).AddMinutes(70).ToString('o')
python $entry replay-opener build_open --minutes 15 --deadline $deadline
python $entry replay-panel panel --minutes 5 --deadline $deadline
python $entry replay-pilot sample --minutes 10 --deadline $deadline -- pilot replay-panel replay-opener --workers 3
python $entry replay-formal sample --minutes 25 --deadline $deadline -- formal replay-panel replay-opener --pilot replay-pilot --workers 12
python $entry replay-reference reference --minutes 14 --deadline $deadline -- replay-panel --workers 6
python $entry replay-pilot-stats compare --minutes 5 --deadline $deadline -- replay-pilot
python $entry replay-panel-stats compare --minutes 6 --deadline $deadline -- replay-formal --independent replay-reference
python $entry replay-K64 adaptive --minutes 6 --deadline $deadline -- --repeats 192
python $entry replay-coupled-adaptive adaptive --minutes 9 --deadline $deadline -- --formal replay-formal --repeats 192
python experiments/m1-rep-23-rank-0.2/verify.py --verify
```

开局检查器是与收集器隔离的只读程序。实验计划含每个遭遇、区块、全部八个键及预封槽。运行按菜单保存实际置换、四分支开局实例号、选择位置、紧凑结算和同键独立证明。复用发生于同菜单、同合法候选、同完整原生条件键，证据逐对象对照。采样器的快照包含隐私牌序，仅限离线实验进程读取。

若正式清单含技术未决，用 `python $entry replay-recovery recover --minutes 10 --deadline $deadline -- replay-formal`。恢复从原键同块重试，仍失败时按事前封存次序替换同遭遇的整个区块。用恢复后的运行 ID 统计，并将两个清单一同归档。

`compare` 的房型维依次为普通、精英、综合，臂维依次为 Native、Coupled。候选对顺序为 0–1、0–2、0–3、1–2、1–3、2–3。 `opening` 的第三维为加牌相互比较、跳过与加牌，末维是原实例首手重合、按公开卡牌签名首手重合、可比原实例对保持同序的比例。统计和回放 JSON 保留各菜单明细、分折结果与成本估计。全量 HASH 校验直接使用 `verify.py --verify`，重封新镜像先传入该镜像的 `--pilot`、`--formal` 与成功或诊断运行的 `--windows` 名单。
