# STS2 AI · 历史研究总账 · r2

2026-12-23　/　64 个问题　/　120 个仓库证据入口

判断一项旧设计能否继续，先看它改变了哪一步，再看它在哪个对照上通过了验证。这里把研究问题与实验编号分开，多个实验可以回答同一问题，同一个实验也可以支撑多条结论。

2026 年 12 月 23 日修订 2。保留原总账的 64 个问题与版本定位，依据本机 1defb018、85d1ff11 和 XL 暂停回执更新 B14、B15、B16、P09。历史结论限于原实验的版本和分母。本快照不监测进程，未逐项重跑历史实验。

历史基点　[matrix773768/sts2-cli @ 0cde9870](https://github.com/matrix773768/sts2-cli/tree/0cde9870153f15e14776d823e2fc4f771c5d46eb)　·　[REP-OUTER-OFFICIAL.JSON](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/configs/rep-outer-official.json)　·　[CODEX_HANDOFF](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/CODEX_HANDOFF.md)　·　[COMBAT-ORDER-DESIGN](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/combat-order-design.md)　·　[THROUGHPUT-ROADMAP](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/throughput-roadmap.md)　·　[BV-LONG-TERM](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/bv-long-term.md)

本地增补截至 `85d1ff11721e2551f5f21b0851866765d198843d`。新增证据可直接打开本地文件，来源名保留固定提交链接。[版本索引](../README.md)

## 本机交接进度 · 2026 年 12 月 23 日

- B14　DATA-1 已收齐 32,768 个合格训练世界并封存。历史复用 5,032 个，新增 27,736 个。生产速度见 P09。
- B15　XL-1 保持手动暂停。2,048、4,096、8,192 三档已经完成，16,384、32,768 与后续 512 组开发跑局尚未执行。请勿将 REF-1 的同名规模误计入 XL-1。
- B16　REF-1 已完成。在 388 个第一幕菜单上只替换当次选牌，后续沿用正式策略的已有轨迹。L、R1、R2、R3 分别有 139、133、143、142 个两幕胜局。没有新开局或连续接管确认，未修改正式策略。

## 正式入口与目标

- 当前口径为 v0.113.0、铁甲战士 A10、公开信息 NoSL。看从第一幕自然开局到击破第二幕 Boss 的比例。历史设计将 50% 作为近期里程碑，80% 和 90% 作为后续目标，长期追求完整三幕。固定世界的通关记录单列。
- 以 configs/rep-outer-official.json 与 P2 接管报告为准。P2 只管前两幕路线及普通营火休息或升级。选牌沿用 B-XL@32000，升级对象及其他局外行为沿用 REP-5。战斗沿用 B2-NBC，第二幕精英与 Boss 使用 ALL96-26121911，配置引用 W40-TD。入口为 engine/OuterBuild/official20.py。
- 三份独立样本中的正式臂读数分别为 P2 单臂 281/1,024（27.44%，含 1 未决），BV8 的 L 为 524/1,664（31.49%），RESEARCH-2 共同实结中的正式臂为 3,412/11,258（30.31%）。起点、用途和分母不同。它们不能按时间串成模型进步曲线，估计改进请看同期配对。

## 本次找回的关键断点

- C06　已知胜利仍被拒绝。优先追旧 GB2 的执行条件和迟胜反例。P2 限步时出现制胜动作，仅凭两个截断快照无法确定此前连续多少次可兑现。不要直接移植旧阈值。
- B01、B02、B14–B16　原网在本批 592 个菜单上复现正式首选。新配方可降低自然状态预测误差，实际改选仍要单独验收。R2 延长监督时，三牌间换卡与改变拿牌取舍对两幕结果的贡献不同。未经执行的候选不能继承自然标签。
- R06、R08　药水已经做过一次实战限制。需要分清缺药、首战本来就难、奖励估值和后续路线的影响。只看进末战时还有几瓶会遗漏没能过首战的局。
- B07、B10、G11、G13　实测终点有可优化空间，模型自评后悔值又很小。两者用不同面板。最值得保留的复盘对象是能重复实测、存在真实备选、模型判断却不随条件变化的机会。
- P05–P09　队列、Actor 评分、单步物理转移和完整子树要分别查。用户选择同一玩家回合跨根，弃牌无序作为前提。先追正式采集器指纹和已有缓存，整场置换表与近似强剪没有排期。

## 接续顺序与边界

- DATA-1 与 REF-1 已封存，XL-1 按用户安排暂停，固定档完成 66/140。任何恢复都先核对本机新回执及用户后续指令。暂不恢复 XL-1、BV9，暂不启动 OUTER-LEARN 或独立确认。正式策略保持冻结。
- 若下一次决策涉及生产速度，先查 P05–P09 和 C06。若涉及选牌，先查 B01–B02、B12–B16。若要检验滚雪球，先查 R03–R09。若要重启自主学习，先查 C07–C11、R02、R10 和 G13。此为阅读顺序。
- 建议把稳定知识、能改变排序的证据和完整跑局收益分层保存。跨域迁移须写清原任务、目标任务、正式对照及最先失效的一环。举例而言，抽到防御、实际打出、抵消伤害、节省营火和赢下两幕分别需要证据。

## 证据读法与更新

- 按主要问题标一个状态，同一条可同时含已验证的子结论和未解决的后半段。pp 表示百分点。区间按原报告口径，未统一成相同置信水平。固定菜单、同根续战、固定世界回退和从零自然跑局分开比较。技术未决不自动算死亡。
- 原 113 个仓库证据入口固定在 0cde9870，新增入口按来源分别固定在 1defb018 与 85d1ff11。未推送的提交可在本地仓库查看。无链接的名称表示任务书、本机记录或讨论。BV9-DOSE-1、BV9-REP-1、MECHANISM-LEARN-1、GRM-1 与 DIAG 等部分成绩沿用用户回报。缺少执行回执的条目仍保留不确定性。
- 新增证据时保持编号稳定，记录日期、版本或提交、比较分母、相反结果、正式启用位置和停因。对旧结论仅追加适用范围，保留历史负例。复用前检查 STORAGE-2 后的依赖。未决项目有实测回执才更新状态。

## 状态与研究索引

- **正式**　有正式接管或配置证据。单项独立收益另看对照。
- **实证**　限定面板或指定协议有可复核结果，可能只回答了一个测量问题。
- **局部**　原型或局部机制成立，完整迁移或生产启用仍有缺口。
- **未证实**　试过当前方案，目标收益没有确认，部分方案显著退化。
- **共识**　用户已明确方向，尚缺完整实施或独立验证。
- **假设**　值得检验的解释，不能当成定论或执行授权。
- **暂缓**　有过设计或实验，当前明确搁置或未见启动依据。
- **在途**　已交本地或排队，按最近可见回报登记，未实时监控。

| 线索 | 问题 | 状态 |
|---|---|---|
| C01 | 早期 PPO 已经学到什么 | 实证 |
| C02 | 把攻防需求交给 Actor 能否提高覆盖 | 实证 |
| C03 | 跨越随机屏障与 B2-NBC | 正式 |
| C04 | 二幕困难房的价值学习 | 正式 |
| C05 | ALL96 与偏序监督 | 正式 |
| C06 | 拒绝已知胜利与长循环 | 局部 |
| C07 | 持续替换生产者能否自我增强 | 未证实 |
| C08 | 主动抽牌与机制探索 | 未证实 |
| C09 | 局内能力与入场构筑怎么分开 | 实证 |
| C10 | 选择性跨回合搜索 | 暂缓 |
| C11 | 低成本识别可学战斗 | 共识 |
| C12 | 用 GRM 帮助局内决策 | 假设 |
| B01 | 原版 B-XL 胜在哪里 | 正式 |
| B02 | 固定经验充分训练 | 未证实 |
| B03 | 整体战力与对手条件化 | 实证 |
| B04 | 防御偏好能否直接校正 | 未证实 |
| B05 | 持续改选曾经带来小幅整局收益 | 实证 |
| B06 | 全死菜单与死亡截断 | 局部 |
| B07 | 连续选牌是否有联合收益 | 局部 |
| B08 | V7、Mix-Card 与稳定训练 | 局部 |
| B09 | V8 逐菜单接管与自身高估 | 未证实 |
| B10 | 后悔率与共享未来机会 | 实证 |
| B11 | BV9 长期经验池与剂量 | 暂缓 |
| B12 | B-XL 是否真的在利用构筑 | 局部 |
| B13 | 保留 B-XL 后学习局部改选 | 未证实 |
| B14 | OUTER-DATA-1 正式经验库已封存 | 实证 |
| B15 | OUTER-XL-1 两幕与 TD 已暂停 | 暂缓 |
| B16 | OUTER-XL-REF-1 原版对照与配方复用已封存 | 实证 |
| R01 | 提高第一幕通过率能否保证后续成长 | 未证实 |
| R02 | 局外 PPO 与先验依赖 | 局部 |
| R03 | 整幕资源规划 P2 | 正式 |
| R04 | 随策略更新路线风险分布 | 共识 |
| R05 | 营火该休息还是升级 | 假设 |
| R06 | 跨战斗用药曾经实际干预 | 局部 |
| R07 | 固定世界能否通过三幕 | 实证 |
| R08 | 成长与筛选错误 | 局部 |
| R09 | 正向成长是否可以被主动维持 | 假设 |
| R10 | OUTER-LEARN-1 的全面接管 | 暂缓 |
| R11 | 未覆盖的局外资源决策 | 共识 |
| G01 | 连接机制与学习卡牌表示 | 未证实 |
| G02 | 递归推理与显式计算 | 局部 |
| G03 | 如何保留单卡基础知识 | 实证 |
| G04 | 直接复用动作与响应 | 实证 |
| G05 | 工具调用会遗忘什么 | 局部 |
| G06 | 属性怎么算与何时调用 | 实证 |
| G07 | 从观测主动辨识机制 | 局部 |
| G08 | 复用、改写与调度 | 实证 |
| G09 | 独立问题分析模型 | 局部 |
| G10 | 自主提出并测量解释量 | 未证实 |
| G11 | 整体改善与边际退化 | 局部 |
| G12 | 标准能力跨对手迁移 | 暂缓 |
| G13 | 让模型学会复盘 | 共识 |
| P01 | 历史宿主与当前身份 | 实证 |
| P02 | 动作交换与偏序约简 POR | 局部 |
| P03 | 先选集合再定次序 | 未证实 |
| P04 | 延迟构造、输入复用与宿主成本 | 实证 |
| P05 | 模型缓存已做到同回合跨根 | 局部 |
| P06 | 置换表当前真正的剩余问题 | 共识 |
| P07 | 已选计划继承 | 实证 |
| P08 | 降预算与相同策略加速 | 局部 |
| P09 | 回放、单战与完整开局的吞吐口径 | 实证 |
| P10 | 何时生产多样化构筑 | 实证 |
| P11 | 存储治理和历史重用 | 实证 |
| P12 | 研究继承与独立验收 | 共识 |

## C　局内策略与自主学习

### C01　早期 PPO 已经学到什么　〔实证〕

REP-5 完成 548.9 万条有效决策，观察到前两幕推进。REP-7B.1 夜训在 1,258 个独立自然战斗根比第 36 步多赢 75 场。

**接续**　保留 Actor 学习和专项战斗评估方法。旧策略、幕次和训练合同均有变化，不能用来估现在的两幕通过率。

**出处**　[REP-5](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-5-results.md) · [REP-7B1-NIGHT-FINAL](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-7b1-night-final.md)

### C02　把攻防需求交给 Actor 能否提高覆盖　〔实证〕

REP-9D1 在 768 个新世界，每根九次执行。温度采样额外找到 405 个前沿点，动态需求 Actor 找到 162 个。

**接续**　保留简单采样对照。重新研究需求条件化时同时测同根联合前沿和续战结果。

**出处**　[REP-9D1](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-9d1-results.md)

### C03　跨越随机屏障与 B2-NBC　〔正式〕

CHANCE 逐渐从条件 C 推演扩展至无完整 C 时的首动决策。2.2 在 1,024 对第一幕自然实战中比全 J-B 提高 6.15 pp，部署墙钟增 59.20%。REP-20 记录晋级。

**接续**　保留合法公开条件采样、首动承诺与实际揭示后再决策。旧代价不能代替现机全局剖析。

**出处**　[REP-18-CHANCE-0](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-18-chance-0-results.md) · [REP-18-CHANCE-2](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-18-chance-2-results.md) · [REP-18-CHANCE-2.2](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-18-chance-2.2-results.md) · [REP-20-OUTER-0](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-20-outer-0-results.md) · [REP-OUTER-OFFICIAL.JSON](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/configs/rep-outer-official.json)

### C04　二幕困难房的价值学习　〔正式〕

ACT2-1 曾将历史开发 RMSE 从 18.08 降到 11.53 HP，选点收益未确认。COMBAT-TRAIN-1 的 W40-TD 相对 P0 单战胜率高 7.32 pp。两宽度平均 TD 比 MC 多留 0.274 HP，单独 W40 的 TD 对 MC 区间跨零。现配置引用 W40-TD。

**接续**　区分更换整套价值模型与单独使用 TD 的贡献。局内有效不能外推到局外长程选牌。

**出处**　[REP-22-ACT2-1](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-22-act2-1-results.md) · [COMBAT-TRAIN-1](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/combat-train-1-results.md) · [OUTER-ROUTE-P2](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-route-p2-results.md) · [REP-OUTER-OFFICIAL.JSON](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/configs/rep-outer-official.json)

### C05　ALL96 与偏序监督　〔正式〕

ALL96 对 W96 平均终局 HP 差 +0.265，95% 区间 [−0.089,+0.779]。独立确认 288 次改选无一次由直接可签向的偏序边解释。后续 P2 明确配用 ALL96。

**接续**　只在第二幕精英和 Boss 启用。已采用与单独证明提升是两项记录。近似偏序没有获得在线强剪资格。

**出处**　[COMBAT-ORDER-DESIGN](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/combat-order-design.md) · [COMBAT-ORDER-1](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/combat-order-1-results.md) · [OUTER-ROUTE-P2](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-route-p2-results.md) · [rp_build_co.py](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/experiments/combat-order-1/rp_build_co.py)

### C06　拒绝已知胜利与长循环　〔局部〕

LOOP-2 第四代触及 2,500 步。REP-17 在旧例重现连续放弃 41 次。CHANCE-2.2 三臂均关闭循环保障。REP-19 的研究分支 GB2 在连续第 32 次拒绝且仍有认证胜路时兑现，旧例 4254803293 用 130 步胜，4022011063 缺少已认证胜路仍截断。P2 新例 2020101232 延长至 10,000 步仍未结束。

**接续**　优先复查旧保障在当前入口的启用、触发与重置条件。合法延迟可能多获 HP，旧见证含 +5、+18 HP。不能假定新例满足连续门槛。改动正式策略需另验。

**出处**　[REP-14-LOOP-2-LARGE](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-14-loop-2-large-results.md) · [REP-17-CAPACITY-REVIEW](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-17-capacity-review-results.md) · [REP-18-CHANCE-2.2](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-18-chance-2.2-results.md) · [REP-19-BOOTSTRAP-0](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-19-bootstrap-0-results.md) · [OUTER-ROUTE-P2](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-route-p2-results.md)

### C07　持续替换生产者能否自我增强　〔未证实〕

早期 LOOP-2 未确认增长。COMBAT-SELF-IMPROVE-1 十代两种子，末代动态生产者比固定生产者 −0.101 HP [−0.286,+0.083]。消耗和格挡曝光增加。

**接续**　重开前找出有更好候选却没入围、入围却选错、以及续战自身执行失败各占多少。仅延长现有闭环优先级低。

**出处**　[REP-14-LOOP-2-LARGE](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-14-loop-2-large-results.md) · [COMBAT-SELF-IMPROVE-1](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/combat-self-improve-1-results.md)

### C08　主动抽牌与机制探索　〔未证实〕

W 的 2,100 次合法主动抽牌机会中，1,932 次只出现在随机屏障路径。EXPLORE-1 的 E−G 为 −0.012 HP，独立区间跨零。

**接续**　重新研究时同时报告机会、可比候选、实际采用、效果兑现和关闭探索后的独立收益。不要直接给能力牌固定奖励。

**出处**　[COMBAT-EXPLORE-0](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/combat-explore-0-results.md) · [COMBAT-EXPLORE-1](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/combat-explore-1-results.md)

### C09　局内能力与入场构筑怎么分开　〔实证〕

REP-16 在隔离版 v0.114.0 双向接管。SN 来源通过严格核验的 80 个 Boss 入口中，JB 赢 76 个，SN 赢 80 个。JB 来源 81 个中双方各赢 68 个。

**接续**　历史口述的 78/80 应以 76/80 为准。入场存活筛选、版本与资源不同，不能据此排名全局实力。后续可复用双向同入口方法。

**出处**　[REP-16-CEILING-2](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-16-ceiling-2-results.md)

### C10　选择性跨回合搜索　〔暂缓〕

DEEP-SEARCH 已讨论信念、状态合并、概率界、迭代加深、宁静搜索与机制延伸。短期按回合，长期考虑首个关键效果、下一次重击或洗牌。

**接续**　等局外与整局系统更稳定，且有明确延伸可挽回的失败类型再开。未校准的跨深度分数不能直接硬剪。

**出处**　[DEEP-SEARCH](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/deep-search.md) · [REP-14-LOOP-PLAN](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-14-loop-plan.md)

### C11　低成本识别可学战斗　〔共识〕

曾讨论减少缺少可辨差异的双败样本，同时在高胜率战斗中学习微小战损。两者服务不同目标。

**接续**　分别保留稳定减损、胜负临界和困难失败层。用独立键估计分辨率，避免按同一次战果筛选又计分。此处是分层建议，不是既定配额。

**出处**　[STS2-EXPERIENCE-FRAMEWORK](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/sts2-experience-framework.md) · [COMBAT-DIVERSITY-2](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/combat-diversity-2-results.md) · [BV-LONG-TERM](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/bv-long-term.md) · 〔项目讨论与用户批注〕

### C12　用 GRM 帮助局内决策　〔假设〕

已讨论回合伤害与格挡前沿、下回合斩杀概率。当前可核验的 GRM 成绩主要来自受限机制、工具调用和合成推理。

**接续**　先报同一实际战斗批形上的编码、调用和总成本，再看能否挽回原策略错选。不能把 REUSE 毫秒数当作局内网络延迟。

**出处**　[GRM-4](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/grm-4/REPORT.md) · [GRM-REUSE-1](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/grm-reuse-1/REPORT.md) · 〔项目讨论与用户批注〕

## B　选牌、构筑与 B-XL

### B01　原版 B-XL 胜在哪里　〔正式〕

11A 联合评价器 C 对 REP-5 第一幕 +2.12 pp。11B 大库存 C 相对小库存延训 +4.24 pp。11C 自然 B-XL 用 229,345 个有效世界，16,384 新开局比 B-large +2.34 pp，比 B-long Best +1.51 pp。

**接续**　正式沿用 B-XL@32000。11C 是旧战斗后端的第一幕训练。当前 32,768 个开局约为其 14.3%，原配方移植与原规模复现分开记。

**出处**　[REP-11A](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-11a-results.md) · [REP-11B](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-11b-results.md) · [REP-11C](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-11c-results.md) · [REP-OUTER-OFFICIAL.JSON](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/configs/rep-outer-official.json)

### B02　固定经验充分训练　〔未证实〕

11D 累计 131,072 步，新 Best@114944 对原 @32000，独立自然 BCE 改善 0.00623，第一幕只多胜 10/16,384，+0.06 pp [−0.58,+0.70]。

**接续**　保留学习曲线和固定末步。不能从 BCE 更低推出菜单更好，也不能断言模型已到上限。

**出处**　[REP-11D](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-11d-results.md)

### B03　整体战力与对手条件化　〔实证〕

REP-20 的 BV64 从实体机制、敌人查询出发。OUTER-3 有 321,313 条合格标签，整体终局 HP RMSE 从 7.13 降至 DATA 5.53、PROGRESS 5.67。

**接续**　保留战力表示与死亡、存活战损分解。比较同一构筑面对不同敌人的差异和同菜单拿牌改变量要分别计分。

**出处**　[REP-20-OUTER-DESIGN-NOTES](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-20-outer-design-notes.md) · [REP-20-OUTER-2](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-20-outer-2-results.md) · [REP-20-OUTER-3](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-20-outer-3-results.md)

### B04　防御偏好能否直接校正　〔未证实〕

RANK-0 的 Delta 使防御牌选择从 1.08 升到 2.16，第一幕 Boss 抵达后击破率 −6.91 pp，两幕 60→49/512。RANK-1 是另一次 Absolute 保守接管，两幕 70→61/512。两项两幕差区间均跨零。

**接续**　不要把两张表合并。保留对局压力、已具备输出、替代牌和构筑阶段。未证明防御本身有害。

**出处**　[REP-23-RANK-0](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-23-rank-0-results.md) · [REP-23-RANK-0.2](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-23-rank-0.2-results.md) · [REP-23-RANK-1](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-23-rank-1-results.md)

### B05　持续改选曾经带来小幅整局收益　〔实证〕

SEARCH-1 的持续规则在旧后端两批分别 +0.550 和 +0.721 pp，辅助汇总 16,376 对 +0.635 pp [0.269,1.008]。后来 DEPLOY-1 的 S−L 为 −0.59 pp [−2.73,+1.56]。

**接续**　旧策略效果有适用域。后一组区间容纳先前增益，不能声称已被推翻。重测要绑定当代后端和同期开局。

**出处**　[OUTER-SEARCH-1-ARCHITECTURE](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-search-1-architecture.md) · [OUTER-SEARCH-1](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-search-1-results.md) · [OUTER-DEPLOY-1](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-deploy-1-results.md)

### B06　全死菜单与死亡截断　〔局部〕

RP6 建立固定菜单。RP7 主模型相对资源基线省 1.21 HP，相对历史实选只省 0.03。RP8 给 999 HP 恢复部分排序，RP9 修改版在正常满血没有稳定超过 V7。历史能力试算 288 菜单有 164 个 Boss 菜单四项十六键全败。

**接续**　保留标准化挑战作为诊断，正常资源复核。平局动作与回退必须公开，极端 HP 不直接充当部署标签。

**出处**　[OUTER-REPLAY-6](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-replay-6-results.md) · [OUTER-REPLAY-7](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-replay-7-results.md) · [OUTER-REPLAY-8](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-replay-8-results.md) · [OUTER-REPLAY-9](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-replay-9-results.md) · 〔OUTER-ABILITY-0.md〕

### B07　连续选牌是否有联合收益　〔局部〕

RP10 固定三菜单，分键实测穷举比实测贪心省 1.682 HP [0.853,2.508]，同一 M999-N 看三步反多损 0.105 HP。RP11 搭配均值比择优路径省 0.485 HP，区间跨零。

**接续**　保留共享菜单、独立发现键和验收键。区分真实可优化空间、评价误差和搜索开销。真实在线只能用已揭示信息。

**出处**　[OUTER-REPLAY-10](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-replay-10-results.md) · [OUTER-REPLAY-11](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-replay-11-results.md)

### B08　V7、Mix-Card 与稳定训练　〔局部〕

RP12 单菜单 Mix-Card 比 V7 省 0.262 HP。13A 三菜单去均值 MSE 22.71→13.46。13B 增量数据未确认收益。14 调整训练使完整构筑 RMSE 6.84→5.77。DEPLOY 的 Mix-Card 对 L 两幕 67 对 75/512。

**接续**　局部排序、完整构筑与连续跑局分别验收。四种效果不能互相替代，尤其不能只挑改善的指标。

**出处**　[OUTER-REPLAY-12](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-replay-12-results.md) · [OUTER-REPLAY-13A](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-replay-13a-results.md) · [OUTER-REPLAY-13B](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-replay-13b-results.md) · [OUTER-REPLAY-14](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-replay-14-results.md) · [OUTER-DEPLOY-1](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-deploy-1-results.md)

### B09　V8 逐菜单接管与自身高估　〔未证实〕

1,663 对实结中 Progress 对 L 两幕 −3.49 pp [−5.77,−1.20]，共同到二幕 Boss 净少赢 52/1,019。独立重抽 512 对，标准化 N 相对高估 1.38 HP [0.36,2.41]，实际战力差区间跨零。

**接续**　可确认这次接管退化及 N 的相对偏差。是否由自我利用误差、跳过不足或长期冲突导致尚未识别。Adaptive 留待基准可靠后。

**出处**　[OUTER-BV-8](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-bv-8-results.md) · [BV-DIAG-1](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/bv-diag-1-results.md) · [BV-LONG-TERM](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/bv-long-term.md)

### B10　后悔率与共享未来机会　〔实证〕

REGRET-1 已做 339 窗、158,332 条含前缀路径。第一幕最早的 68 个五步窗中 27 个有回改，模型平均损失 0.093 HP。GROWTH-1 用 128 根、每根四后缀两键，证实共享菜单和战斗键降低估计方差。

**接续**　模型对自己后悔与实测损失分开。同一后缀换键已有 13.67% 异号，不能将 15.23% 观察反转都归于未来发牌。

**出处**　[OUTER-BV-8](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-bv-8-results.md) · [BV-DIAG-1](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/bv-diag-1-results.md)

### B11　BV9 长期经验池与剂量　〔暂缓〕

曾让冻结代际生产者生成偏好构筑，后续更新评价器。DOSE 在 G1 固定池从 G1 续训至 T8，多步相对 MAE 2.9577→2.9493，选牌相对 MAE 3.2866→3.3011。用户最后决定停靠。

**接续**　保留可兼容的历史单战标签，未来标签按续策分层。未见等总战斗量、等更新量下更频繁换代的确认。未推定最终代数、现况或最优配比。

**出处**　[BV-LONG-TERM](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/bv-long-term.md) · 〔OUTER-BV-9.md〕 · 〔BV9-DOSE-1.md〕 · 〔用户转交的本地实验摘要〕

### B12　B-XL 是否真的在利用构筑　〔局部〕

GRM-RESEARCH-2 简单牌表可重现历史 82.97% 选择。但在 377 对同菜单分歧里原选与对调独胜 70 比 71。惊逃与战栗重复时转向备选 33/134 与 1/296。

**接续**　这些是特定分歧与入口的证据。两张重锤、两张战斗专注的冲突仍需单独复演，要同时计入提高上手率的好处。

**出处**　[GRM-RESEARCH-2/LOG](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/grm-research-2/LOG.md) · [GRM-RESEARCH-2/CASES](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/grm-research-2/CASES.md) · [GRM-RESEARCH-2](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/grm-research-2/REPORT.md)

### B13　保留 B-XL 后学习局部改选　〔未证实〕

强拿原本被拒绝的首张战栗，一手改选后正式续跑 −3.18 pp。另一项分幕修正连续接管，11,258 对实结净多 58 胜，+0.52 pp [−0.07,+1.10]，另 6 组未决。

**接续**　优先检查相对正式备选的短期和终局净收益。区分只改一手和每菜单都改。该建议未获正式部署授权。

**出处**　[GRM-RESEARCH-2](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/grm-research-2/REPORT.md) · [GRM-RESEARCH-2/LOG](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/grm-research-2/LOG.md)

### B14　OUTER-DATA-1 正式经验库已封存　〔实证〕

2026-12-23，1defb018。分配 32,771 个训练世界，3 个达到步限并隔离，32,768 个合格，含历史 5,032 个与新增 27,736 个。合格新世界对应 348,032 场战斗。开发 3,583 个，工程 64 个，单列。286 个数据块经独立核对。合格训练世界中有 9,838 个通过两幕。

**接续**　生产已达停点。训练集中的通过比例只描述样本构成。复用时按嵌套前缀、祖先与三头掩码核对，未选投影不继承终局。正式口径的生产速度见 P09。

**出处**　〔OUTER-DATA-1.md〕 · 〔12 月 23 日 18:09 阶段报告〕 · [REP-OUTER-OFFICIAL.JSON](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/configs/rep-outer-official.json) · [DATA-1 封存报告](https://github.com/matrix773768/sts2-cli/blob/1defb0185f997d9967514e242b792b381aa594db/docs/outer-data-1/REPORT.md) [本地](../../../docs/outer-data-1/REPORT.md) · [DATA-1 分块账本](https://github.com/matrix773768/sts2-cli/blob/1defb0185f997d9967514e242b792b381aa594db/docs/outer-data-1/tables/admission.csv) [本地](../../../docs/outer-data-1/tables/admission.csv)

### B15　OUTER-XL-1 两幕与 TD 已暂停　〔暂缓〕

2026-12-23 18:17:50 手动暂停。固定档 2,048、4,096、8,192 各完成 22 项，共 66/140，另有临时先导 6 项。8,192 档 SΔ 续训 MC 的自然开发 BCE 为 0.57522，259 个异果根排序 49.65%。592 个菜单中 XS-Ref 跳过 588 次，五种 SΔ 集成均 0 次，L 为 78 次。

**接续**　16,384、32,768 两档和预登记的 512 组开发跑局尚未执行。保留抽样、选点与提名计划。TD95 按 L 的取舍只换三牌排序多胜 3 根，仅作事后诊断。独立确认未开放。恢复前须核对最新授权与断点。

**出处**　〔OUTER-XL-1.md〕 · 〔12 月 23 日 18:09 阶段报告〕 · 〔XL-1 本机暂停及三档验收回执，2026-12-23〕 · [REF-1 同菜单与自然校准](https://github.com/matrix773768/sts2-cli/blob/85d1ff11721e2551f5f21b0851866765d198843d/docs/outer-xl-ref-1/A.md) [本地](../../../docs/outer-xl-ref-1/A.md)

### B16　OUTER-XL-REF-1 原版对照与配方复用已封存　〔实证〕

2026-12-23，85d1ff11。原 B-XL 与 L 首选一致 592/592，两幕异果排序 57.92%。同一批 388 个第一幕菜单，全量 32,768 档固定 4,608 步、三种子概率集成。L、R1 原配方、R2 只改两幕监督、R3 只改普通状态为 XL 节点，一幕胜局依次 327、320、317、327，两幕胜局 139、133、143、142。R2 相对 L 多 4 胜，+1.03 pp，95% 区间 [−2.32,+4.38]。

**接续**　沿用历史每项一次后缀，只替换当次选牌。R2 对 R1 多赢 10 个两幕后缀，双方都拿牌但不同选的 51 根贡献净 8 胜。R3 末步一幕排序 65.09%，等更新点低于 R1。没有可靠超越正式动作的整局证据。节点抽样结合两幕标签仍待验证。592 根不得再作独立确认。

**出处**　〔OUTER-XL-REF-1.md〕 · [REP-11A-ARCHITECTURE](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-11a-architecture.md) · [REP-11C](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-11c-results.md) · [REF-1 研究报告](https://github.com/matrix773768/sts2-cli/blob/85d1ff11721e2551f5f21b0851866765d198843d/docs/outer-xl-ref-1/REPORT.md) [本地](../../../docs/outer-xl-ref-1/REPORT.md) · [REF-1 同菜单与自然校准](https://github.com/matrix773768/sts2-cli/blob/85d1ff11721e2551f5f21b0851866765d198843d/docs/outer-xl-ref-1/A.md) [本地](../../../docs/outer-xl-ref-1/A.md) · [REF-1 配对区间](https://github.com/matrix773768/sts2-cli/blob/85d1ff11721e2551f5f21b0851866765d198843d/docs/outer-xl-ref-1/tables/paired.csv) [本地](../../../docs/outer-xl-ref-1/tables/paired.csv) · [REF-1 改选分解](https://github.com/matrix773768/sts2-cli/blob/85d1ff11721e2551f5f21b0851866765d198843d/docs/outer-xl-ref-1/tables/transitions.csv) [本地](../../../docs/outer-xl-ref-1/tables/transitions.csv)

## R　路线、资源与成长

### R01　提高第一幕通过率能否保证后续成长　〔未证实〕

OUTER-4 的 OV1、Growth 在各 1,024 局第一幕达到 84.18%、84.28%。ACT2-0 新双幕对照，Legacy、OV1、Growth 分别 117、109、112 胜。

**接续**　第一幕存活、第二幕抵达、抵达后击破、两幕总体都要报。不同开局不直接相减。

**出处**　[REP-20-OUTER-4](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-20-outer-4-results.md) · [REP-22-ACT2-0](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-22-act2-0-results.md)

### R02　局外 PPO 与先验依赖　〔局部〕

RL-0 四代后确定性结果同为 13.28%。RL-1 的二幕路线加营火 late 比旧基线 +1.56 pp，单独营火 +0.93 pp 且区间跨零。RL-2 四臂同为 122/1,023。RL-3 移除部署先验显著降分。

**接续**　不能将组合收益全归于学习路线。保留行为克隆独立对照、检查推荐标记和部署先验。旧 RL 与全面接管方案不同。

**出处**　[OUTER-RL-0](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-rl-0-results.md) · [OUTER-RL-1](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-rl-1-results.md) · [OUTER-RL-2](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-rl-2-results.md) · [OUTER-RL-3-RESUME](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-rl-3-resume-results.md)

### R03　整幕资源规划 P2　〔正式〕

九臂 128 开局，P2−营火规则 C 为 +19.53 pp [10.94,28.13]，第一幕平均精英击杀 1.12→1.77，营火 2.88→3.70。随后单臂 281/1,024，742 败、1 未决。

**接续**　P2 接管前两幕路线和普通营火休息或升级，具体升级对象仍走原策略。单臂 27.44% 不能确认配对增益大小。

**出处**　[OUTER-ROUTE-1](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-route-1-results.md) · [OUTER-ROUTE-P2](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-route-p2-results.md) · [REP-OUTER-OFFICIAL.JSON](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/configs/rep-outer-official.json)

### R04　随策略更新路线风险分布　〔共识〕

原 V2−P2 为 −7.03 pp，P2 使用冻结公开资源规划表。用户已要求局内与选牌策略更新时重审战损分布。

**接续**　生产策略保持冻结。仅在新策略确定后，比较同房型、幕次、HP、资源层的风险校准及实际路线变化。尚无新表优于 P2 的结论。

**出处**　[OUTER-ROUTE-1](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-route-1-results.md) · [OUTER-ROUTE-P2](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-route-p2-results.md) · 〔OUTER-ROUTE-1.md〕 · 〔项目讨论与用户批注〕

### R05　营火该休息还是升级　〔假设〕

SEARCH-0 在 123 个合格祖先的末营火二选一，K64 对标准化 Boss 击破率 −0.032 pp，区间跨零。人类与观战个案提示同样 HP 可能对应不同需求。

**接续**　研究同一构筑和敌人的入场 HP—胜率曲线，保留药水、自伤与低血触发。分开估计升级替代价值、过幕恢复和实际续跑。未确认存在通用阈值。

**出处**　[OUTER-SEARCH-0](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-search-0-results.md) · [OUTER-ROUTE-P2](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-route-p2-results.md) · 〔项目讨论与用户批注〕

### R06　跨战斗用药曾经实际干预　〔局部〕

RP4 中 218 次末战入口均无药且无可用尾巴。RP5 查到 346 次饮用与 4 次丢弃清空库存。温和限制的 576 次复验多带过 8 瓶，首战救回 13、丢 15，双方连胜均为零。

**接续**　保留局外传递药水未来价值的方向。按下一房、库存、补给和药种决定机会成本，验证跨战斗净收益。旧限制不能证明动态调度有用或无用。

**出处**　[OUTER-REPLAY-4](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-replay-4-results.md) · [OUTER-REPLAY-5](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-replay-5-results.md) · 〔项目讨论与用户批注〕

### R07　固定世界能否通过三幕　〔实证〕

RP0 尚无全胜，RP1 事后找到四条原生完整胜路。RP2 空档案等预算多父 H 解出 1/12，简单 C 为 0/12。RP3 失败父代谱系 #113 独立连胜 14/48。

**接续**　保留失败后代与多父、多样化档案。已知固定世界可解、固定入口重复战斗与全新 NoSL 整局是三个终点。

**出处**　[OUTER-REPLAY-0](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-replay-0-results.md) · [OUTER-REPLAY-1](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-replay-1-results.md) · [OUTER-REPLAY-2](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-replay-2-results.md) · [OUTER-REPLAY-3](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-replay-3-results.md)

### R08　成长与筛选错误　〔局部〕

RP4 在旧商店节点重新生长出两条稳健路线，完整模型对首战进度排序 66.73%，资源基线 63.18%。RP5 联合模型把一个原局进入末战的候选排到第 28 位。

**接续**　保留 H 和独立连战门槛。先定位路线未生成、短筛漏掉或测量噪声，再考察长期评价器。P/Q 保留离线用途。

**出处**　[OUTER-REPLAY-4](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-replay-4-results.md) · [OUTER-REPLAY-5](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-replay-5-results.md)

### R09　正向成长是否可以被主动维持　〔假设〕

已出现路线同时改变生命、精英与营火的例子，尚不能确认成长临界点或单张牌的长程因果链。用户提出抽象资源干预与真实卡牌、遗物、升级机会并存。

**接续**　保留同根后代，先记短期战损、升级与遗物，再记抵达和通关。不能单按精英数、升级数或幸存者资源定优劣。

**出处**　[BV-LONG-TERM](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/bv-long-term.md) · [OUTER-ROUTE-1](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-route-1-results.md) · 〔GRM-BRIDGE-1-DISCUSSION.md〕 · 〔项目讨论与用户批注〕

### R10　OUTER-LEARN-1 的全面接管　〔暂缓〕

已有全局外行为克隆、克隆独立对照、脱离先验后自主 PPO 的任务书。后续明确暂停。后来的专项选牌与路线实验只覆盖部分问题。

**接续**　保留同一轮克隆及 PPO 的历史意向。历史基线、训练资格、先验与 P2 接口都需重新核对。当前先看新 B-XL，不自动恢复。

**出处**　〔OUTER-LEARN-1.md〕 · 〔OUTER-LEARN-DESIGN.md〕 · [OUTER-RL-3-RESUME](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-rl-3-resume-results.md) · 〔项目讨论与用户批注〕

### R11　未覆盖的局外资源决策　〔共识〕

正式 P2 仅调整路线和普通营火二选一。升级对象、商店、事件与特殊选项沿用原路由。人工复盘已指出升级打击、未联动升级过渡牌及药水购买等疑点。

**接续**　这些是已知覆盖缺口和复盘假设，未估计收益排名。若研究某类决策，以同菜单真实备选和后续机会为单位，区分规则缺口与择优失误。

**出处**　[OUTER-ROUTE-P2](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-route-p2-results.md) · [REP-OUTER-OFFICIAL.JSON](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/configs/rep-outer-official.json) · 〔项目讨论与用户批注〕

## G　GRM 机制与推理

### G01　连接机制与学习卡牌表示　〔未证实〕

BV9-REP-1 的极小连接通道在 503 个菜单中改选 0 次，消耗触发有效记录仅 170。MECHANISM-LEARN-1 未见搭配综合误差 0.568→0.539，机制族方向不一致。

**接续**　保留公开统一语法、资源节点和局部监督。先检查机制覆盖与未见搭配数量，再解释泛化。数字来自用户回报，任务书只证明设计。

**出处**　〔BV9-REP-1-DISCUSSION.md〕 · 〔MECHANISM-LEARN-1.md〕 · 〔用户转交的本地实验摘要〕

### G02　递归推理与显式计算　〔局部〕

GRM-1 受限伤害 MAE 随 Small 深度 1→8 从 1.8716 到 1.7924，Fixed 为 1.633。DIAG 用预测次数乘公开层数，根错误 1,058→222，改选全在无惧疼痛与 Fiend Fire。

**接续**　保留离散事件、精确计算和分支分别推演。尚未证明递归超过同容量对照，局部修正集中在单一配合。

**出处**　〔用户转交的本地实验摘要〕 · 〔GRM-5-DISCUSSION.md〕

### G03　如何保留单卡基础知识　〔实证〕

GRM-2 在 20 对永久留出上零组合练习误差 1.8748→0.0153。后续组合练习使匿名响应全对率降至 25.18%。GRM-3 档案均误差 0.995，纯语法 0.906。

**接续**　锁定已验收基础接口与回归题。单卡预训练的证据和额外实验档案的证据分开保留。

**出处**　[GRM-2](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/grm-2/REPORT.md) · [GRM-3](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/grm-3/REPORT.md)

### G04　直接复用动作与响应　〔实证〕

GRM-3-DIAG 事后对照 A16/K64 原头 0.5231，复用动作 0.2645，连响应一起复用 0.1321。GRM-4 限定原生搭配 57,344/57,344 条完整轨迹正确。

**接续**　统一实体、冻结知识、离散结算可复用。361 种离散查询中 340 种已见，正响应条件均覆盖，不能宣称学会陌生机制。

**出处**　[GRM-3-DIAG-1](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/grm-3-diag-1/REPORT.md) · [GRM-4](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/grm-4/REPORT.md)

### G05　工具调用会遗忘什么　〔局部〕

GRM-5 末期 DH 四答全对 28.48%。DIAG 新 2,048 组 DV 从 L2 末 72.71% 降至 L3 初 30.44%，常规 L2 仍 99.96%。退化题约六成未读齐字段。

**接续**　同时验收常规题、未见结构、干预与停止时机。保留能力和适用条件，避免只缓存固定答案。

**出处**　[GRM-5](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/grm-5/REPORT.md) · [GRM-5-DIAG-1](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/grm-5-diag-1/REPORT.md) · 〔GRM-5-DISCUSSION.md〕

### G06　属性怎么算与何时调用　〔实证〕

RESEARCH-1 合成未见结构 Flat 80.78%、Bind 100%、Bind96 97.49%。移植到 BIND-1 的 B0 在 L5 末仅 18.70%，增加结构分解的 BS 为 100%，整题记忆在该迁移集为零。

**接续**　保留结构分解，注明预设语义角色、示范、执行器。高阶题一例示范后整题记忆也能满分，需用不能直接复述的结构验收。

**出处**　[GRM-RESEARCH-1](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/grm-research-1/REPORT.md) · [GRM-BIND-1](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/grm-bind-1/REPORT.md)

### G07　从观测主动辨识机制　〔局部〕

RESEARCH-1 定向原生回合测试中，528 个可判定例的完整行动树正确数从 302 增至 528，另 144 未决。行动正确仍可能理解错误。

**接续**　同时改了数值读出，未决最坏界也不能保证为正。保留多种解释并用区分性实验检验。不能从可判定子集满分推出全战斗可靠，也不需要替代原生结算。

**出处**　[GRM-RESEARCH-1](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/grm-research-1/REPORT.md) · 〔用户转交的本地实验摘要〕

### G08　复用、改写与调度　〔实证〕

REUSE-1 的 K32 学习调度 57.89%，固定轮换 50.47%。二级库改内部运算层从 31.05% 退到 0.39%。REUSE-2 开放局部改写后综合 13.62%→44.24%，其中固定轮换已有 40.27%。

**接续**　保留原式、局部改写与陌生探索。规则仍由人定义。K128 陌生题和旧来源出现干扰，不能只看小预算总分。

**出处**　[GRM-REUSE-1](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/grm-reuse-1/REPORT.md) · [GRM-REUSE-2](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/grm-reuse-2/REPORT.md)

### G09　独立问题分析模型　〔局部〕

REUSE-3 固定目标经验，渐进预训练冻结 G 对从头 D 提高 1.28 pp [0.69,1.87]，净增 177 次成功中有 169 次伴随入围变化。

**接续**　保留候选筛选与干预预测接口。总算力经济性、从无组织经验寻找近似对照和真实游戏转移仍待证。

**出处**　[GRM-REUSE-3](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/grm-reuse-3/REPORT.md) · 〔项目讨论与用户批注〕

### G10　自主提出并测量解释量　〔未证实〕

BRIDGE-1 的 96 个程序全部涉及同一单目标敌人谓词，第一主成分占约 90.5%。256 组自然局 M−X 为 −0.79 pp，M−L 为 −10.63 pp [−16.93,−4.33]。

**接续**　保留可执行定义、资源利用和局部候选变化。不能从公式个数推断覆盖，也不能把混合模型输给 L 全归因于解释量。

**出处**　[GRM-BRIDGE-1](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/grm-bridge-1/REPORT.md) · 〔GRM-BRIDGE-1-DISCUSSION.md〕

### G11　整体改善与边际退化　〔局部〕

BRIDGE-DIAG 352 个独立菜单。人工基础量使单项绝对误差降 0.2373 HP，差值 MAE 却升 0.1840。恒零 6.6241 优于 X 的 7.0670。42.28% 同损，31.49% 双死，后者包含在前者中。

**接续**　独立保留确能解释现象的程序。352 次中 299 次起手有正印刷格挡牌，148 次首回合打过这类牌。上手、打出、有效防御、通关分别验收。

**出处**　[GRM-BRIDGE-DIAG-1](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/grm-bridge-diag-1/REPORT.md) · [GRM-BRIDGE-DIAG-1/KNOWLEDGE](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/grm-bridge-diag-1/KNOWLEDGE.md)

### G12　标准能力跨对手迁移　〔暂缓〕

ABILITY-0 已试算，ABILITY-1 曾拟用相同测量战斗，比较只用终局 T 与加入第 1、3 回合指标的 B3 对留出对手选牌的影响。未找到该协议正式结论。

**接续**　BRIDGE 与这一协议有交叉，但没有替代相同对手留出检验。先确认旧资产可用性及有辨识度的目标，旧时限不自动生效。

**出处**　〔OUTER-ABILITY-0.md〕 · 〔OUTER-ABILITY-1.md〕 · [GRM-BRIDGE-DIAG-1](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/grm-bridge-diag-1/REPORT.md)

### G13　让模型学会复盘　〔共识〕

已有案例、受控反例和观测工具。已同意从真实轨迹学起，围绕反复现象提出可检验解释，再按实际影响确定优先级。尚未见完整自主复盘闭环的独立验收。

**接续**　将现象、候选解释、同根干预、反证和可迁移范围分别保存。先问模型能否预报哪里会冲突，再看能否据此改善选择。

**出处**　[GRM-RESEARCH-2/CASES](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/grm-research-2/CASES.md) · [GRM-BRIDGE-DIAG-1/KNOWLEDGE](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/grm-bridge-diag-1/KNOWLEDGE.md) · 〔项目讨论与用户批注〕

## P　搜索、性能与经验生产

### P01　历史宿主与当前身份　〔实证〕

早期 II-K.5 是 v0.113.1 与 Solver 0.51.5-iik.3b 的集成验收。后续 B2-NBC 和 P2 自然生产对应 v0.113.0。FULL 涵盖指定的实际带与条件报价核验。

**接续**　先查版本、分支、战斗核、权重和验证等级。FULL 表示验证覆盖，不能自动证明假设、泛化或无技术未决。

**出处**　[NOSL3C-IIK5-INTEGRATION](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-nosl3c-iik5-integration.md) · [REP-22-VERIFICATION-POLICY](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-22-verification-policy.md) · [REP-OUTER-OFFICIAL.JSON](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/configs/rep-outer-official.json)

### P02　动作交换与偏序约简 POR　〔局部〕

CORE-1R 简单夹具模拟 −89.7%，正常根仅 −2.84%。1R2 已有睡眠集、弃牌无序多重集及实例重绑定。46 锚点首次覆盖 460 资源前沿点的调用 1,756→1,255。

**接续**　MCS-0 含升级牌夹具旧法只留 9/23 个完整停牌状态，保守原型 19/23。可交换与强牌优先分验。资源覆盖不保证后继等价。

**出处**　[CORE-ARCHITECTURE-AND-TODO](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-core-architecture-and-todo.md) · [CORE1R2-MECHANISM-AND-C-BOUNDARY](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-core1r2-mechanism-and-c-boundary.md) · [CORE-MCS0-COMPLEXITY-SURVEY](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-core-mcs0-complexity-survey.md) · [Tactical.cs](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/experiments/m1-core1r2/Tactical.cs) · [search.py](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/experiments/m1-core1r2/search.py)

### P03　先选集合再定次序　〔未证实〕

REP-12B 每世界转移少约一成，CPU 为开放搜索 1.56 倍，第一幕 −1.86 pp。12D 原集合入围 45/47，完整方案 29/47。12E 每场 CPU 为 R64 0.509、O96 0.409 秒。

**接续**　若未来用 GRM 或集合表示做提案，先看完整可执行见证和总成本，避免只看集合命中。

**出处**　[REP-12B-NIGHT](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-12b-night-results.md) · [REP-12D-DIAGNOSIS](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-12d-diagnosis.md) · [REP-12E](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-12e-results.md)

### P04　延迟构造、输入复用与宿主成本　〔实证〕

THROUGHPUT-1 的联合配置在六工作器留出面板 5.68→8.29 FULL 场/秒。2 的 EK 降低 O96 生成墙钟 10.7%–12.2%，整条 FULL 吞吐只升 2.4%–3.3%。3–5 已研究宿主投影、原生池与调度。

**接续**　保留冷启动、暖态、完整作业、核时和持续窗口。跨版本数据不能串乘。先查正式构建是否含对应改动。

**出处**　[THROUGHPUT-1](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/throughput-1-results.md) · [THROUGHPUT-2](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/throughput-2-results.md) · [THROUGHPUT-3](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/throughput-3-results.md) · [THROUGHPUT-4](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/throughput-4-results.md) · [THROUGHPUT-5](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/throughput-5-results.md)

### P05　模型缓存已做到同回合跨根　〔局部〕

THROUGHPUT-6 X 在 144 场中把 Actor 分支前向 44,052 降至 31,088，同根命中 10,769 次，跨根命中 2,195 次。每个玩家回合清空。

**接续**　不要把前向减少 29.4% 当成跨根净增或整局提速。X 同时改了输入索引，生产版是否启用需核。

**出处**　[THROUGHPUT-6-ARCHITECTURE](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/throughput-6-architecture.md) · [THROUGHPUT-6](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/throughput-6-results.md)

### P06　置换表当前真正的剩余问题　〔共识〕

81,817 次物理转移，同根重复状态 46.03%，重复状态及动作仅 1.70%，相邻根重复状态及动作 6.34%，后者剩余预算全部不同。用户定为同一回合内跨根，整场暂缓。

**接续**　先核实际构建。分开检查后继转移、合法菜单、模型计算和搜索结论。诊断用私有 RNG 不得影响公开选择，保留路径约束、信念与预算。弃牌无序不自动放宽其他牌区。

**出处**　[THROUGHPUT-6](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/throughput-6-results.md) · [THROUGHPUT-6-ARCHITECTURE](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/throughput-6-architecture.md) · [rp_build_co.py](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/experiments/combat-order-1/rp_build_co.py) · 〔项目讨论与用户批注〕

### P07　已选计划继承　〔实证〕

THROUGHPUT-7 的困难负载 5,760 场，26,007 条已选路径中途重搜为零。7.1 队列快路径只提高 0.58%–0.93%。约 35.13% 累计搜索墙钟来自无正式队列的根。

**接续**　普通队列内无需再做同名优化。首动承诺、新公开信息和无入队结果应分别看，不能直接计作浪费。

**出处**　[THROUGHPUT-7](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/throughput-7-results.md) · [throughput-7.1](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/throughput-7.1-results.md)

### P08　降预算与相同策略加速　〔局部〕

LOOP-0 的 O32、O64 在 105 代表根保留 O96 首选 78、89 次。THROUGHPUT-8 二幕普通房 O64 每场省 42.92 CPU ms。FINAL 极低预算三种候选各在 256 入口新增 5 死、挽回 0。

**接续**　较低预算属于研究身份。未证明按现有硬件同战力持续百战每秒，不替换严格一致的自然经验生产者。

**出处**　[REP-14-LOOP-0](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-14-loop-0-results.md) · [THROUGHPUT-8](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/throughput-8-results.md) · [THROUGHPUT-FINAL](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/throughput-final-results.md)

### P09　回放、单战与完整开局的吞吐口径　〔实证〕

FINAL 的 120 个预热入口已有答案并保留条件证明和发布，合计 93.23 CPU ms/战。困难 O96 整 Job 26.92–27.54 FULL 战/秒。ACT2-0 旧八工作器约 1.60 条完整路线/秒，另有独立汇总。 RESEARCH-2 约 0.98 对/秒，含两臂。2026-12-23 的 DATA-1 新生产块按合格开局计平均 1.031 局/秒。XL 暂停后的第 107 块为 0.61 局/秒，临时指定部分工作器使用性能核后，第 111 块至末块为 1.63 局/秒。

**接续**　按同一生产者、验证等级、分母和持续时间比较。DATA-1 的分母是生产块工作墙钟之和。调度调整在不同时间段观察，未随机对照，不能把全部变化归因于绑定性能核或暂停 XL。临时调度已退出。回放不产生独立新样本。

**出处**　[THROUGHPUT-FINAL](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/throughput-final-results.md) · [REP-22-ACT2-0](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-rep-22-act2-0-results.md) · [GRM-RESEARCH-2/LOG](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/grm-research-2/LOG.md) · [DATA-1 封存报告](https://github.com/matrix773768/sts2-cli/blob/1defb0185f997d9967514e242b792b381aa594db/docs/outer-data-1/REPORT.md) [本地](../../../docs/outer-data-1/REPORT.md) · [DATA-1 调度记录](https://github.com/matrix773768/sts2-cli/blob/1defb0185f997d9967514e242b792b381aa594db/docs/outer-data-1/scheduling.json) [本地](../../../docs/outer-data-1/scheduling.json) · [DATA-1 分块账本](https://github.com/matrix773768/sts2-cli/blob/1defb0185f997d9967514e242b792b381aa594db/docs/outer-data-1/tables/admission.csv) [本地](../../../docs/outer-data-1/tables/admission.csv)

### P10　何时生产多样化构筑　〔实证〕

OUTER-EXPLORE 历史 57,595 局 撕裂与狱火 204 局成套，33 局留联动后可学 C。DIVERSITY 建成无战斗多策略池。战斗 open 每核时 91.6 个有效构筑，plain 40.9。分层 T 提到 271.30 个命中/核时，计入校准只剩 180.67，低于 R 的 213.33。

**接续**　两轮命中定义不同。复用校准表前核策略版本和目标分布。合成、反事实和正式自然资产保持独立。

**出处**　[OUTER-EXPLORE-0](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-explore-0-results.md) · [OUTER-DIVERSITY-1](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/outer-diversity-1-results.md) · [COMBAT-DIVERSITY-1](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/combat-diversity-1-results.md) · [COMBAT-DIVERSITY-2](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/combat-diversity-2-results.md)

### P11　存储治理和历史重用　〔实证〕

STORAGE-2 已按当次授权精简，项目净减 101.916 GB，普通实验允许失去完整重放能力。旧链接有效不代表本地重资产仍齐。

**接续**　保留轻量证据与依赖清单。每次重开单独核对权重、读者、原始入口及许可范围。历史清理授权不延续到新目录。

**出处**　[STORAGE-1A](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/storage-1a-results.md) · [STORAGE-2](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/storage-2-results.md) · [RESEARCH-ASSET-MANAGEMENT](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/research-asset-management.md)

### P12　研究继承与独立验收　〔共识〕

CORE §9、COMBAT-ORDER §5 和高吞吐路线图已有设计、反例与停因。后续也同意给探索较大自主权，保留独立验收环境。

**接续**　任务结束同时写明实际接入点、停止原因、反例与重新开启条件。开发反复使用的名单不回到独立确认。正式 NoSL 不使用其他 AI 权重、经验、教师标签或决策规则。

**出处**　[CORE-ARCHITECTURE-AND-TODO](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/m1-core-architecture-and-todo.md) · [COMBAT-ORDER-DESIGN](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/combat-order-design.md) · [THROUGHPUT-ROADMAP](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/throughput-roadmap.md) · [CODEX_HANDOFF](https://github.com/matrix773768/sts2-cli/blob/0cde9870153f15e14776d823e2fc4f771c5d46eb/docs/CODEX_HANDOFF.md) · 〔项目讨论与用户批注〕
