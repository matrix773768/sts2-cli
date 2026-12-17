# OUTER-REPLAY-13A · 只读诊断

[任务书原文](../../docs/outer-replay-13a-contract.md) · [结果与判断](../../docs/outer-replay-13a-results.md) · [附件内容的 SHA-256](reference/checksums.json) · [结果清单](results/manifest.json)

## 从仓库独立复核

在仓库根使用 Python 3.10 或更高版本和 NumPy，保持断言开启。以下前两项只读。第三项需要同机原始封存，另抽查 768 条原生证明并重验本轮本机封存。不要运行旧采集、拟合或清理程序。

```powershell
python -B experiments/outer-replay-13a/tests13.py
python -B experiments/outer-replay-13a/verify13.py
python -B experiments/outer-replay-13a/verify13.py --deep
```

若要独立复跑附件原程序，输出应指向新目录。首次运行的输出存于 [recomputed](recomputed)，与 [reference/results](reference/results) 逐字节一致。附件本身只验证 RP12 的两份轻量输入。

```powershell
python -B experiments/outer-replay-13a/reference/audit13.py experiments/outer-replay-12/results --out "$env:TEMP/rp13a-$([guid]::NewGuid())"
```

`verify13.py` 未导入任何 13A 生产代码。它从原单菜单面板、三菜单全量数值和公开端点指纹重建绝对误差、跨构筑排序、乘积重抽区间、实际编辑距离、逐初始化动作与收益。`--local` 用固定种子从四面板每折各抽 3 份原始分片，直接读入场和胜后 HP 重新计算。`--deep` 另核本轮私有文件集合与哈希。RP12 的 `rp_verify12.py --deep` 单独核旧清单，本轮已在前后各执行一次。

## 资料与处理顺序

1. `base13.py` 固定旧关闭收据与策略哈希。`statistics13a.py` 定义世界等权、重抽、技术未决整世界排除。`meter13.py` 记录每个批次子进程，结束即回收。生产脚本只面向本轮未封存的工作区，写入采用同目录临时文件与重命名，关闭后拒绝写入。
2. `receipts13.py` 调用 RP12 只读检查器，按原始分片复核输入、逐步领取、战斗及证明摘要、内层条件样本计数、条件键和标签。RP10/11 将根解析绑定到各自原始封存，只读取深度三。`checkold13.py` 对两批旧资产另做全量哈希检查。`join13.py` 按起点和具体敌人对齐，保留所有路径，另核 RP12 原始逐世界兑现。详见 [来源对齐](results/lineage.json) 和 [旧封存复核](results/old_integrity.json)。
3. `forward13.py` 在原本机 PyTorch 环境做冻结 CPU 前向。RP9 的 V7、纯资源及 RP12 的四个微调模型采用各自已有权重。替换所有不应可见的信息后重算输入，排除未来菜单、路径编号、来源、实测等。纯资源读入 HP、上限、金币、药带、能量、尾巴、仙女药数、牌数、遗物数、幕、常数和区域标志，以及敌人。完全相同的资源与敌人查询抹平批次浮点微差，仅用于该基线。上限由真实根直接读取。[输入、权重和隔离](results/scoring.json) · [原动作对照](results/compatibility.csv)
4. `absolute13.py`、`rank13.py` 复核附件并扩展分层。`exposure13.py` 用 RP12 实际微调集合重建每道题 4 个公开终点，`profiles13.py` 评估实际领取后构筑和原动作的校准分解。`descendants13.py`、`roots13.py` 与 `margins13.py` 计算三菜单同根指标与案例。`charts13.py` 使用本机 Pillow 及微软雅黑从表制图。`seal13.py` 只作一次性关闭。详见 [计算记录](results/jobs.csv)、[成本](results/cost.json) 与 [代码指纹](results/sources.json)。

## 数据字典

