# STORAGE-4 保留与损失

按期初物理身份互斥分类。表中 GB 为十进制，精确字节见 [单元表](../experiments/storage-4/units.csv)。保护量是已确认名单、保留见证、指定来源和明确读者的下限，未决余项包括尚无等价替代的独立研究材料。未决量不能直接当作可删空间。

|组|期初|依赖保护|无损处理输入|永久实删|余项待定|无损节省|终扫|
|---|---:|---:|---:|---:|---:|---:|---:|
|C|13.425|4.109|0.827|2.399|6.090|0.375|10.650|
|G|24.942|3.885|0.302|2.166|18.590|0.162|22.614|
|H|49.216|15.371|9.211|0.000|24.633|4.978|44.238|
|K|11.704|6.725|1.329|0.000|3.649|0.620|11.083|
|N|24.627|21.230|0.000|0.000|3.397|0.000|24.627|
|O|37.053|7.948|2.235|4.838|22.032|1.032|31.183|
|P|27.711|2.990|0.000|19.049|5.672|0.000|8.662|
|R|49.137|12.529|0.675|11.078|24.855|0.303|37.756|
|S|34.367|19.827|0.048|0.138|14.354|0.022|34.207|
|X|47.912|6.600|13.812|0.000|27.500|9.639|38.273|
|合计|320.094|101.214|28.439|39.667|150.773|17.132|263.294|

期初等于保护、无损处理输入、永久实删与余项待定之和。无损节省已反映在终扫。仅做 NTFS 存储变更且无收益的试点也计入无损处理输入。终扫未扣交易成本。

## 组别限制与下一步

- **C**　保留 SI1 六战与训练、探索失败、DIVERSITY 及 TARGET-DIAG 对照。需要可复用轨迹与反例等价替代。
- **G**　保留关键模型、研究程序、复用库、曲线复验与数据。继续需逐项确认模型不入选且没有跨研究读者，不能整体淘汰。
- **H**　REP11/17 的精确保护表、REP15 训练名册、REP16 对照仍有用途。需等价迁移和读者冷验，不能以失去有效训练输入换空间。
- **K**　跨实验权重、引擎、原始轨迹、战术标签与清单。有本地路径合同，需先迁移引用并完成真实加载验证。
- **N**　固定面板、真实前缀、技术异常与缓存来源有硬依赖。需先更换读取器并验证全部 origin_run，当前不予退役。
- **O**　RL 训练与采样概率、SEARCH 根、REP20/22/23 菜单和留出划分。继续需逐项无损替代，否则涉及淘汰有效研究输入的新增授权。
- **P**　余下供体、W-safe、Wide、Focus96、T3 与技术异常。再动需要逐个替代后继读取器及配对复验，未替代前保留。
- **R**　H 组、四条首胜、#113、父子谱系与 RP12/13B 的有效标签。再减需要保留完整来源、读者与逐键对照。
- **S**　正式和回退、停靠、训练数据、ORDER、TRACE、DEEP、验证链持续保护。既有授权不能撤掉读者或恢复集。
- **X**　只扫描已确认归属的日志和构建。余项含恢复点和老输入，需证实独占性及可再生性。共享环境、Git、个人文件始终在界外。

所有列出的组别已确认且未执行的高收益批次均为 0。剩余不确定分片须先找出实际读者或证明无损替代。若要接受损失并撤掉仍有独立价值的旧数据集或关键模型，需要按数据集、模型和后果重新决定范围。不得从目标差额推定授权。

## 剩余占用前二十项

按单元而非单文件排序。读者包括实际程序、数据索引、恢复合同及明确保护项。

