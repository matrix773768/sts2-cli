# 本机复现

在仓库 `sts2-rep` 根目录运行。依赖 F5 基点 `57f63fa008e7192604845b871e8159718ad48b3d` 的工作区代码、原生工具链、原有权重、TREE8 历史 DEV 物理入口和外置封存。轻量包只包含源码、表、配置和说明。不要把原始入口或权重复制到 Git。

## 只读检查

```powershell
Set-Location -LiteralPath 'experiments/combat-frontier-6'
$env:PYTHONUTF8='1'
$env:PYTHONDONTWRITEBYTECODE='1'
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
python -B archive_f6.py check
python -B archive_f6.py light
python -B review_f6.py
python -B supplement_f6.py
```

`check` 核对 F5 的代码、资产和 F6 两次构建摘要、冻结输入及外置证据树。`light` 按实际文件字节逐个核对交付包。后两个程序独立读记录，分别检查动作与结算、故障注入、报价、补全分解和供体区间。Python 需保留断言。

## 新空间重跑

```powershell
$env:F6_SPACE='repro01'
python -B host_f6.py cold1 smoke pilot CNR
python -B audit_f6.py smoke CNR checks
```

`F6_SPACE` 使用尚未占用的短标识符，每个新复现目录只运行一次。同进程的 C、N、R 分别表示兼容、新菜单、切回。读取封存的 cold1 二进制和固定先导，输出到仓库旁 `combat-frontier-6-repro01` 和 `sts2-assets/experiment-logs/combat-frontier-6/repro01`。仓库和所有历史记录保持只读。`cli1` 留作本轮命令回归。

如需完全重建，在另一个空后缀目录执行以下命令。`cold` 前缀启用专用构建目标。依赖 Cargo 离线环境和原 F5 生成源文件。禁用已封存目录的覆盖写。

```powershell
$env:F6_SPACE='rebuild01'
python -B build_f6.py cold2
python -B host_f6.py cold2 restored compat CNR
python -B audit_f6.py restored CNR checked
```

同样可以在空空间使用 `python -B campaign_f6.py test`、`python -B campaign_f6.py cold` 和 `python -B control_f6.py locked test` 按冻结表原序复跑。前两条在没有该空间构建时取原冻结二进制。分析脚本、写表、登记和封存命令面向原研究目录，复跑不重新冻结、不写入原表。切勿用 `lab_f6.py` 重新初始化原任务。

## 记录入口

- `W` 是仓库旁的 `combat-frontier-6`，`H` 是 `sts2-assets/experiment-logs/combat-frontier-6/run01`。`H/build/beta` 与 `H/clean/cold1` 保留命令、输入清单、构建日志和可执行文件。核对 [FROZEN](FROZEN.json) 与 [CLOSED](CLOSED.json) 可确定代码和证据边界。`H/locked.gz` 只向物理引擎提供自然战斗入口。轻量包位于仓库旁 `CombatLab25/COMBAT-FRONTIER-6-LIGHT.zip`。
- `W/v0`、`tune`、`cal` 分别对应 scout、v1、冻结前校准。`before/C`、`reset/R` 为首尾完整兼容复跑。`roots/J` 与 `rest/J` 保持旧轨迹，`f6.shadow` 为同根新决定，`f6.commit` 为诊断模式实际取的旧决定。`deep/J` 是定向补例。`realized/N` 关闭固定，独立打完整旧入口。
- `W/test`、`cold` 是冻结验收。按臂及 ID 查找 `.gz`，原子序号 `j` 从 0 开始。`result.world.search_log` 中 `f5.commit` 为内置原提名，`f6.offer.words` 为可提交串，`f6.price.evidence` 为条件样本，`f6.commit` 为实际提交。真实执行按 `tape`、`settled[0].actions` 和独立帧交叉核对。`FULL.csv` 的 file 列指定相同轨迹的首个证明臂。TREE-10 单列 `test/T` 与 `treeproof/T`，其路径记录在 `MATCH.csv`。
- `inspect` 保存详细报价，`paired1` 为六类公开根的条件置换和真实规则帧。`facts.gz` 保存指定路线逐动作复演，`pay` 和 `paid` 保存末费支付的执行与验证。`depthAudit.gz` 是抽查的条件世界证据。`tail` 为定向首段接 F5 的 256 条配对实跑。以上诊断均不得接入在线提名。
- `archive_f6.py` 的 `seal`、`pack`、`staged` 分别用于一次性证据封存、生成轻量包、核验暂存区。提交只包含 `experiments/combat-frontier-6` 和 `docs/combat-frontier-6`。
