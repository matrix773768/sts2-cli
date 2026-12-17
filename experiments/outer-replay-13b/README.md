# OUTER-REPLAY-13B　构筑战力的数据规模学习曲线

本目录对应一次三小时研究。基点为 `54f9bbecb54fa309ec93c5871e9c43e3c664098a`。采用 Ironclad A10、冻结的 O96-SF8、标准条件 N 和 RP12 的 BV64。只训练离线期望战损评价器。所有分数的单位均以 HP 或 HP² 表示。三菜单测已知奖励条件下的离线路径选择，不能外推自然 NoSL 胜率。

- [任务书原文](reference/REPLAY13B.md) 与 [压缩包摘要](reference/archive.sha256) 保留原始来源。[逐文件摘要](reference/SHA256SUMS.txt)、两个原始脚本和历史表一并保留。[本地回算](rerun-history.csv) 与附件历史表逐字节相同。
- [实验报告](../../docs/outer-replay-13b-results.md) 给出结果和限制。[锁定方案](results/rules.json) 和 [世界表](results/partition.json) 为原始锁文件的逐字节副本。文件名中的 `13` 只指本目录的 13B。
- [结果索引](results/manifest.json) 覆盖同目录其余文件。[源码摘要](results/sources.json) 覆盖本目录自写 Python。原生输入、完整任务回执、独立 FULL 证明、权重和优化器留在仓库同级资产库的 `experiment-logs/outer-replay-13b/main`。仓库只收轻量产物。不要在已关闭目录启动生产。

## 独立复核

在本目录用启用断言的 Python 3.10+ 与 NumPy 运行。下列命令不会改写样本、权重或报告。

```powershell
python -B reference/replay13b_check.py --test
python -B tests13b.py
python -B verify13b.py
python -B -c "import diagnostics13b as d; d.check()"
```

`verify13b.py` 不导入项目的分析或实验模块。它从数字矩阵逐世界校验绝对误差、同根分解、排序、X/G/X4、折差和重抽区间，从成员和抽样流核对各档剂量。可在带有原始封存的本机加 `--local` 直接读锁定预测和原生回执，再加深到 `--deep` 检查私有文件集合、大小、SHA-256 与关闭记录。公开数据可以复算统计量，重新校验原生证明与冷载权重需要本机重资产。

## 时间修订和断点

在训练 K1 时整盘剩余空间突降。首次派发在 115.20 GB 停止，原任务已完全回收。§resume13b.py§ 在容量恢复、观测稳定、证明文件与原清单的连续前缀相符之后，同目录保留暂停记录并恢复。§resumption.json§ 记录原始停机事件与断点，已采集的 3,443 题按原顺序重新核验，按唯一记录计数。§batches.csv§ 的 K1 耗时为恢复批次，含断点重读，完整耗时另见报告。

用户在正式确认预测和结算之前明确授权最多追加 45 分钟。[时间修订](results/additional-time.json) 只调整剩余工作时限。§extra13.py§ 与 §rp_extended13.py§ 把相同新截止时刻传给受控工作器及其 Windows 子进程。原三小时锁和样本清单均保留。正式生产最晚 17:12:04 停止，统一截止 17:33:04。

## 实施路径

