# 本地复核与复跑

以下 PowerShell 在 sts2-rep 仓库根执行。原始包和结果包均保留在本机，正式资料只读。主工作区 Git 只收录 experiments/combat-tree-4 与 docs/combat-tree-4 下的轻量文件。完整运行目录位于相邻资产库 sts2-assets/experiment-logs/combat-tree-4/run01。COMBAT-TREE-4-results.zip 放在仓库的上一级，内含索引、证据和学生最终权重。四轮逐轮权重均留在独立运行目录。

## 已封存运行的只读检查

```powershell
$u = 'experiments/combat-tree-4'
$r = '../sts2-assets/experiment-logs/combat-tree-4/run01'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
python -B "$u/seal4.py" verify
python -B "$r/kit/test4.py" --field docs/combat-nnue-5/FIELD.csv
python -B "$r/kit/control4.py" "$r/checks/plans.jsonl" "$r/checks/outcomes.jsonl"
python -B "$r/kit/paired4.py" math "$r/lock/test.csv" "$r/score/test.csv" G:D Glegacy:D M0:D Fd:D E58:D E58:S M50:S Ftree:S G:E58
python -B "$r/kit/paired4.py" native "$r/lock/native.csv" "$r/score/native.csv" E58:S M50:S r:S P:S
```

Weak 用相同数学命令，将 test.csv 换成 weak.csv。单独冷载最终权重可用以下命令。只看末行可见非终局帧数和预测纳秒数。

```powershell
$b = '../sts2-assets/experiment-logs/combat-nnue-5/run01'
& "$b/cold/cpu1/cold.exe" "$r/weights/aJ51/model.bin" 0 "$r/set01/0.bin" | Select-Object -Last 1
```

## 再生产顺序

需保留原本地依赖、研究许可、Python 3.10 环境、原 Rust 工具链、PyTorch 2.12.0+cu130 和独立 GPU 训练环境。使用基点 1ec238676649 的独立本地副本并置入本轮代码。启动脚本校验该基点。选择新的 TREE4_RUN 名，输出为新槽目录与其中 tables。不要在 run01 上继续生产。代码根据当时的工作时钟作一次开发校准，复跑时性能和 GPU 浮点可能略有变化。若开发选择或预算改变，硬编码的本轮 J、50 与模型槽断言会阻止套用原验收解释，此时应按独立新实验处理。原始复核以封存权重及已锁清单为准。

```powershell
$env:TREE4_RUN = 'replica01'
$u = 'experiments/combat-tree-4'
$py = '../rep3e-build/venv/Scripts/python.exe'
$z = Join-Path $HOME 'Downloads/COMBAT-TREE-4.zip'
python -B "$u/env4.py" $z
python "$u/job4.py" roles4
python "$u/job4.py" build4 v1
python "$u/job4.py" runner4 v1 pilotB 24
python "$u/job4.py" collect4 cvpilot v1 cv01
python "$u/job4.py" collect4 collect v1 fit01 8192 6 16
python "$u/job4.py" data4 pack benchdata 256
python "$u/job4.py" data4 replay
& $py "$u/job4.py" train4 benchdata FRQ 51 pilot 2 .00025
python "$u/design4.py"
python "$u/job4.py" fork4 branches 32
python "$u/job4.py" data4 pack set01 8192
python "$u/agenda4.py"
& $py "$u/job4.py" train4 set01 FRVQJTK '51,173' a 4 .00025
python "$u/job4.py" screen4
python "$u/job4.py" panel4 diag01 8
python "$u/job4.py" match4 define snapshots
python "$u/job4.py" case4
python "$u/job4.py" match4 migrate
python "$u/job4.py" physical4 live later
python "$u/job4.py" score4 test weak native
& $py "$u/job4.py" cold4
python "$u/job4.py" replay4 physical math population
python "$u/job4.py" verify4
python "$u/job4.py" journey4 test weak
python "$u/job4.py" diff4 first
python "$u/job4.py" diff4 path
python "$u/job4.py" prices4 diag01 branches
python "$u/job4.py" effects4
python "$u/job4.py" risk4
python "$u/job4.py" cross4
python "$u/intervals4.py"
```

以上为可串行执行顺序。原次先导后根据可用 FIT 池启动 E58 生产，其间利用已完成块做小训练和独立分叉，在完整训练前锁定设计和损失。开发整战决定主学生，开发复价未反馈选模。原封存只在本次 run01 执行一次 create、verify、index。禁止对副本自动晋级。

## 查证路径

- start.json、roles.json、design.json、before-training.json、selection.json、lock.json 为开始、权限、生产、训练、开发选择与迁移锁。lock/*.csv 提供预定世界、入口、条件和链。weights/aJ51 与 aJ173 为两条主链，模型序号由 lock.models 顺序加 5 得出。训练源、14 个模型摘要及冷载差分可查 [COLD.csv](COLD.csv)。
- fit01/plan.gz 给出顺序与票。第 k 场存于从 k 向下取 16 整数倍的块。T 逐片段，H 根和公开状态，A 候选，P 首揭晓律，L 弱续策，B 终局。set01 每 256 战一个索引块，二进制特征可从已提交的 data4 脚本与旧 net3 重建。F 与强监督只在相同终点分开。
- test-pre、weak-pre 保存迁移前同树重排与自主报价。test 和 weak 的文件编号为 4 × 入口编号 + 条件编号。games 保留各自真实连续行动，grid 只保存分歧时的两条交叉轨迹。journey 记录冻结教师沿途公开状态，refs 映射回原战斗。GAP 表的 fixed 列为分歧消除数，mode=fixed 表示固定拓扑，kept 表示持续分歧。
- branches 与 diag01 分别保留 4+4 和 8+8 复价。score/*-raw2.gz 为逐候选汇总。价差以同根 E58 首选为基准，wrong 只统计两边方向都非零时的反向项。DEV-RANK 的 changed 是相对 E58 的首选差异。组内票可配对，不能当成独立世界。
- native、later 为原生轨迹。checks 包含独立标签、重放、输入摘要和跨读者检查。score 三份 JSON 由随包读者给出。jobs 保留计时、资源及失败。closed.json 为不自包含的最终索引。
