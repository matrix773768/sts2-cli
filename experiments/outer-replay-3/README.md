# OUTER-REPLAY-3

[合同](../../docs/outer-replay-3-contract.md) · [架构](../../docs/outer-replay-3-architecture.md) · [结果](../../docs/outer-replay-3-results.md)

本目录提交可复核的轻量证据。计算任务已经封存。不要重新运行 `domain3.py` 或向既有实验目录写入。原生轨迹只在本机资产区，分支指针里的 `path` 相对 `sts2-assets` 解析。下列命令在仓库根目录运行，仅依赖 Python 标准库，不写入实验资产。

```powershell
python -B experiments/outer-replay-3/test_cases3.py
python -B experiments/outer-replay-3/verify_results.py
```

测试覆盖探测条件污染、伪造末战、重复键、屏蔽付费信息、未来测量倒灌及公开分组。完整离线复核会重算发布摘要、搜索剂量、原局和条件结果、配对统计、谱系、学习诊断及回收记录。便携验证不能代替原生 FULL。后者在生产时执行，原始大文件另有字节数和 SHA-256 引用。

## 代码结构

| 模块 | 用途 |
|---|---|
| `domain3`、`rp_check3`、`rp_inputs3` | 旧 SF8 后端只读核验，独立任务根、时间、供电、空间、原局与条件切换、输入验收 |
| `rp_lock3`、`rp_cycle3`、`rp_neighbors3` | 冻结新世界和剂量，完成原局、付费测量、调度与收据；单列历史失败父代 |
| `rp_features3`、`rp_robust3` | 构筑投影、条件指标、父代储备、提案对照及刷新 |
| `rp_select3`、`rp_assess3` | 盲选六个代表，分折晋阶并在 48 个保留键重新计分 |
| `rp_stages3`、`rp_descent3`、`rp_branch3`、`rp_wins3` | 阶段、逐代、历史个案及原局胜路的独立诊断 |
| `rp_candidate3`、`rp_extension3` | 新世界失败后代复测和历史谱系同键对照 |
| `rp_path3`、`rp_case3`、`rp_cost3` | 商店分支、连战资源分层与成本分项 |
| `rp_cold3` | 胜路从头冷规划，核对原生轨迹与资源 |
| `rp_audit3`、`rp_readback3`、`rp_review3` | 两种原始证据复读和批次汇总 |
| `rp_summary3`、`rp_learning3`、`rp_transfer3` | 世界级配对统计、学习标签、异世界绝对进度估计 |
| `rp_publish3`、`verify_results` | 只增发布、封存及离线重算 |

## 怎样查一条轨迹

`results/main` 是预先登记的 12 个新世界。`pilotA` 是双历史起点先导，`neighbors` 是另两个历史失败起点。后两组由旧经验挑选，不能和主面板合并。压缩文件均为 gzip JSON。

1. 从各面板的 `worlds.csv` 查世界、研究臂、首次实际成功成本与盲选候选。空确认栏表示无合格入口。`worlds.json.gz` 有完整的逐世界分解、诊断与刷新。`report.json` 为聚合及配对区间。`study.json` 给出计划、冷复跑和原始发布引用。
2. 打开 `owners/<臂>-<种子>.json.gz`。`rows[i]` 对应原局第 i 次尝试，行号从 0 开始。`origin` 给出此步所选来源，只有 `source=evolve` 的相邻边计进化代。`selected` 是实际提案，`feedback.masked` 是当步屏蔽方案，`feedback.conditional_keys` 只引用此前已完成的测量。
3. `cpu` 是含此前测量的原局结算累计核秒。`end` 还包含本步可能支付的条件测量。`assay.owner` 可以指向更早的构筑。`assay.rows` 的每个元素是一条独立条件连战，`bouts` 保留实际战斗列表和资源。首战未过时该列表长度为一。`file` 指原局，`ref` 指条件轨迹。
4. `results/chains` 中每份文件保留候选冻结、分折方案、指标、逐条件标签和二次读回证据。主结果只读 `main-first`、`main-second` 的 `confirm`。其他组均有独立用途。
5. `results/learning` 中 `*-supervision` 保存已测、未测及父子变化，只有 `matched` 非空的变化有共同发现键。`*-growth` 用独立阶段键。`lineage.json` 按实际世代排列。`branch.json` 为旧世界事后个案。`transfer.json.gz` 留一世界评估，仅在覆盖条件成立时给分。
6. `results/engineering` 绑定输入回归、原局复现、后端、启动信息和代码版本。`resources.json` 逐个列出监督任务，`manifest.json` 固定全部发布文件。发布前的技术试错保留在成本中。