1. `lab13b.py` 在加载工人前重绑本轮目录、时限和资源保护。`rp_meter13.py` 持续采样。`rp_sources13.py` 排除历史分区，含旧编码器、RP12 的全部预留槽。先导 `PN/PS/PT` 分别测 K1、四项多键和 64 路。`rp_fast13.py` 校验静态 CUDA 图与原 FP32 计算一致性。`rp_lock13.py` 在正式新样本揭晓前锁定方案 L、预算、指标和程序指纹。
2. `rp_evidence13.py` 只读旧档，按原 RP12 信息、成员、任务、收据与独立读取的证明恢复 Natural-Card K1 和开发题。`rp_panels13.py` 从预分配的新自然世界恢复合法菜单。`rp_fights13.py` 调用原生采集与独立 FULL 证明。每个同敌同根共享条件键和局内策略键。遇到键碰撞先按确定规则换键。标签按四项成组，不按死亡、成功或难度筛题。
3. `rp_order13.py` 先合并再分层，各层按世界轮转和稳定哈希排序，按分位中点交错。所有档取同一序列前缀。`rp_profile13.py` 记录成员、构筑去重及公开输入覆盖。`rp_fit13.py` 与 `replaygraph13.py` 每档每个初始化独立从原 V7 开始，全新 AdamW。固定更新数优先于 RP12 旧配方中保留的遍数与上下限字段。每步仅访问该档内 32 个完整菜单。记录初始、八等分与首次满六遍，只有中点和末步保存完整恢复状态。
4. `rp_scores13.py` 冷载每份末步和三种参照，替换隐藏信息后重算并锁定预测与选择。随后才创建确认任务 A、B、TA、TB。精英与 Boss 各有每折四个键。`rp_inspect13.py` 用独立实现重建逐项领取、键、原生载荷及标签。`rp_review13.py` 验证旧库存、分区、开局、训练顺序、冻结层、优化器和证据链。
5. `rp_report13.py` 连接锁定预测和两套读取一致的结果，调用 `stats13b.py` 以及附件的独立参考算法。`rp_charts13.py` 从轻量表绘图。`rp_seal13.py` 在工人、监控退出后核算整个任务，发布清单和关闭记录。

## 表与分母

- `profiles / composition / layers` 给出各档世界、构筑、输入、敌人和分层偏差。`membership.json.gz` 按唯一长序列排列。`roots.json.gz` 记录确认根、卡组、候选、公开指纹与逐档训练覆盖。`denominators` 覆盖所有预分配槽，`missing` 记录进入结算的世界和敌人。任一锁定问题技术未决，该世界在对应面板整组退出。
- `held.npz / transfer.npz` 的 `pred` 轴为世界、方法、初始化、敌人、候选。单菜单末轴四项，三菜单依次存 4、16、64 项。`loss / dead` 轴为世界、折、敌人、终点、键，敌人顺序为精英、Boss。三菜单按 `16a+4b+c`，从 0 编号，每层 3 为跳过。`world` 为升序整数种子。无需反序列化 Python 对象。
- `absolute / tree` 为分组均值，`*_cases` 每行一个世界、敌人、方法，`initializations` 展开初始化。`model` 中整数为不同条件战斗记录数。`common + local = mse`，负估计不截断，负 MSE 的平方根留空。`rank` 对两折合并战损打分，`repeat` 比两折方向，预测或实测平分均给一半。`big_*` 在一折选绝对差大于 15 HP 的路径对，在另一折评分，交换后汇总。无支持则留空。`class_*` 为公开终点去重敏感性。`additive` 先合并残差和中心化平方和再作比。
- `x / g / x4 / uniform / history` 均为实测战损，越小越好。X 遍历所有终点，G 每层按当时前缀取最低预测，X4 用一折四键选择、另一折兑现并交换。平分按最小编号。`x_save` 是均匀路径相对 X 多付的 HP。`shared` 为单菜单按两敌均值选同一动作。`changed` 在汇总表相对相邻较小主档，在 `adjacent` 中逐档比较。
- `adjacent` 中误差和战损均为小档减大档，排序准确率为大档减小档。`paired_worlds` 给出主比较和关键次要比较逐世界配对及删除单个世界的敏感性。`exposure` 只按训练覆盖分层。`fits / curves / checkpoints` 记录实际训练量、曲线和恢复点。`origins / batches / jobs / meters / cost` 分别记录开局、条件战斗、受控任务和磁盘等资源，任务有重叠，墙钟不能相加。
- `diagnostics13b.py` 从公开三菜单数组生成解释用的 `contrasts / switches / paths`，分别为最高档对各参照的世界配对差、按初始化的改选及兑现、逐敌逐路径的三张牌与实测战损。报告中的案例为事后分析，不进入主检验。
