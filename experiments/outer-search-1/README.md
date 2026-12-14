# OUTER-SEARCH-1 研究入口和复核

[合同](../../docs/outer-search-1-contract.md) · [架构](../../docs/outer-search-1-architecture.md) · [两轮结果](../../docs/outer-search-1-results.md) · [第二项独立检验](../../docs/outer-search-1-relearn.md)

本目录属于研究分支。部署依赖正式局外动作作为基准，不能用这里的评分权重替换正式策略文件。首轮和第二轮的确认开局已经看过。所有策略保留研究身份。外置资产目录为相对仓库根的 `../sts2-assets/experiment-logs/outer-search-1/night01`，封存标志会拒绝新增生产。

## 从仓库根离线检查

```powershell
python -X utf8 experiments/outer-search-1/verify_results.py
python -X utf8 experiments/outer-search-1/test_os1.py
```

第一项只用 Python 3.10 以上的标准库，逐项检查 [清单](results/manifest.json)、两轮同开局矩阵、实结率、未决影响界、精确 McNemar 检验、交互差、分歧分组、跨折选拔、排序分组、候选指纹、资源与退出记录。区间端点保留在比较文件，复核脚本核对点估计。第二项需要 orjson，使用合成公开菜单检验缺投影回退、平分、跨步承诺及重放重置。不要使用 `-O`。

如果本机保留了全部外置证据，可用以下命令追加校验外置收据、压缩物理记录、各层索引和进程记录的 SHA-256。只读检查不会启动模拟器。文件数较多，可能耗时数分钟。

```powershell
python -X utf8 experiments/outer-search-1/verify_results.py ../sts2-assets
```

如果还要复算主比较区间，使用原研究的 NumPy、orjson 和项目运行环境。从本目录运行以下代码，仅使用已提交的矩阵。第二轮读 `end-pairs` 并取第 2 列减第 1 列（索引从 0 开始）。四臂交互差在四列均实结的行上按 `d-b-c+a` 计算。每次固定 20,000 次开局重抽，百分位区间条件于该批实验，未合并模型选择不确定性。

```python
from verify_results import read
from os1_effects import bootstrap

m = read("comparisons/main-pairs")["clear2"]
print(bootstrap([[d - a] for a, b, c, d in m if min(a, d) >= 0]))
```

## 证据位置

| 目录或文件 | 内容 |
|---|---|
| [运行身份](results/start.json)、[空间补充](storage.md) | 版本、策略及后端摘要，起止时刻，100 GB 停止阈值 |
| [先导](results/parity.json)、[开发汇总](results/archive/screen.json)、[开发压缩矩阵](results/archive/development.json.gz) | 48 局原样返回、反例、历史提取计数、各臂胜负和改选 |
| [第一轮选拔](results/stages/chosen.json)、[第一轮冻结](results/locksheets/main.json)、[封存](results/main-sealed.json) | 保留规则、分配、第一轮归档与转训练边界 |
| [四臂比较](results/comparisons/main.json)、[第一轮分组](results/comparisons/main-slices.json) | 00、10、01、11。候选预设见[分组计划](slices.md) |
| [拟合排名](results/branch/ranking.json)、[跨折投票](results/branch/oof.json.gz)、[部署权重](results/branch/policy.json.gz) | 每行四臂结局、五折标记和 36 组选择。权重的 rule 字段嵌套完整持续策略 |
| [第二轮冻结](results/locksheets/end.json)、[实跑结果](results/comparisons/end.json)、[排序诊断](results/comparisons/transfer.json) | 00、11、选择器。参见[排序计划](transfer.md) |
| [位置细分](results/comparisons/focus.json) | 两批结果可见后，再拆分首幕 Boss 所在行，仅作探索 |
| [机制对照计划](ablation.md)、[门槛匹配](results/control/calibration.json)、[对照分配](results/locksheets/control.json) | 额外配对打分与单一常数门槛 |
| [物理账](results/archive/inventory.json)、[资源账](results/archive/resources.json)、[外置索引](results/archive/assets.json.gz)、[关闭标记](results/closed.json) | 物理次数、实结与隔离、短带计数、监督进程回收和资产摘要 |

`comparisons/*-pairs.json.gz` 各数组都按 seeds 对齐，列顺序以 labels 为准。clear2 为 1、0 或未决 −1。未决行的 act1 与 reach 为空。第一轮没有首次分歧的 10 和 01 逻辑栏复用 00，第二轮三臂全量实跑。第二轮 choices 来自正式公开前缀复判，横杠表示无分歧，问号表示基线未决。committed 来自部署时的回读。外置 inventory 内按面板保存每局收据和物理包摘要，audits 内含逐局核验摘要及改选。外置目录中的相对路径从 sts2-assets 开始。仓库内只有小型派生证据及指纹，不含游戏资源、秘密随机状态或完整历史日志。

## 实现对应关系

- `os1_env`、`os1_run`、`os1_worker` 负责独立路径、预分配、Windows Job、正式后端与 FULL 证明。研究代码复用 outer-rl-1 的 ForkLab、outer-rl-2 的运行环境和原有证明入口。
- `os1_prior`、`os1_fit`、`os1_pairs` 产生历史提案。`os1_policy`、`os1_extensions`、`os1_adapter`、`os1_feedback` 仅用公开信息选牌。`os1_stage` 等控制开发阶段。
- `os1_bank`、`os1_router`、`os1_dynamic` 建立并实跑整条续策的选择器。`os1_refit`、`os1_propose`、`os1_promising` 从实跑差更新选牌规则并选拔。
- `os1_factor`、`os1_effects` 和 `os1_slices` 负责首次分歧、四臂实跑、统计与分组。第一轮封存后，`os1_audit` 仅增加识别 branch 的分支，原版本逐字保存在外置 versions/main-audit.json。
- `os1_relearn`、`os1_branch`、`os1_selected`、`os1_final`、`os1_score` 定义下一轮学习、承诺、部署、重算及臂间物理一致性检查。`os1_transfer`、`os1_focus` 只用于分析。`os1_control` 是单独登记的机制消融。
- `os1_inventory` 重读物理包并校验，`os1_archive` 汇总、关闭和导出。CPU 以监督 Job 核秒累计，包含验证，不含非受管的整理时间。搜索转移字段分别来自原生计数，不能无条件相加作为去重的物理转移总数。

生产脚本保留了本轮绝对时间和单次锁。复用架构时需另立合同与独立资产路径，不能解除本批封存。
