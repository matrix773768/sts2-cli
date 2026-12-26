# STORAGE-6 保留依据与退役代价

按期初物理身份互斥归类，单位为字节。[逐单元表](../experiments/storage-6/units.csv)按终扫占用降序列出。保护包括指定整区、已知读者、训练输入与历史保护路径。独有资料按研究路径类型识别并保守视为唯一，未证明可替代。无损输入含有同摘要父件的副本和 NTFS 原位压缩输入。永久退役仅为未入选中间点与独立派生数组。未判定包括混合文件、未排除真实读者和缺少独占证明的资料。后两列实删与节省用于核算，不能再次加到分类中。

|组|期初|保护|独有资料|无损输入|永久退役|未判定|实删|压缩节省|终扫|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|C|10650401088|4180645760|4093871424|123056128|0|2252827776|0|65482752|10584918336|
|G|22614216824|6419636328|4448029384|0|1726889984|10019661128|1726889984|0|20887326840|
|H|44237648464|16681972472|8241378776|348012544|0|18966284672|0|136065024|44101583440|
|K|11083276256|11083276256|0|0|0|0|0|0|11083276256|
|N|24627115496|24627115496|0|0|0|0|0|0|24627115496|
|O|31183167608|12989105576|13210461400|835223552|0|4148377080|685932544|92340224|30404894840|
|P|8662367560|8662367560|0|0|0|0|0|0|8662367560|
|R|37756405680|20453759760|8229632944|384749568|0|8688263408|204079104|100114432|37452212144|
|S|34207222744|34207222744|0|0|0|0|0|0|34207222744|
|X|38272677704|9314508824|3205905288|2011844608|0|23740418984|1159069696|721985536|36391622472|
|Z|48255447808|48255447808|0|0|0|0|0|0|48255447808|

## 已改变的能力

- X 中 REP6/6b 的 420 个工作进程副本以及 O、R 的 InfraFast1 的 314 个临时运行时副本，与留存源件逐字节摘要相同。生产入口见 engine/Capacity/workers.py、engine/InfraFast1/pipeline.py。保留父模型、参数、元数据和正式配置对应的 rep10a-v1/sealed-latest/capacity.bin。原临时路径已不存在。
- G 中 GRM-1 只退役 Fixed、Tiny、Medium 的 108 个非评审中间点。保留所有臂终点、前后关键轮、每五轮、指标极值、重复零失误段的全局首末零点、墙钟配对和续训见证。另退役 60 份既有冷验一致且无不稳定项的非配对预测，排除种子 7739 和 GRM-DIAG-1 输入。保留原输入、模型、逐轮 JSON、数组摘要、推理与评分表。失去这些轮次的精确优化器和随机状态，无法从每一点续训或通过旧全量字节复验。重算推理可能受硬件差异影响。本轮未重训。
- 其余仅 NTFS 压缩，原内容与路径保留，可能增加解压开销。未迁移读者。旧封条不改写，外置逐件 plan、intent、ok 和 checked 是增量退役映射。

## 继续精简的障碍

X 的 h5-production 和 capacity 等标准输出中有 1,260,146,688 与 782,651,392 字节的受保护记录，INF1 的 SQLite 与 WAL、SHM 及训练读者相连。R 的 rp_batch5.TRAIN、H、固定对照、RP12/13B 和祖先链仍有有效样本。H 的 REP11C F1/F2 encoded 约 6.639 GB，REP17 约 4.323 GB，REP15 的训练名册指向实际试验。O 的菜单、采样概率、世界、划分和标签须保持可联合读取。G 的复用预测已有压缩和后继读者。C 有真实轨迹和训练反例。K 的权重和引擎有路径依赖。P、N、S 以及新增 Z 完整保护，含固定面板、恢复与停靠链、上游规则、全部新研究。未判定字节不折算为可删量，未证明理论极限。

## 终扫前二十项

下列读者沿用经检查的旧依赖记录，补入新保护和本次调整。按单元计，金额为终扫分配字节。

