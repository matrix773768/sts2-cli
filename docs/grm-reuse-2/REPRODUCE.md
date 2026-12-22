# 复核、封存和恢复

[报告](REPORT.md) · [研究计划](plan.json) · [冻结规格](STUDY.md) · [成本](COST.md) · [阶段事件](events.jsonl) · [分片进度](progress.jsonl) · [资源](resources.json)

## 开发、封口与验证时间线

本地日期 2026-12-22，UTC+8，父提交 `031c6d8cd3b9937a9a2ae7ff44732641684a3c79`，沿用分支 `research/m1-rep-9d2a`。原先两处未跟踪 BV9 目录保持原样。入口 [原文](handoff/START-HERE.md)，原压缩包 SHA-256 为 `877544d10f8f674e5d211d339d44e6fc9c609e2dcf057466466767d1e177c0ac`。原文件摘要和机器基线见 [baseline.json](baseline.json)，随包自测 12 项通过，见 [回执](check-out.txt)。父研究轻量回读见 [记录](offline-out.txt)。

|本地时间|动作和留证|
|---|---|
|13:56:27|开始，核查项目约定、历史冻结和父研究。保留磁盘 100 GB，内部提前至 112 GB 停发|
|14:00:10|[分域名单、随机承诺、嵌套前缀](roster.json) 固定，含 [方案](PROTOCOL.md) 摘要|
|14:09:23|[先导](pilot.json) 完成，四个根，短训练与两项小闭环，未据成绩选档|
|14:10:05|[锁档](plan.json) L+，固定三种学习截点、候选量和预算|
|14:11:42|[开发材料和代码](development.json) 锁定。D 与 E 分别在 14:13:51、14:15:24 完成训练进程|
|14:15:28–14:16:10|32 环境开发，D 的 32、64、96 棵依次为 26.52%、27.05%、27.23%，E 为 39.82%、41.32%、41.87%。[选择记录](selection.json) 同取 96|
|14:16:44|[正式冻结](freeze.json) 固定代码、权重、判据、身份。核对当时三项验收尚未生成公开题面|
|14:16:52–14:17:52|生成验收材料、建立本地库，独立发题端写 [交接承诺](delivered.json) 和主清单|
|14:18:09–14:18:11|主测第一分片计划内停在 1/48，原块通过摘要检查后原身份接续，两分片各完成 48|
|14:23:21|[主测及两小面板全部封口](submission.json)，当时计分目录尚不存在|
|14:23:27–14:23:51|统一开启独立评分，连接私有真值，获得 [主统计](unblind.json)，后与随包工具比对|
|14:24:49|三面板独立数值核对均完成，后续继续复核库、派发和排序|
|14:28:23|全部冷载逆序复演通过，随后独立计时、撰写及打包，终点见资源回执|

## 对照实现与实际隔离

生成、教学、训练、作答、评分、审计分脚本分进程分文件。生成根与 128 行检查只在外置私有材料中。主作答仅取公开行、同分随机量、题号、本地模型和上层权重，题号只用于连接。交接文件可含私有摘要和环境名，无法由此直接读取标签。连续教学按时间前缀先算好各次证据快照，作答只取当前阶段。主动观测通过独立进程限制每法每题 12 次且不可重复。操作系统账户和磁盘共用，隔离依赖代码、进程边界与文件摘要，未做账户权限隔离。封口后计时脚本会读评分作比对，绝不回流。

- [先导](pilot.py) 在新材料上调用冻结的父实现对照本地 MLP、库及 B/H 八条前缀。五列缩小域独立枚举 34,350 条编辑边、3,750 个搭配和 18,750 个完整式，检查队列、首次相容和 35 个路别前缀。包含同分、跳重、空路、尾块、错误相容停止、伪造私有字段、逆序、冲突隔离和未来标签检查。
- [独立数值实现](reference.py) 和 [全量复核](verify.py) 重建语法、公开值与私有值，逐题重算所有已付费项、首次命中、正确行数、三预算、重复及非法编号。主测实际 565,248 份作答和 41,976,277 次验证，连续 13,312 份和 941,180 次。主动面板复验全部矩阵、12,288 次揭晓和消去次序。独立实现同题重复的公式可共享重算数值，核账按原每臂的实际调用次数。无语法失败、技术未决或临时换题。
- [教学及构造核对](knowledge.py) 复核 128 个验收环境的公开解释与投票，连续块逐段核对前缀。[独立调度](dispatch_audit.py) 从封存的短名单、出价和次序重建全部主测派发。[排序抽查](rankcheck.py) 每主环境一题，独立全排 384 张表，另以 NumPy 复算 1,344 批树打分。打分特征沿用冻结描述器。训练集中每环境抽一题核对三路所有付费标签。这两项为抽查，和全量判分、全量冷载覆盖分开报告。
- 冷载重新读取所有模型和题目，主测两分片各自逆环境、逆题序。主动每环境逆题，连续保持教学时间顺序而阶段内逆题。主测 96/96、主动 16/16、连续 16/16 均比较全部非时钟数组，含每次验证编号、所在队和顺序或主动预测矩阵及逐行请求。记录见 [分片一](main-cold-0.json)、[分片二](main-cold-1.json)、[主测证据](verified-main0.json)、[观测证据](verified-active0.json)、[连续证据](verified-stream0.json)。
- [本地独立统计](stats.py) 先计算，再由原工具核对 [K8](paired-K8.json)、[K32](paired-K32.json)、[K128](paired-K128.json) 的配对数、未决、改对改错、点估计、上下界、区间与判定。工具不代替真值复验。

