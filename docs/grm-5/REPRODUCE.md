# 复算、断点与回放

## 轻量核验

在仓库 `docs/grm-5` 下执行。Python 3.10 以上。前 3 项验证原件和工程夹具，末项按清单核对整个轻量目录和主结果、分组、独立计分表。原始夹具的满分不能作为本轮实验结果。

```powershell
python -B -X utf8 verify.py
python -B -X utf8 kit/test_contract.py
python -B -X utf8 kit/check_pairs.py kit/fixture.json kit/fixture.jsonl
python -B -X utf8 offline.py
```

## 本地复算

本机实验根目录是与 `sts2-rep` 同级的 `GRM-5`。父版 `GRM-4` 与 `sts2-assets/experiment-logs/grm-4/main` 保持不变。外置根目录 `sts2-assets/experiment-logs/grm-5/main` 保管父接口快照、逐题资料和所有权重。应同时保留轻包 `GRM-5-light.zip`、其 SHA-256 与整份外置目录。移动时保持相对布局。标准库入口可只检验外置数据的大小与哈希，无需加载权重。

在 `GRM-5` 下执行以下只读命令。完整实验使用 Python 3.10.11、NumPy 2.2.6、orjson 3.11.9、PyTorch 2.12.0+cu130，Windows x64。脚本在进程内设置缓存路径与线程数。

```powershell
$py = (Resolve-Path ../rep3e-build/venv/Scripts/python.exe).Path
python -B -X utf8 offline.py --external ../sts2-assets/experiment-logs/grm-5/main --zip
& $py -B -X utf8 trace5.py DV 4 0 64
python -B -X utf8 recheck.py
```

回放参数为臂、主问题行号、种子下标和调用预算。行号等于 4 × 组号加侧序，序号依次为必变左、必变右、不变左、不变右。种子与行号从 0 开始。例如 `trace5.py DV 148 0 64` 复演 ACT 成功组 37 的第一侧，`trace5.py DV 4 0 64` 复演失败组 1 的第一侧。`trace5.py` 用已保存的动作序列和真实返回重放客观记录，不调用挑战集。`recheck.py` 逐臂从压缩长表重读 K64 主量，直接预测臂使用 K0。全量末权重冷载和按预算独立计分已由 `cold5.py` 与 `paircheck.py` 在封存前完成。仓库不含重资产，缺件时只能复核轻表。

## 生产和恢复记录

以下是生产顺序。复刻须在单独空白工作区中以相同父版布局执行。避免把原始封存、已生成的计划、状态、表格或权重当作新实验的空目录。各步骤只写自己的目录，已存在的 SEAL 会拒绝生产命令。原始起时仅为本次记账基准。`design.json` 与 `design-patch.json` 作为冻结生成合同原样带入，生产前保留父版与正式配置。L6 题库的随机数仅用于最初封存，不能用新随机题冒充原题。精确复核使用原始 split 与外置 sealed 目录，不要重开挑战。

```powershell
python -B -X utf8 base5.py
& $py -B -X utf8 parent5.py
& $py -B -X utf8 pilot5.py
python -B -X utf8 split5.py
python -B -X utf8 lock5.py
foreach ($arm in 'DV','DH','CV','CH') { & $py -B -X utf8 train5.py $arm }
& $py -B -X utf8 sealtrain.py
foreach ($arm in 'DV','DH','CV','CH','NV','NH') { & $py -B -X utf8 blind.py $arm }
python -B -X utf8 independent.py
& $py -B -X utf8 negatives.py
& $py -B -X utf8 references.py
foreach ($arm in 'DV','DH','CV','CH','NV','NH') {
  python -B -X utf8 paircheck.py $arm
  & $py -B -X utf8 cold5.py $arm
}
python -B -X utf8 rates.py
python -B -X utf8 controls.py
python -B -X utf8 paths5.py
python -B -X utf8 audit5.py
python -B -X utf8 panels5.py
python -B -X utf8 retention5.py
& $py -B -X utf8 cases5.py
python -B -X utf8 figures.py
python -B -X utf8 recheck.py
```

离线统计脚本中，`panels5.py` 只读已存分数和实际调用表，`retention5.py` 只读预留回溯题和既有开发日志。`paths5.py` 在受限的符号语法中匹配主面板成功路径。`powercheck.py` 重做 CH 冷载并和原表比对。本轮使用 `close.py` 在报告齐备后校验和封存，其中固定了这次计划、权重、暂停记录和供电事件的身份，不适用于对新实验直接封存。上述命令是本次配方，不能产生相同的时钟、独立挑战和机器摘要。当前仓库 HEAD 已包含本次提交，复刻需使用隔离的原始基点。

实际运行四个独立训练进程，NV 与 NH 跟随同输入 D 臂，不能另起 N 训练。参考命令按串行给出。`state` 记录各阶段原子状态。训练中断时在未封存的原工作区重新运行对应 `train5.py` 命令，逐块验证配套检查点指纹、复习比例与课程计数。优化器、权重、随机状态、更新计数和流位置均保存。流按级、块和步号确定性派生。遇到指纹不符会停止，不会覆盖原件。`sealtrain.py` 恢复每臂起点及第 256 步，冷态逐块重走 512 步，包含撤除部分示范的配对采样。表中 resume 记录参数指纹和输入序列检查，不能据此声称所有中间检查点均已重走。

## 清单

- `curriculum` 只供训练和开发。`training-records` 留存经独立验证的训练域参考操作，不含盲测或挑战记录。`sealed` 的原始题和参考答案只供验收。
- `train/臂/L级/u步数.pt` 为完整检查点，`end.json` 指向有效末点。权重摘要见仓库 `weights.json`。`test/臂` 按主测、干预、迁移、回溯和挑战分开压缩。`long/臂` 保存独立原包计分的清单、逐侧 JSONL 压缩长表，解压后可用原 `kit/check_pairs.py` 复算。
- `tables` 包括主表、分组、种子、区间、预算、迁移、访问类型、剂量回溯、阶段和设备记录。`MANIFEST.json` 仅记录相对文件名、长度和摘要。L6 仓库内只保留方法、校验摘要和汇总，严禁将其原题或答案转入后续学习。原始作业登记由外置 `sealed/private-jobs.jsonl` 保存，公开 `jobs-public.jsonl` 只含脱敏后的复核错误说明。`PAUSE.json` 与 `RESUMED.json` 是历史收据，旧 PID 不再有效。