|序号|项目相对路径|字节|保留依据与继续删除的后果|
|---:|---|---:|---|
|1|`sts2-assets/experiment-logs/combat-optimal-5`|43,317,449,872|NIGHT 开发、验收、失败件、扩展与构建全量保护。撤销会破坏原始封存和 MATH 继承。|
|2|`sts2-assets/experiment-logs/combat-night-20261224`|24,627,115,496|pool/b2、fixed/f1 至 f6 与异常证据。future_panel.py 和 panel_guard.py 按 origin_run 回查 f4、f5、f6。移除会使固定入口及复用预检失效。|
|3|`sts2-assets/experiment-logs/outer-replay-5`|10,127,846,728|fixed 的 screen、qualify、confirm，growth/refresh 谱系和 study/supplement/H。rp_catalog5、rp_cache5、verify5 与 RP12 查父节点，缺失将割断构筑来源与后代。|
|4|`sts2-assets/experiment-logs/rep11c-v1`|8,420,626,536|F1/F2 明细中的 encoded，另有 natural-packed 和 development-panels。protected.json.gz 与恢复读取链保护父样本。继续删除会丢失原索引和编码映射。|
|5|`sts2-assets/experiment-logs/outer-bv-9`|7,365,097,440|G0013/fit/frozen.json 的三套网络、训练输入与既有 error 状态。train9.py 和停靠恢复链需要，不能把原故障当作废弃实验。|
|6|`sts2-assets/experiment-logs/combat-data-1`|7,193,734,056|night/shards 的 third-fresh、legacy、catalog/table.bin 及 paired。战斗数据分片索引和 COMBAT-TD-1 的 paired.py 保留真实观察、动作与配对。删除会损失可复用训练来源。|
|7|`sts2-assets/experiment-logs/grm-1`|7,015,254,152|frozen.json、deployment_lock.json、resume.csv 仍需全臂终点、配对及恢复点。保留 Small 对照、训练输入和诊断指定预测。|
|8|`sts2-assets/experiment-logs/combat-por-2`|5,693,858,592|T3 训练原件、AF 和 AD 的 Safe 行由 reader2.py、DEEP-1、POR-3 读取。AN、DV 仍含独立分歧与配对证据，未获等价替代。再删将损及训练和对照。 guarded/simulation/crates 也是 SOLVE-4 LINEAGE.json 锁定的源码。|
|9|`sts2-assets/experiment-logs/outer-bv-8`|5,570,331,448|training、cache 和 confirm。catalog8.py、cache8.py、OUTER-DATA-1 读取原来源，其中 5,032 个合格世界来自 BV8。再删可能切断训练追溯。|
|10|`sts2-assets/experiment-logs/combat-self-improve-1`|5,364,817,672|main/g* 的 raw、order 与 confirm/arena。learn_si.py、rp_checks_si.py 与 SI1 六战冷读需要真实轨迹和配对，后继训练与里程碑复验都依赖它们。|
|11|`sts2-assets/experiment-logs/grm-research-2`|4,824,219,152|race/opportunities、accepted/confirm、pool 与公式。evidence2、audit2、crosscheck2 核对问题、失败和配对。移除会破坏样本与程序结果的关联。|
|12|`sts2-assets/experiment-logs/outer-replay-3`|4,754,813,504|study/main/H、chain/main-first 与 main-second。rp_audit3.py、rp_check3.py 及 cases.smoke 追踪 #24 → #73 → #88 → #113。缺件将打断里程碑谱系。|
|13|`sts2-assets/experiment-logs/rep17-capacity-1e`|4,322,506,848|first 和 large 的 features、shards、weights。正式策略冷载 B40 的 score-098304，保护表同时绑定共享特征与父索引。不能撤掉部署或恢复输入。|
|14|`sts2-assets/experiment-logs/outer-replay-2`|4,087,606,264|study/paired/H、chain/all-arrivals、credit 和 family-verify。verify_results.py、rp_credit.py 依赖父代与信用分配，删除会丢失配对和后继来源。|
|15|`sts2-assets/experiment-logs/rep20-outer-2`|3,633,714,912|first/source/train、labels 与 evaluation-reference-stable 的实际构筑、标签及划分。train-surviving-loss.npz 消费原行序与来源，删除后无法还原菜单与幸存样本的对应关系。|
|16|`sts2-assets/experiment-logs/outer-data-1`|3,621,023,864|snapshots/n32768.gz、257 个来源块及 inputs/labels/index。reader.py 依序加载 32,768 个合格世界，删除会破坏训练折、标签和动作带。|
|17|`sts2-assets/experiment-logs/outer-replay-4`|3,343,894,152|主链、缓存和固定对照由 rp_catalog4.py、rp_fixed4.py 交叉读取。删除会切断配对和 RP5 的上游构筑。|
|18|`sts2-assets/experiment-logs/outer-rl-0`|3,202,907,992|train-1、train-G/P、pilot、验证见证与行为检查点。outer-rl-1 的 logged_cards 需要原输入。已缩部分可按轻表读，继续删将损失真实决策与采样概率。|
|19|`sts2-assets/experiment-logs/rep15-portfolio-3-night`|3,142,293,176|3b/training-roster、3a/trials 和 3c 的 learner。训练名册是样本索引，storage-2/trials.py 另存抽查行，不能替代整套训练与筛选输入。|
|20|`sts2-assets/experiment-logs/outer-search-0`|3,084,041,536|study01 的 inventory、qualified、battles/confirm 和 permanent slots。os0_evidence.py、os0_audit.py 查真实动作与升级前后状态，删除会丢失根和配对决策。|
