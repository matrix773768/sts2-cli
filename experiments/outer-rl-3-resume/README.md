# OUTER-RL-3 续跑归档

**本轮已按用户要求结束。** 研究基点 `5e4e85341438b0a4a7427e7fe2268c94e037813a`。原始目录为仓库同级的 `../sts2-assets/experiment-logs/outer-rl-3/20261214-1657`。保留电源保护和停止标志，无待执行任务。

[中文报告](../../docs/outer-rl-3-resume-results.md) · [可交互的真实菜单](prior.html) · [首次中断记录](../outer-rl-3/README.md)

## 读取与复核

在仓库根目录运行以下命令。第一条只读仓库，使用 Python 标准库。第二条额外逐件复核本机外置文件，需要原项目 Windows 环境和对应资产。两条命令均不会启动训练或跑局。

```powershell
python -X utf8 -B experiments/outer-rl-3-resume/verify.py
python -X utf8 -B experiments/outer-rl-3-resume/verify.py --assets
```

[汇总](results.json) 的 `panels` 为 31 组完整实验，`counts` 只统计这些组。另见 `partial` 的已核验与缺失开局清单。路线专项的 659 局没有进入任何完整面板胜率。原始回执保留在外置目录。所有实验均不修改正式策略。

| 资料 | 用途 |
|---|---|
| [训练、复验、矩阵与诊断](records.json) | `training.totals`、`matrix.cells`、`matrix.contrasts`、`assignment`、`example` 和各次试验的事前锁定记录 |
| [成对结果](paired.json) | 同一初始种子的比较，方向为右减左，`bounds` 为未决上下界 |
| [逐类动作统计](menus.json) 和 [首次分歧](switches.json.gz) | 后者每行依次为种子、幕与动作类型、步号、左动作、右动作、是否满血、左胜负、右胜负 |
| [模型及学习摘要](training-models.json.gz) | 六个新检查点的参数更新记录和引用、历史配对回归系数、探索性策略配置。模型权重在外置目录 |
| [外置索引](external-index.json.gz) | 70,251 份文件的路径、大小和 SHA-256。排除运行时、锁和可再生的哈希缓存 |

## 代码边界

- [原计划](plan.md)、[机制检查](mechanisms.md) 和 [选型约定](selection.md) 记录各阶段决定。发生在不同阶段的计划不能视为同时事前锁定。
- `resume_job.py` 和 `cohort.py` 负责独立运行目录、14 个工作者和逐局刷盘。`ablation.py`、`anatomy.py`、`placebo.py` 拆分原 M3 的不同决策范围。
- `weak_train.py`、`training_summary.py`、`factorial.py` 和 `sequence.py` 对照训练及部署先验。`response.py`、`example.py` 复核相同菜单。`assignment.py`、`tie_study.py`、`first_switch.py`、`roads.py`、`decisions.py` 记录额外诊断。
- `pairs.py` 与 `credit_fit.py` 完成历史配对提取与拟合。`credit.py`、`variants.py` 包含实际使用的动作拆分和计划中的配对模型。公开输入、非法动作与前缀检查见 `tests.py`。同名历史模块依赖项目目录布局。
- `followup.py` 在 `mechanism_repeat.py` 的路线组因断开交流电停止。第二幕专项、新增定向分支、`screen.py` 和 `confirm.py` 均未启动。脚本仅保留设计，未产生最终选型。不要把 `prior` 历史回归或未跑的模型配置视为已验证候选。
- `account.py`、`catalog.py` 和 `record.py` 负责已完成面板、原始文件绑定和本次结束归档。外置索引保留了技术未决记录与中止原因。已封存的运行目录不再用于生产。