|名次|项目相对路径|GB|具体保留依据及再删损失|
|---:|---|---:|---|
|1|`sts2-assets/experiment-logs/combat-night-20261224`|24.627|pool/b2、fixed/f1 至 f6 与异常证据。future_panel.py 和 panel_guard.py 按 origin_run 回查 f4、f5、f6。移除会使固定入口及复用预检失效。|
|2|`sts2-assets/experiment-logs/outer-replay-5`|10.187|fixed 的 screen、qualify、confirm，growth/refresh 谱系和 study/supplement/H。rp_catalog5、rp_cache5、verify5 与 RP12 查父节点，缺失将割断构筑来源与后代。|
|3|`sts2-assets/experiment-logs/grm-1`|8.742|Small 对照、全臂终点、复核曲线、墙钟配对、预测和训练输入。frozen.json、deployment_lock.json 与 tables/resume.csv 绑定入选与冷恢复点。再删影响曲线对照和模型复用。|
|4|`sts2-assets/experiment-logs/rep11c-v1`|8.421|F1/F2 明细中的 encoded，另有 natural-packed 和 development-panels。protected.json.gz 与恢复读取链保护父样本。继续删除会丢失原索引和编码映射。|
|5|`sts2-assets/experiment-logs/outer-bv-9`|7.365|G0013/fit/frozen.json 的三套网络、训练输入与既有 error 状态。train9.py 和停靠恢复链需要，不能把原故障当作废弃实验。|
|6|`sts2-assets/experiment-logs/combat-data-1`|7.194|night/shards 的 third-fresh、legacy、catalog/table.bin 及 paired。战斗数据分片索引和 COMBAT-TD-1 的 paired.py 保留真实观察、动作与配对。删除会损失可复用训练来源。|
|7|`sts2-assets/experiment-logs/combat-por-2`|5.694|T3 训练原件、AF 和 AD 的 Safe 行由 reader2.py、DEEP-1、POR-3 读取。AN、DV 仍含独立分歧与配对证据，未获等价替代。再删将损及训练和对照。|
|8|`sts2-assets/experiment-logs/outer-bv-8`|5.570|training、cache 和 confirm。catalog8.py、cache8.py、OUTER-DATA-1 读取原来源，其中 5,032 个合格世界来自 BV8。再删可能切断训练追溯。|
|9|`sts2-assets/experiment-logs/combat-self-improve-1`|5.365|main/g* 的 raw、order 与 confirm/arena。learn_si.py、rp_checks_si.py 与 SI1 六战冷读需要真实轨迹和配对，后继训练与里程碑复验都依赖它们。|
|10|`sts2-assets/experiment-logs/grm-research-2`|4.824|race/opportunities、accepted/confirm、pool 与公式。evidence2、audit2、crosscheck2 核对问题、失败和配对。移除会破坏样本与程序结果的关联。|
|11|`sts2-assets/experiment-logs/outer-replay-3`|4.770|study/main/H、chain/main-first 与 main-second。rp_audit3.py、rp_check3.py 及 cases.smoke 追踪 #24 → #73 → #88 → #113。缺件将打断里程碑谱系。|
|12|`sts2-assets/experiment-logs/rep17-capacity-1e`|4.323|first 和 large 的 features、shards、weights。正式策略冷载 B40 的 score-098304，保护表同时绑定共享特征与父索引。不能撤掉部署或恢复输入。|
|13|`sts2-assets/experiment-logs/outer-replay-2`|4.100|study/paired/H、chain/all-arrivals、credit 和 family-verify。verify_results.py、rp_credit.py 依赖父代与信用分配，删除会丢失配对和后继来源。|
|14|`sts2-assets/experiment-logs/rep20-outer-2`|3.634|first/source/train、labels 与 evaluation-reference-stable 的实际构筑、标签及划分。train-surviving-loss.npz 消费原行序与来源，删除后无法还原菜单与幸存样本的对应关系。|
|15|`sts2-assets/experiment-logs/outer-data-1`|3.621|snapshots/n32768.gz、257 个来源块及 inputs/labels/index。reader.py 依序加载 32,768 个合格世界，删除会破坏训练折、标签和动作带。|
|16|`sts2-assets/experiment-logs/outer-replay-4`|3.553|主链、缓存和固定对照由 rp_catalog4.py、rp_fixed4.py 交叉读取。删除会切断配对和 RP5 的上游构筑。|
|17|`sts2-assets/experiment-logs/outer-rl-0`|3.203|train-1、train-G/P、pilot、验证见证与行为检查点。outer-rl-1 的 logged_cards 需要原输入。已缩部分可按轻表读，继续删将损失真实决策与采样概率。|
|18|`sts2-assets/experiment-logs/rep15-portfolio-3-night`|3.142|3b/training-roster、3a/trials 和 3c 的 learner。训练名册是样本索引，storage-2/trials.py 另存抽查行，不能替代整套训练与筛选输入。|
|19|`sts2-assets/experiment-logs/outer-search-0`|3.084|study01 的 inventory、qualified、battles/confirm 和 permanent slots。os0_evidence.py、os0_audit.py 查真实动作与升级前后状态，删除会丢失根和配对决策。|
|20|`sts2-assets/experiment-logs/outer-replay-12`|3.015|night-v3 的样本回执、有效标签、原始观察和入选模型。rp_verify12 与 STORAGE-2 的 evidence.iterate 需要连接键，进一步删除会破坏标签与样本对应。|

