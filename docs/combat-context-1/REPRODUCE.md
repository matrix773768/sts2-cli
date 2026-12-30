# 重算与交接

## 查看结果

在仓库根使用 Python 3.10 和 NumPy，第一条只读取轻量交接材料，另一条还逐件核对当前机器的封存原件。

```powershell
python -B -X utf8 experiments/combat-context-1/readback.py
python -B -X utf8 experiments/combat-context-1/readback.py --archive --full
```

同级资产库中 `../sts2-assets/experiment-logs/combat-context-1/run01` 是本次研究根目录，旁边是 jobs 和交接包 COMBAT-CONTEXT-1-HANDOFF.zip。原始重件不进 Git。闭合凭据 closed.json 给出 inventory.gz 与轻量 ZIP 的字节数和摘要。逐件清单包含 jobs 和 run01 的原件，清单自身及之后的闭合凭据除外。封存后仅可只读，旧封存不重开。全新实验要使用不同的输出目录，不能在这个目录重跑。研究基点 df802e10b1ede744875c7f0d0120a86fd7830ac9。

## 构建、训练和冷加载

实际作业表保留在 [JOBS.csv](JOBS.csv)。脚本使用 Windows 作业对象、独占写锁和本机资源保护。原运行形式为 `python -B -u -X utf8 experiments/combat-context-1/job.py` 后接表中参数。历史构建由 TREE-12 的 hive/unified、DRAW-2 的 bin/e2 和 SEARCH-SHARING-1 的 bin/grid1、grid2、release1、judge1 及各自的 pin.json 约束。编译器、依赖、原权重、冻结版本与 SHA-256 见 start.json、[FREEZE.json](FREEZE.json) 和 [REVIEW.json](REVIEW.json)。生成 Rust 文件和命令在 bin 各版本中。主机使用 CPU 训练，依赖原项目 Python 工具、NumPy、orjson 和 PyTorch。

下列片段说明在新建且已完成启动校验的研究目录中的执行顺序。job 管理命令使用原基点及其依赖，不能通过切换主工作区历史版本执行。

```powershell
$job = 'experiments/combat-context-1/job.py'
python -B -u -X utf8 $job intake e
python -B -u -X utf8 $job intake t
python -B -u -X utf8 $job builder view2
python -B -u -X utf8 $job stream
python -B -u -X utf8 $job traincx group base
python -B -u -X utf8 $job traincx extra sweep
python -B -u -X utf8 $job sendcx plan t
python -B -u -X utf8 $job sendcx t second
python -B -u -X utf8 $job scores t second
```

- data/train.npz 存特征与损失侧标签，data/train.json 存摘要和有效规模。model/group.json 存五种架构及两组权重，model/extra.json 中另取 nomap 和 noaux。额外重复训练的 V3 与 V4Δ 不当成新种子。NET 权重在本轮资产区独立保存。推理进程以白名单内容启动，冷加载路径在 sendcx、blind 和 network.rs。
- orders 保存每侧、轮换、预算的来源与目标索引，receipts/locked 为每根预测、输入摘要及先于评分的 commit.json，results/locked.gz 保存逐臂、稀疏和行动证据。字段名见 scores.py。原始后继在 SEARCH-SHARING-1 的 run01/grid，文件摘要在 [SOURCES.csv](SOURCES.csv)。未使用 ROLLOUT-1 的标签和战斗记录。
- live/trial 和 live/inverse 分别是第一次和反序的完整根搜索。逆序目录也含调参世界，键与正式复测完全分开，以 sample.json 为唯一分母。grid/ref 是重建参照。choices.json 列出首段和列基号。judge 目录按每四列一个文件保存逐路径结算，again 反序复验。native 的 main、reverse 和 cold 分别是整战、反序和原始动作带重放。
- 每个完整菜单可以按 [DECISIONS.csv](DECISIONS.csv) 的 key 查回。真实搜索按原菜单索引绑定，稀疏对照用完整序列对应回原槽。强续战列的原始顺序为结算前生命、实付、动作数、决策数、随机事件数、药水数、轨迹摘要、时间和可选验证轨迹。
- 复测冻结后追加的审计和统计程序不向策略传入新信息。独立读者复算 PAIRS 与 ONLINE 的供体区间。模型的离线冷载和隐藏顺序复验均在封存前完成。未见目标上的明细可用 TARGET 重算主要比较。

## 复测后附加核对

**构建时区分两版。** bin/local 是预锁的 H 原件。启用 CX1 的情况下不要将该版本用于 M。单独的 bin/mguard 从原件生成，只在具有 H 状态池时调用新增模块。使用原 H 程序复现实验时，入口限定在冻结样本的 H 范围。跨表示回归使用带检查版本。二者不改原项目可执行程序。

```powershell
python -B -u -X utf8 $job mguardcx build mguard
python -B -u -X utf8 $job coldcx m mguard
python -B -u -X utf8 $job mguardcx h mguard
```

- sidecx 在 post.json 另登记所有自然首次分歧，再按 run、audit 顺序复价。explain 与原 judge 独立，首段之后重新规划。没有对主分母增补或换样。
- recover2 来自原 grid2 的固定代码，使用 rebuildcx build recover2、run recover2、table 重建 8 根。BINDINGS 里的每步按顺序为绑定索引、卡或操作、目标、当下费用、执行前能量、格挡、停止原因和待处理量。SOLO 的 charged 为首次展开后累计工作量，used 是这条片段整次独立运行值。mechanismcx 只读既有预测。
- verifycx、checkfeatures、coldcx run、integrity 负责原始数据复算、特征及冷复演，readback 独立核对轻量统计和归档。JOBS 中非零退出行保留作故障审计，无需重制造成异常的历史版本。
