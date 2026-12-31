# 复核与复用

仓库基点与实际冻结清单见 [FROZEN](FROZEN.json)。以当时的 Windows 机器、原模拟器、权重、工具链和 Python 3.10 环境为前提。轻包只有两棵文本目录，不替代原生依赖、历史许可材料或规则库。使用仓库现有 orjson、numpy 与 CPU Torch。原始任务书以 Downloads 中 COMBAT-FRONTIER-5.zip 的 SHA256SUMS 和 W/inputs.json 绑定。

- W 是仓库同级 `combat-frontier-5`，H 是同级 `sts2-assets/experiment-logs/combat-frontier-5/run01`。重件和额外 CLI 检查有四份独立只读索引，见 [CLOSED](CLOSED.json)。每处 evidence.sha256 覆盖除索引和自身闭合标志外的文件。
- W/first、repeat、tries1 保存初次复跑，bench1、cases 是开发先导和 F4，survey 是 75 场开发提案对照。paired、rebuilt 为锁定两轮。每场 r 是离线 P-ref，c 为兼容，p 为 Probe，s 为同进程切回。review、review_cold 是独立复演，cuts 为直接提交。H 下的订单文件以 -order.json 结尾，记录实际时序，build/run2、clean/cold1 保存源码、参数、日志与新程序。
- 原始支出和 P 统计保持分离。所有第三方权重及原件留在本机。轻包位置为仓库同级 `CombatLab25/COMBAT-FRONTIER-5-LIGHT.zip`，同名 .zip.sha256 与包内 SHA256SUMS 用于校验。复验需要原机资产。

## 已封存结果只读复核

从仓库根目录运行。保证没有设置 F5_REPLAY。第一条验证重件可能需要数十秒。

```powershell
Set-Location -LiteralPath experiments/combat-frontier-5
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$env:NUMEXPR_NUM_THREADS = '1'
python -B archive_f5.py check
python -B review_f5.py
python -B archive_f5.py light
```

## 实际运行过的研究入口

在同一工作目录中使用。封存后复验请将 F5_REPLAY 指向新的短标识符，只使用字母、数字和下划线，开头用字母。此环境变量指定新输出命名空间，程序仍从已封存 H 读入程序和物理入口。以下命令在本轮运行过。另用 cli1 命名空间实测了战斗和冷复演。

```powershell
$env:F5_REPLAY = 'myReplay01'
python -B case_f5.py fight w1482Boss single --tag cold1
python -B case_f5.py root w1721Boss explain1 --reserve 1
python -B case_f5.py root w1482Boss explain2 --step 1
python -B case_f5.py root w1721Boss query2 --reserve 2 --tag cold1
python -B case_f5.py force w0831Weak pay1 --reserve 1 --word 7,2,4
python -B case_f5.py force w1481Normal drawstop --word 7 --tag cold1
python -B case_f5.py cold w0642Elite nativeReplay --source rebuilt/c --compare paired/r
python -B case_f5.py cold w0642Elite locate --source paired/p --compare paired/c
```

1. fight 从困难战入口独立出牌，w1482Boss 剩 9 HP。对锁定表的其他 id 使用 `--inputs locked`。
2. root 先自主执行，再按之前已执行的公开动作前缀恢复指定步，提交后继续到终局。`explain.gz` 中 menu 按真实顺序列候选、终点、报价、是否存活、判定简记。conditional 保留条件证据，log.co.local 为 H/F 细节，log.f5.trace 为付费边、绑定、后继和截断。命令使用原子步号，见 DECISIONS。w1482Boss 第 1 步可见 92 条路线，承诺 4、1、1。
3. force 仅接受生成器已有完整路径或已登记的揭晓触发前缀。第一个例子在 3 步后重新交权，第二个在第 1 步抽牌后即交权。默认后续兼容，`--resume 1` 切换后续 Probe。`fixed.gz` 严格标为离线干预。诊断运行不能充当闭环验收。
4. cold 读两份已存原件，重跑原生验证、报价检查与首次差异定位。示例分别无差异、以及第 2 步尝试数 107 对 117。要查看后一根，用 `root w0642Elite` 加新输出名与 `--inputs locked --step 2 --reserve 1`。若比较在更早处已经分流，先按共同前缀定位，勿将后续差异重复计数。

## 构建和复跑顺序

在已有 H2 源码与锁定依赖的条件下，用新的 F5_REPLAY 空间和唯一的新构建名执行 `python -B build5.py cold2`。cold 开头使用独立 clean 目标目录。随后可向上面的战斗命令传 `--tag cold2`。构建器对路径独占，不能覆写旧标签。物理运行器 `host5.Host` 和报价模块 `exchange5.py` 与离线实验管理、复验脚本分开。F5_REPLAY 只用于新的构建、诊断与复查，不会放开原封存目录。整套原始采集需在具备相同基点及资产布局的新隔离副本中复建。

本轮原始顺序如下，保留命令用于核对，禁止在原封存位置重复写入。

- `hub5.py` 做初始核对，`reference5.py first` 与 `reference5.py repeat` 恢复两次 P。`build5.py run2` 后执行 `drive5.py pack pilot` 和 `drive5.py tries1 pilot run2 c`。开发使用 `drive5.py pack dev` 与 `drive5.py survey dev run2 cp`。
- `drive5.pack` 按 H/debug.gz 的顺序固定先导，首两项为 pilot，同格后续样本按原清单。`dual5.py bench1 debug run2 full` 后用 `audit_f5.py bench1 crp test_b` 复演。F4 用 `drive5.py pack history`、`dual5.py cases history run2 full` 和 `audit_f5.py cases crp history_a`。
- 完成先导后运行 `freeze_f5.py`。主轮 `dual5.py paired locked run2 full`，独立 `audit_f5.py paired rcp review`。冷建 `build5.py cold1`，再跑 `dual5.py rebuilt locked cold1 full` 及 `audit_f5.py rebuilt cp review_cold`。这两轮按冻结输入，不允许更换失败入口。
- `cuts_f5.py cuts 32` 直接截取全部提交。`case_f5.py worlds w1481Normal perm1` 与 `case_f5.py worlds w1482Boss perm2 --reserve 1` 对应两项隐藏置换。`fault_f5.py`、`probe_f5.py`、`limits_f5.py`、`results_f5.py`、`mechanisms_f5.py` 汇总不同层级的证据。只读可单独用 `contrast_f5.py paired cs` 查看首次不一致，无差异不输出。
- `review_f5.py` 独立复读。归档程序按 inputs、seal、check、pack、light、staged 顺序校验。闭合后任何重新研究均须另选输出名。重作业实际启动要求接电、十进制盘余大于 75 GB，降到 72 GB 即停，70 GB 为硬底线。封存前约 99.17 GB，未清理旧资产。