**与原规格的选择和补充**　主档、两小面板、七身份、主阈值均无缩量或事后调整。改写限单节点变化或角色重绑，未叠加两类编辑。D、E 各 3 个训练前缀，R 共享 E 的队内排序，B/H 物理复用。训练曝光、证据密度和队列宽度的差异见 [方法](METHOD.md)。计时发现首题冷开销混入原暖态 R，留存原值，在同一名单显式预热重测。另按已记录的请求回放揭晓开销。两项补充均未增加验收题、取新标签或调参。

## 复算入口

在 `docs/grm-reuse-2` 或解压后的轻量包中执行。第一条只需 Python 标准库。第二条需要 NumPy，重算三面板统计、核对 1,133 行主表及七个数值案例。不要启用 Python 的优化开关，检查使用断言。外置路径按本机工作区布局。

```powershell
python -B -X utf8 offline.py
python -B -X utf8 offline.py --summary
```

`main.npz` 的数组 data 依次是环境、题、物理臂、四值，包括首个相容名次、128 行正确数、是否同生成编号、技术未决。0 名次表示未提交。`arms` 为物理臂名，后缀从零对应登记身份。层号按 I、M、V、U 的顺序。`stream.npz` 每 32 题为一个阶段，顺序 C0、C1。`active.npz` 按随机、分歧保存追加 0 至 12 的存活与成功。辅助面板汇总也由 `offline.py --summary` 复算。

完整外置目录为工作区内 `sts2-assets/experiment-logs/grm-reuse-2/run01`，轻量压缩包和摘要在同级 `release` 目录。下列命令在仓库子目录中运行。随包工具省略输出路径时结果送到终端，不写原件。

```powershell
$asset = (Resolve-Path '../../../sts2-assets/experiment-logs/grm-reuse-2/run01').Path
python -B -X utf8 offline.py --assets $asset
foreach ($k in 8,32,128) {
    python -B -X utf8 handoff/kit/score.py "$asset/private/roster.csv" "$asset/scores/scores-K$k.csv" --tier L+
}
```

[冻结主清单与分数摘要](exports.json) 和 [重资产索引](EXTERNAL.json.gz) 按字节核验。`private` 保留原随机根、真式、兄弟组、独立行与评分清单。`support/public/oracle` 为教学、公开题面、标签池。`model/transition` 为每环境权重和连续证据。`exposure/trees` 为训练提议、标签、上层权重与三个前缀。`pred/scores/proof/knowledge` 为逐步轨迹、评分、复核与归属。每块 .npz 有独立 .ok。外置部分不进 Git，轻量包用户可独立复算统计与案例，无法离线重放所有原始候选。

## 本机恢复

在仓库 `docs/grm-reuse-2` 运行下列命令。实际环境为 Windows x64、CPython 3.12.14、NumPy 2.3.5、SciPy 1.16.3、scikit-learn 1.8.0。使用前轮独立库路径，权重以数值数组保存。原生引擎由 GNU GCC 8.1 以 `-std=c11 -O3 -Wall -Wextra -shared -static-libgcc` 构建，载入前校验冻结 SHA-256。保留原版 DLL 以避免重编译差异。初始教学归纳另用只读的 `grm-reuse-1/run01/native/search.dll`，见 [教学入口](teach.py)。直接复演已存模型时无需重训。

```powershell
$root = (Resolve-Path '../../..').Path
$py = "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
$env:PYTHONPATH = "$root/GRM-REUSE-1/tmp/reference_lib"
$env:PYTHONNOUSERSITE = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$bin = "$root/GRM-REUSE-2/tmp/engine.dll"
if (-not (Test-Path -LiteralPath $bin)) {
    [System.IO.Directory]::CreateDirectory([System.IO.Path]::GetDirectoryName($bin)) | Out-Null
    [System.IO.File]::Copy("$root/sts2-assets/experiment-logs/grm-reuse-2/run01/native/engine.dll", $bin, $false)
}
& $py -B -X utf8 readback.py
```

[readback.py](readback.py) 默认各取名单首环境，先复演全部非计时数组，再从原始数值复核。`--all` 校验全部外置清单并逐一只读复演。工作目录 `GRM-REUSE-2` 为实验副本，`SEAL.json` 存在后禁止再次生产。原工程按环境写临时块、校验、原子落盘，恢复时核对相同冻结身份和 .ok 后复用已完成块。进度表记录原始分片参数，工作器在安全点响应 PAUSE。已完成运行没有待恢复的训练。不得对存档重新发题或覆盖。

## Windows 交付说明

首次封存和仓库回放通过后，Git for Windows 拒收保留设备名 `aux.py`。本地提交与 `GRM-REUSE-2-light-portable.zip` 将该脚本以 `sidepanels.py` 收录，文件内容逐字节相同。首次封存的清单摘要为 `eb1611c074c9081f5591331159f0d50ec301e9952880bba4aba10fa8e3ead408`。外置实验数据、预测、统计和所有冻结代码的内容均不变。初版工作副本与原压缩包保留。Windows 上请用带 portable 的压缩包。

[映射检查](portable.py) 在读取模型前核对初版清单和冻结代码，直接运行 `python -B -X utf8 portable.py` 也可单独核对。`original.json.gz` 保存初版清单、凭据、回放入口及两份文档的原字节。当前回放入口只改模块导入和旧路径核验，仍按相同摘要加载七对权重。历史计划、事件与先导脚本中旧文件名照原样保留，复算与回放使用本页入口。无需改变 Git 的路径安全设置。

Windows 终端回执与随包工具输出保留 CRLF，由目录内的 Git 属性标明行尾规则。初版属性文件一并存入 `original.json.gz`。
