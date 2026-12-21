# GRM-DIAG-1 复算与文件索引

## 输入位置

以原项目工作区为根，使用同级目录 `GRM-DIAG-1`、`GRM-1` 和 `sts2-assets`。父实验轻量包没有原始树与预测，完整复算需要外置 `sts2-assets/experiment-logs/grm-1/main`。本次读取的资产及 SHA-256 位于 `inputs.json`，包括索引、四块记录、四种臂的实际输出与权重身份回执，不加载权重。`plan.json` 固定父清单和比较方案，`GRM-DIAG-1.md`、`START-HERE.md`、`SHA256SUMS`、`check_diag.py` 为原交接文件。

原始数据受父封存保护。诊断只导入标准库、NumPy、orjson 和排版用 markdown-it-py。不要在旧封存里运行。本次使用 Windows Python 3.10，始终启用断言并用 -B 关闭字节码写入。独立核验只需要标准库和 NumPy。所有脚本使用本地文件，无网络、推理、搜索、战斗、训练或恢复入口。

## 怎么复核

从解压的轻量包或交付目录核验。前两项只需要包本身，第三项读取本地旧树与预测，完整性校验在最后一步运行。请勿改动封存文件。

```powershell
python -B -X utf8 check_diag.py
python -B -X utf8 check_diag.py pair.jsonl
python -B -X utf8 independent.py
python -B -X utf8 verify.py
```

`verify.py --full` 另验原目录中未入轻量包的 work 缓存。`independent.py` 从原始索引、查询键、深度 8 输出和已存节点独立重建 35,840 行。第二遍汇总只在结果构造后才读取被核对表。`check_diag.py` 的真实输入由主脚本生成，作用是再检查计数口径。

## 从零复算

建议只复制原始任务包、`plan.json` 及本轮脚本到一个新的同级目录副本。由于路径和保护锁固定，应在**单独的项目副本**中维持相同的文件夹名，保留父封存及原外置文件的只读访问。运行时应确保 BV9 状态与开工时一样并保持停靠，脚本绝不会尝试恢复或改变它。如原始只读来源缺失，保留现有结果。下列是离线复算顺序，封存目录中无需重跑生产步骤。

```powershell
python -B -X utf8 check_diag.py
python -B -X utf8 common.py
python -B -X utf8 blind.py
python -B -X utf8 truth.py
python -B -X utf8 paired.py
python -B -X utf8 check_receipts.py
python -B -X utf8 evidence.py
python -B -X utf8 independent.py
python -B -X utf8 logic.py
python -B -X utf8 retrospect.py
python -B -X utf8 cases.py
python -B -X utf8 examples.py
python -B -X utf8 crosscheck.py
python -B -X utf8 report.py
```

输出按内容校验，不自动覆盖冲突记录。`close.py` 是本次封存工具，封装完成后不再运行。`inputs.json` 包含 BV9 与正式配置的只读指纹，绝不执行对应项目的命令。

## 可追溯性

- `selection.json` 给出不使用标签的 45 组预测汇总指纹。`truth.py` 在此之后才重算各问题真值并生成 `identity.json`。`work/` 保存中间数组，未装入轻量包。训练冻结摘要从 `frozen.json` 追到各臂第 40 轮的 JSON，再核对预测回执中的权重摘要。预测回执引用 `deployment_lock.json`，后者再引用 `decision.json`。初次只读探针纠正了这两层摘要引用的区别。
- 逐题输出键为臂、种子、深度、pair、块、uid、10 位查询。查询依次为视图、算子、格挡门槛、失血门槛、禁用实例以及补零前缀。深度按 1、2、4、8、16、32 排列，Fixed 仅前三档。文件中概率已 sigmoid 解码，数值已还原到物理量。不可行真值的 −1 不进入数值误差。只有非适用槽使用内部哨兵，不参与排序。
- `tables/action_key.csv` 标记块内零基查询偏移、长度和已核准合法首动的索引。字段 a1 到 a4 为实例，end 为交棒，−1 表示该槽不合法。`tables/coverage.csv` 的 excluded_slots 是非法或不存在实例的槽数，不是缺失预测。评估时按每根的 query 长度前缀和定位，不把牌名用作实例。主阶段不读取前缀真值、路线或见证参与选择。
- `tables/root_cross.csv` 按 uid 合并五种子，`tables/root_seed.csv` 为逐根逐种子交叉表。type 取 1、2、3 区分三类误拒，0 为非误拒。`pair.jsonl` 为任务书校验器的完整共同集。
- `tables/rules.csv`、`cross.csv`、`decomposition.csv`、`seed_support.csv` 覆盖全体、无惧疼痛、其余 11 对、逐对及各机制族。`family_weight.csv` 给出按对再按族等权的敏感性。`leave.csv` 与 `bootstrap.csv` 对应逐一移除和全局手牌成组重抽。每次抽取均保留该模板所有根与种子。
- `tables/values.csv` 的 C common 仅含真可行且 C 预测有候选，hybrid 包含全部真可行根。预测差为替代值减原值。正负方向只对双方有符号误差均非零时比较。trade 要求受限、正值、牺牲伤害且至少两个可行首动的最优续行值有差异。
- `tables/q2_roots.csv`、`q2.csv` 是单步效果与分层。on 与 off 预测净新增格挡，active_count 代表模型有效次数输出。`evidence.csv` 把通过门槛、Q8 尚未接纳、Q8 原集合空分开。`action.csv` 区分双方都能达标和仅一方可行。E1-E0 为两种单步方案之间的比较。`effect_support.csv` 给独立根支持。
- `tables/threshold.csv` 分开同一视图和同一前缀的可比门槛。`joint.csv` 用 d=0 表示四个阈值合计。`ban.csv` 的 up 是双方都预测可行时数值反向上升。`review.csv` 中 length=0 代表全长度合计，其他行按含显式交棒的动作数分层。`depth.csv` 和 `consistency.csv` 为深度与准确率。次数合计，比例与均值按种子等权，文件名带 _seed 的表逐种子列出，空缺通常表示没有适用分母。
- `cases.json` 与 `CASES.md` 给出指定根、最小根案例、完整手牌和旧树见证。`checker_bounds.json`、`checker_pair.json`、`independent.json` 和 `tables/parent_checks.csv` 分别记录汇总界、配对计数、原始键复核和旧指标核对。
