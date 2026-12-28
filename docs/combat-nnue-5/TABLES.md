# 证据索引与统计口径

## 读表顺序

1. [REACH](REACH.csv) 按预先分配角色与幕列原生自然到达，含所有房型。[ARRIVAL-ERROR](ARRIVAL-ERROR.csv) 为停在未支持事件的记录。[LABELS](LABELS.csv) 列入模前的菜单数、抽取数、收费、终局、有效非终局和各阶段事件。act=0 是一幕数学，1～3 是对应幕的原生数据。第三幕的抵达与实际入模可能不同。
2. [MENUS](MENUS.csv) 列固定复价分母。n3、n5 为有相应名次的根数。flip 为半票参照不一致数，repeat 为拟合中已见的候选个数。[FLAGS](FLAGS.csv) 统计各标记在非终局样本的覆盖。[UNSEEN](UNSEEN.csv) 同一根可包含多个组合，各项不可直接相加。未出现的组为零。[ENCOUNTER](ENCOUNTER.csv) 是事后附加诊断。
3. [RANK](RANK.csv) 按臂显示各项指标。[RANK-PAIR](RANK-PAIR.csv) 为参照臂减被测臂的交叉损失，正数为改善。[WORST](WORST.csv) 按模型、幕列最大选择损失。[BINS](BINS.csv) 按每 20 个百分点分箱，0 为最低，4 含点 1。[ALIAS](ALIAS.csv) 为同根聚合输入相同的非终局候选对。[WITNESSES](WITNESSES.csv) 为追加 64 票的原生差分，old_dead / new_dead 是原 24 票和新 64 票中的死亡数。
4. [ALLOCATION](ALLOCATION.csv) 根动作和质量统计，[ALLOC-PAIR](ALLOC-PAIR.csv) 换价与活树间的配对差，[ROOTS](ROOTS.csv) 为逐根选择和参照路线。追加时点用已花费的百万燃料单位，ref_rank 从 1 计，pick 和 ref 等索引从 0 计。ref_allocated 在未生成时记 0，ref_added 在未生成时为空。D2、D3 是真实到达质量，gap 是未细分质量，tail 是停在浅估值的质量。X 仅做固定结构换价，质量字段引用原 E 轨迹，不能当作 X 实际搜索量。G、D 只比较直接价格。
5. [MATCH](MATCH.csv) 核对分组配对、四格、共同生还极值和分种子效果。[SEEDS](SEEDS.csv) 给出正文使用的种子等权合并值、区间与留一影响。[TIMING](TIMING.csv) 是实际整战毫秒，maxP 只在同场 P 存在时给出。单独的 L/l 仅在较小前缀执行，等预算时间比要读取 MATCH 的 EE→Ll 行。[FIELD](FIELD.csv) 只含已见 DEV 的逐场回归。[EXTREMES](EXTREMES.csv) 为主比较极值和翻转，原生全组与普通分层会重叠。[EXCLUDED](EXCLUDED.csv) 中 3 个入口 × 2 条件 × 7 臂共 42 行保留排除原因。[HANDOFF](HANDOFF.csv) 是段内回退，空格表示无该类回退。
6. [HISTORY](HISTORY.csv) 和 [RARE](RARE.csv) 为历史重价与精确胜率对照。[PIVOT](PIVOT.csv) 是两场首段干预，original 和 fresh12 均为共同前缀之后的实付。[BOUNDARY](BOUNDARY.csv)、[ALIGNED](ALIGNED.csv)、[CONTRAST](CONTRAST.csv) 分列端点时序、完整命令付款及合成差分。

## 臂和符号

|符号|含义|
|---|---|
|E|旧域 v35p 的 E58，G₁ 叶价，沿用原搜索及提案|
|G|旧 G₁。整战为直接策略，静态表为同一已生成菜单上的初价|
|M / m|共享机制模型 a51 / a173。树内 50 百万燃料，原生为逐段重选|
|B / b|同数据基础网 b51 / b173，预算与主网相同|
|L / l|a51 / a173 的 58 百万燃料窄组|
|I / i|a51 / a173 冷载推理时关闭身份组与身份交互组|
|S / D|固定复价的种子 751 普通版 / 深版。分配表的 D 单指主网直接价|
|N|原生冻结贪心续策，不使用新网|
|H / h|原生只用主网 51 / 173 执行第一段，随后交 N|
|P / r|旧面板同场 W-safe 192 和冻结强度参照|

- 两字符代表与两种子逐一对齐，例如 EE→Mm 是 E 对 M、E 对 m。planned / usable 为配对条目，重复比较相同的 E 或 N 不增加独立供体。common、back、reverse、both 分别为同生、救回、丢胜、同败。空区间表示不足两个世界或无适用分母。
- 每个口径先平均同入口的外部条件或各根，再平均同一世界内入口。按世界等权，使用 NumPy 随机种子 50317，按世界整簇重抽 10,000 次，保留两种子之间的配对关系。未作多重比较校正，所有区间是描述性的。mean、lo、hi 表示均值及百分位区间，drop_abs 去除绝对贡献最大的世界，drop_max 去除最大正向世界，w_ 前缀表示胜率，以比例计。win / loss 为改善或退化的世界数。
- 真实生命在两种子同生条件不同的情况下，正文采用 SEEDS。每个种子只在各自同生支持集估计实付和药耗，再对两个种子等权，influence 为删除一个世界时影响最大的剩余估计。MATCH 双字符行另保留先按世界合并可用同生对的敏感性口径，因此原生双字符 gain 会略异。分种子行、无死亡组和胜率不受此差异影响。单个世界的极小层若重抽后某种子完全没有同生世界，该次没有均值，SEEDS 的 reps 给出有效次数。
- 选择损失和同根价差含死亡代价，MAE 为余付。delta 使用整票最优参考，regret 使用独立半票交换。severe 是先按根汇总的同生票严重比例，bad / alive 给出原始计数。danger 是选中行动实际死亡频率至少一半且另有低于一半的行动时的根数。没有严格最优证明的地方均不使用严格后悔解释。
