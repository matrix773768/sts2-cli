# OUTER-RL-3　中断归档

研究基点 `e81bded3be86788e836651761de3c57361ff708b`，原生产窗口已经结束。[原计划](plan.md) · [中文报告](../../docs/outer-rl-3-results.md) · [上轮](../outer-rl-2/README.md)

## 本机复核

在仓库根目录用原 Windows Python 环境运行。需要本机 `../sts2-assets/experiment-logs/outer-rl-3/20261214-0151`、上一轮冻结资产和后端。直接用 Python 正常模式，断言承担校验。以下命令不会启动跑局或写入外置实验目录。

```powershell
python -X utf8 -B experiments/outer-rl-3/verify3.py
python -X utf8 -B experiments/outer-rl-3/tests3.py
python -X utf8 -B experiments/outer-rl-3/probe.py
python -X utf8 -B experiments/outer-rl-3/replay3.py
python -X utf8 -B experiments/outer-rl-3/holdout3.py
python -X utf8 -B experiments/outer-rl-3/recover.py
```

- `verify3.py` 复核归档摘要、全部外置索引、三代经验、检查点、待补名单及分母。`tests3.py` 在两幕各四类公开菜单复现旧采样，检查标记屏蔽、无关字段、残缺菜单回退、非法动作拒绝和探索分支。
- `probe.py` 复核标记移动实验。`replay3.py` 生成或逐字核对 [首次改选](replay.json)，每行依次为开局、步号、动作类型、原动作、替代动作和原结局。
- `holdout3.py` 使用保存的 train 版和 rep0 缓存核对 [单步逆概率估计](holdout.json)。`recover.py` 重新读取逐局证据，并核对 [恢复报告](recovery.json) 和 [外置文件索引](external-index.json.gz)。索引含 4,334 个文件，排除运行时目录和锁。索引记载中断后的实存字节，包括 26 个损坏原件，不能据此将损坏样本计入成功。
- `night.py`、`cohort.py`、`agent3.py` 和 `mask.py` 保留当夜的调度和模型定义。`harvest.py`、`signals.py`、`effects.py`、`fit3.py`、`bandit.py` 和 `series.py` 记录第二种方法及尚未完成的计划。统计口径见 `audit3.py`。生产配置绑定原窗口，勿在原目录强制重启。

## 断点

`recovery.json` 的 `partial.missing` 是按原计划顺序排列的 495 个待补种子，包含 `partial.zero_filled` 的 26 个全零文件和 469 个无回执开局。原有 529 个有效开局要按回执校验后复用。缺失种子分散，不能按完成数截取连续尾段。原始完整名单为 3170100000 至 3170101023。

后续另开生产目录，保留原损坏文件和回执，按清单补齐后以种子联结两处结果，验证规格、重复与覆盖，再与同名单的四个候选面板配对。M3 的父链、文件路径与 SHA-256 在 `recovery.json` 的 `checkpoints` 中，模型无需重训。若根据本次离线结果改动策略，使用额外新种子确认。
