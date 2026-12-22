# 从轻量包复算与本机只读恢复

[主报告](REPORT.md) · [方法](METHOD.md) · [提交前复核记录](verification.json) · [外置清单](EXTERNAL.json.gz) · [本地清单](MANIFEST.json) · [封条](SEAL.json)

## 任意机器上的复算

在解压后的轻量包根目录或本仓库的 `docs/grm-reuse-3` 打开终端。需要 Python 3.10 以上及 NumPy，使用标准解释器，保留 assert。仅核对清单可不装 NumPy。

```powershell
python -B -X utf8 offline.py
python -B -X utf8 offline.py --summary
python -B -X utf8 handoff/kit/check.py
```

[offline.py](offline.py)检查封条、包内文件和所有签名摘要。[selectstats.py](selectstats.py)只用 [main.npz](main.npz) 重建 K8、32、128 的逐组成功、改对改错、按环境区间、逐身份与逐环境表。压缩矩阵的轴顺次为环境、题号、训练身份、E/D/F/G 和记录字段，最后四列分别为首相容位置、私有正确行数、是否等于生成式、技术未决。位置 0 表示直到 128 仍未命中。另有层别、子类、兄弟组及编号。每条记录只保留一次真实提交。

[analysis24.npz](analysis24.npz)保留 R24 每个模型每题的 Brier、基线、语法和幅度等统计，按模型、分析族和去重条件核对。内置算术解码独立核验[案例](cases.json.gz)的公开 24 行、付费次序、停止与私有 128 行。完整权重、全轨迹和其它长度的原始输出需要外置资产。

完整复算交接包数值判据时可导出四个新文件。导出目录须尚不存在。导出按签名前的环境清单和题目顺序重建 roster，核对与原始四份 CSV 的 SHA-256 完全相同。工具的配对结果另与独立方法逐项核对。

```powershell
$dest = Join-Path $env:TEMP ('grm3-' + [guid]::NewGuid().ToString('N'))
python -B -X utf8 offline.py --export $dest
foreach ($k in 8,32,128) {
    python -B -X utf8 handoff/kit/score.py "$dest/roster.csv" "$dest/scores-K$k.csv" --tier L+ --out "$dest/recheck-K$k.json"
}
```

对应封存输出为 [K8](paired-K8.json)、[K32](paired-K32.json) 和 [K128](paired-K128.json)。数值通过与否另受完整性及研究边界约束。

## 本机恢复

在工作区根目录运行。工作区含 `sts2-rep`、`sts2-assets`、`GRM-REUSE-1`、`GRM-REUSE-3` 和既有 CUDA 环境。轻量归档目录只读，工作缓存位于本轮工作副本的 tmp。原生父版、依赖版本、显卡、三棵父树集合及初始保护摘要见[基线](baseline.json)。CPU 侧为独立 Python 3.12.14 和项目原有参考库，训练侧为 CUDA 版 PyTorch 2.12。只在确认来源和封条可信之后加载本机原生库及含优化器的 PyTorch 文件。

```powershell
$cpu = "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
$gpu = (Resolve-Path ./rep3e-build/venv/Scripts/python.exe).Path
$arc = (Resolve-Path ./sts2-rep/docs/grm-reuse-3).Path
$data = (Resolve-Path ./sts2-assets/experiment-logs/grm-reuse-3/run01).Path
$env:PYTHONNOUSERSITE = '1'
$env:PYTHONPATH = (Resolve-Path ./GRM-REUSE-1/tmp/reference_lib).Path
& $cpu -B -X utf8 "$arc/offline.py" --summary --assets $data
& $cpu -B -X utf8 "$arc/readback.py" cpu
$env:PYTHONPATH = ''
& $gpu -B -X utf8 "$arc/readback.py" gpu
```

[只读恢复](readback.py)默认选预锁顺序的第一个独立环境，重跑该环境四臂三身份全部题，逐项对比队列、来源、名次、路别、付费次序、首次相容和隐藏结果。GPU 侧重算该环境所有角色向量和全部独立 R24 查询。两条恢复命令追加 `--full` 可分别覆盖 48 个环境和 45 组分析视图。全量运行需预留相应机器时间，不会更新模型、重选强度或写回封存。原件放在 `sts2-assets/experiment-logs/grm-reuse-3/run01`，同级 `release` 目录提供轻量 ZIP 和校验文件。

## 断点和过程追溯

|对象|依据|含义|
|---|---|---|
|先导与时间|[时钟](clock.json)、[计划](plan.json)、[进度](progress.jsonl)|墙钟和单调时钟保守计时。先导并发与冷载均已计入选档|
|数据|[流承诺](streams.json)、[造数明细](tables/data-books.csv)、[目标题簿](tables/target-book.csv)|外置 private 下保留本轮随机键和独立 roster。通用题的样本和公式分目录绑定|
|预训练|[检查点](tables/checkpoints.csv)、[训练代码](pretrain.py)|pre/pretrain 下身份序号 0 至 2，F、G 各 0 至 8 段。保存完整参数、优化器、CPU 和 CUDA 等随机状态、步数、任务游标、课程与监测历史、归一化方式。学习率由步号与总步数重建|
|目标训练|[适配记录](tables/transfer-cost.csv)、[冻结清单](freeze.json)|adapt/pretrain 下三剂量单独保存适配器、优化器、随机状态及步数。D 另存基础参数，F/G 指向对应第 8 段。零剂量在同身份初始化或预训练端点上加载零输出适配器|
|作答与验证|[双面板封口](submission.json)、[计分](unblind.json)、[运行账](tables/jobs.csv)|pred/main、roles/main、outputs/analysis 是只读作答。scores、verification、trace 保留独立结果。每个大块先以临时文件原子发布，再校验 .ok 摘要|
|异常|[处理记录](resolution.json)、[事件](events.jsonl)|保留首次错误与后续纠正。历史资产只读，本轮封存后禁止生产脚本写入|

[检查点审计](checkpoints3.py)对全部正式状态按清单冷载和摘要比对。每个 F/G 中点用原批次还原下一步，两次独立恢复核对权重、优化器、损失和随机状态，同时与原连续训练的第一步摘要比较。目标训练按剂量独立保存，若中断在未完成的剂量内，最小安全恢复单位是该剂量起点。生产脚本在封存前使用独立的工作路径、阶段锁和已有块校验，已完成的作业没有待续游标。若今后另获授权做新实验，应以新目录引用已核实的状态，不能通过改动封条在原目录续写。