## 永久实删与替代物

|阶段|实删文件|实删分配字节|保留及放弃的能力|
|---|---:|---:|---|
|pilot|3|18,714,624|GRM-1 首批。保留曲线、JSON 和端点，失去这些中间步的精确续训。|
|grm|83|949,022,720|GRM-1 非入选中间权重和优化器。保留 Small、首尾、恢复、墙钟配对及关键指标点，失去逐点续训。|
|dense|475|786,051,072|GRM-5 和 MECHANISM-LEARN-1 的普通中间点。保留盲测固定点、诊断、恢复、极值与端点，失去对应步优化器及随机游标。|
|cargo|1,978|6,346,362,880|21 个实验的编译中间库。保留依赖文件、指纹和原执行器。再次构建可能需要重编，旧整包不再逐字节完整。|
|rp9|651|1,038,368,768|RP9 复用原标签轻表和票据。失去候选树、条件 B/C 和实际路径详细证明，保留真实标签、入口查询、行动和结果。|
|rp12|23,533|7,618,740,224|RP12 复用原标签轻表和票据。失去候选树、条件 B/C 和实际路径详细证明，保留标签、选择、来源、行动和结果。|
|por|34,782|19,049,123,840|POR-1 保留实际世界、动作带、资源、配对和公开菜单。失去候选展开、详细条件证明和原包逐字节复验。|
|perf|5,142|1,834,840,064|OUTER-PERF-1 保留实际世界、标签、公开决策、成本和块索引。失去基准重复搜索树和条件证明。|
|rl|4,800|2,026,205,184|OUTER-RL-0 保留实际菜单、动作、奖励、采样概率和关联。失去搜索日志中的逐候选 options 和 scores。|

逐条原路径、SHA-256、批号、替代物及损失见本地 paid.gz 及意向。原有封印、历史级别和技术问题维持原状。授权移除的原件会令要求完整旧包的历史验证器报告缺件。逐项对照本轮映射，不得把这些旧实验重新标为 FULL。

## 无损处理

|类别|处理文件|逻辑字节|物理节省字节|
|---|---:|---:|---:|
|array|33|548,979,189|464,449,536|
|arrays|2|46,854,976|0|
|capacity|2|5,663,688|8,192|
|corpus|2|984,687,326|816,742,400|
|dag|1,024|299,628,709|189,452,288|
|earlier|37|428,474,116|363,905,024|
|index|22|1,443,106,816|807,284,736|
|infra3|164|2,086,664,041|1,438,232,576|
|label|3|80,488,986|46,739,456|
|label4|281|1,162,296,244|541,548,544|
|matrix|15|375,670,059|324,292,608|
|oldbank|19|453,180,541|386,498,560|
|pe|1,453|4,855,894,754|2,222,968,832|
|prefix|10|284,003,772|193,740,800|
|rep11c|16,384|2,559,482,613|1,045,032,960|
|rep16|2,127|4,281,117,458|2,605,670,400|
|scores|3|131,657,775|106,979,328|
|trace|108|125,542,150|53,542,912|
|transport|9,550|8,221,853,009|5,524,676,608|

日志、历史编译件、未压缩数组、索引和部分编码样本均保持路径、文件 ID、时间和逻辑内容。初次试压的首批 3 项在关句柄后发现分配量结算时点不同，逐项重开核对并单独记入对账回执，未重复处理。低收益类型不扩大。rep9b1-production-v1/catalog.sqlite 有事务辅助文件，未动。