- `inputs{0,12,10,11}.json.gz` 为有序列表，0 代表 RP12 单菜单。含原始世界、起点哈希、敌人、原动作、菜单、永久卡牌内容指纹、资源向量、原动作后卡名和全部公开终点指纹。相同构筑按编码前公开状态判断，不用网络输出判断。`scores*.npz` 内 `prediction` 依次为时点、精英/Boss、模型、初始化 91061/92317/93871、路径。单菜单 4 项。三菜单分块 4、16、64 项，四进制字典序，末位最快，3 为跳过。`observed*.npz` 的 `loss/dead` 为世界、敌人、A/B、64 路、8 键，可由仓库独立复算。单菜单原始数组在 RP12 的 `panel.npz`，折在敌人之前。
- [绝对误差](results/absolute.csv) 和 [逐初始化](results/initializations.csv) 用 `equal4` 和 `history` 划分。`world_errors.npz` 保存世界级量。[覆盖表](results/coverage.csv) 的 `all_dead` 要求四个动作两折全部死亡。[历史原动作分层](results/profiles.csv) 的 `seen1` 表示实际完整终点见过，`name_seen1` 为卡名多重集见过，`novel1` 为存在未共现卡名对，`novel_known1` 还要求两张分别见过。0 为补集。`pool` 仅规定查重来源，所有模型共用相同子集。Mix-Abs 复用 Mix-Card 池。无支持的行留空。
- [跨世界排序](results/rank.csv) 的 `scope_worlds` 是分层前可用世界，`worlds` 是能组成该层配对的世界，`valid_draws` 排除重抽后无有效配对的次数。`comparable` 是预测及合并实测均不平局的比例。`cap_within5` 含同上限，`cap_1to5` 不含。`rank_influence.json.gz` 每条为原世界关联对数、一致率、移除该世界后的值及增量影响。`rank_initializations.csv` 保留单初始化结果。
- [终点](results/terminal.csv)、[路径对](results/distance.csv)、[动作](results/methods.csv) 均按面板分开，`scope` 划分幕，`target` 划分敌人类型。`tree_init.csv` 保留主指标各初始化。`root_metrics.csv.gz` 是逐世界逐敌人表，含三份实际决策索引。`cases.csv` 是 RP12 两敌平均。`_gain` 均向好为正，误差按 V7 减候选，排序或节省量按候选减 V7。`vs_M/X/G` 是同一模型相对列名所示规则节省的 HP。`uniform_dead_pp` 为均匀路径死亡率减所选死亡率，以百分点计。
- `paths` 保留路径权重，`classes` 先按相同公开终点分别平均预测和同折观测，再令每类等权，平分按最早路径。`all` 含所有路径对，`distinct` 排除相同终点，`unique` 类间等权。`d` 是领取位置不同数，`edit` 为两侧多重集消去共有永久牌后较大的剩余张数，`l1` 为两侧剩余之和。`fixed_size` 限定不同构筑且牌数相同，`fixed_edit` 继续按编辑数分层。同根其余资源恒定。`edit0` 和 `l10` 仅检查重复。`total_pairs` 是一套菜单的配对数跨根相加，两种敌人共享这一套。`3_minus_1` 在世界内配对相减。
- [按独立折实测差距分层](results/margins.csv) 只用不同终点，保留路径权重。分组边界为 0、(0,5]、(5,15]、(15,∞)，在一折划分，另一折计排序与收益，再交换。先平均同一题非空方向，再等权敌人和世界。`folds` 为非空题折数，`pair_sides` 为分组方向的路径对次，`fold_pick` 为依据分组折实测符号选择时在另一折节省的 HP。该表不把观测差解释为真实均值差。
- `support13.py` 的 [缺失矩阵](results/missing.csv) 每个题目列出每折有效战斗数、每个模型三份初始化合计终点评分数和排除原因。`sensitivity13.py` 的 [固定跳过位置对照](results/matched_choices.csv) 将所选路径与跳过模式相同的随机路径比较。[选牌明细](results/actions.csv) 每行对应一个敌人、方法与初始化。`equivalence13.py` 另给出 [同键顺序差异](results/same_query.json) 和 [逐根影响](results/root_influence.csv)。
- 三菜单所有方法平分均取字典序最早路径。纯资源与上限对照不能区分同资源的具体卡牌，尤其常量预测会固定取第 0 路。路径位置本身和历史行动相关，固定第 0 路的收益不能当作模型能力。二选一指标遇预测平局按随机选取，贡献为零。RP12 旧表的死亡率变化以升高为正，本轮 `dead_vs_V7` 以减少为正。
- `receipts*.json` 和 `inventory.csv` 分别给出分片、缺失和三幕 24 敌覆盖。`jobs.csv` 墙钟可重叠，`reported_cpu` 对虚拟环境启动器加回了可观测的子进程核秒。本轮没有战斗生成器、训练入口、自动晋级或推送步骤。
