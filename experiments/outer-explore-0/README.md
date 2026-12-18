# OUTER-EXPLORE-0 选牌与协同覆盖调查

[主报告](../../docs/outer-explore-0-results.md) · [任务原文](OUTER-EXPLORE-0.md) · [指标缺失与范围](results/fields.csv) · [封存](results/archive.json)

研究基点 `03eff05629f6f78bab663bc12d390eac58937058`。本目录只调查历史 fresh、原始 train、Legacy-A2/P0。限定 Ironclad A10 NoSL。所有读数都以真实行动带为准。没有建立人工牌组、设定奖励、跑反事实路线、训练、晋级或推送。

## 读表与复演

在仓库根执行。第一条命令只依赖 Python 标准库和 Git 内的匿名表，包含错误动作的负例。其余命令需保留本地父库、原 Python 环境与本轮重资产。不要加 `-O`。复演读取已核验的原生记录，不推进历史世界。

```powershell
$oe = 'experiments/outer-explore-0'
python -B "$oe/check_light.py"
python -B "$oe/seal.py" --verify
python -B "$oe/review.py" --examples
python -B "$oe/review.py" menu ecbee192d83aa466 201
python -B "$oe/review.py" battle 81ac03f59e359826
python -B "$oe/review.py" battle c0165a586bfa1470
python -B "$oe/review.py" battle b2ff9609dd8e76ae
python -B "$oe/review.py" --all
```

`--all` 用四个只读进程从登记、发出、原始公开菜单、动作、永久构筑和局内事件重新计算。它核对原始分区、先导重做、主剂量、标准选取、同店去重、战斗入口与之后的 C。`--examples` 读取一个局外菜单及三场局内战斗。战斗参数为 battle，局外参数为 id 和绝对步。两者均可从匿名表查询。`--verify` 对照本轮封存的源文件、轻表、重资产清单和逐文件散列。

## 数据字典

A 表示 RuptureCard，B 表示 InfernoCard。报告中也有开局面板和战斗面板，引用面板时一律写全称。CSV 采用 UTF-8，`.csv.gz` 是 gzip 压缩，复合字段为 JSON，空白表示不适用或没有值。时点从零计数，楼层为原生全局楼层。`id` 为匿名开局，`battle` 为匿名战斗，`t` 通常为实际世界绝对步。严禁把匿名键、随机键、行动带、终局或兑现字段当选择特征。

| 文件 | 单位及联接 |
|---|---|
| [population](results/population.json)、[manifest](results/manifest.json)、[jobs](results/jobs.csv) | 登记、全量与先导指纹、版本、父引用和资源。分区计数覆盖所有发出者。 |
| [worlds](results/worlds.csv.gz) | 每个 train 开局一行，含终态、先导标志、互斥类别和事件多标签。`*_seen` 只表具名展示。`*_ever` 含随机取得。`*_legal` 按缺牌时的自主机会计。`order` 是首次成套前的持有顺序。`hard_held` 含零 C，`eligible_fights` 为共同携带且有 C。unresolved 的空记录和零只表示未证实，不能当负样本。 |
| [offers](results/offers.csv.gz)、[levels](results/levels.csv.gz) | 按 `id,t,target,slot` 联接，非商店 slot 留空。同一菜单可各有 A、B 一行，按 group 看是否互斥。`faces` 是可见牌面，`projected_cards` 是合法投影，`scores` 按 physical 索引对应原生菜单。`own/mate/prior` 是展示前副本数、配套副本数和是否曾取得。`first_legal` 是本条目初次合法，`with_at` 要求仍缺目标且有配套。`choice` 是取得或最后一次处理，`taken` 核实永久增加。`pre/at_decision/post` 分别为可见时、处理前、处理后两张牌的全部永久副本，每项含原生 ID、等级、费用、基础费用。`field_after` 含 HP、上限、金钱、张数与阶段。 |
| [checkout](results/checkout.csv.gz)、[shop](results/shop.csv)、[shop_credits](results/shop_credits.csv)、[joint_shop](results/joint_shop.csv) | 每次进店每个实际库存项。offers.quotes 依次为步、标价、金钱、能否购买、配套数、促销。charges 为步、快递员、会员卡、折后价估计。`named_buys` 是原生购买序列与净金钱，`purchase_order` 从 1 计。item 的 at_entry 指该商品首次出现，补货另记。shop.resource_short 只对比标价，合法性用原生动作。 |
| [changes](results/changes.csv.gz)、[acquisition](results/acquisition.csv)、[removed](results/removed.csv)、[boss_effects](results/boss_effects.csv) | 只收两张牌任一副本数变化的步。before/after 按 A、B 排列。增量区分首次、丢失后重取与原本持有时添副本。净变化不能区分同名换同名。战后取回不算首次成长。 |
| [condition](results/condition.csv)、[by_act](results/by_act.csv)、[strata](results/strata.csv)、[support](results/support.csv) | 主口径、重遇、辅助菜单与商店对照。yes 为已持有配套，no 为没有。主表一祖先一个方向最多一行。first_by_hold 对每种持有状态各取首次，all 保留重复，shop_entry 按首次展示可买，shop_legal 用首次合法时点。by_act.cells 依次为幕、持有状态、放弃或取得的计数。 |
| [gaps](results/gaps.csv)、[winners](results/winners.csv)、[declines](results/declines.csv) | 同菜单评分分差、胜出项、持有配套后首次标准机会被放弃的菜单。未附未来结果。仅作审计，不是训练数据拆分或未来实验抽样承诺。 |
| [fates](results/fates.csv)、[order](results/order.csv)、[after_gain](results/after_gain.csv) | 互斥归类与交叉统计、首次成套顺序和来源、首次实际获得一张后的重遇。`legal_before_pair` 截至首次成套，含成套那一步。 |
| [landmarks](results/landmarks.csv.gz)、[followup](results/followup.csv) | 每个方向首次选择时均未取得两张牌中的任一张。standard 为标准卡奖，any_entry 补入首次展示即合法且处理前未获得任一张的其他来源。只追踪其后新展示。seen、legal、gain 可交叠，死亡与通关未见不含同屏。 |
| [sources](results/sources.csv)、[origin](results/origin.csv)、[field_counts](results/field_counts.json)、[supplement](results/supplement.json)、[resolution](results/resolution.json) | 可见、可选、选择来源和辅助缺失诊断。supplement 的价格冲突为只看钱与折扣的初筛，resolution 按实际操作面板解释。sources.duplicate 包括丢失后重取，细分看 acquisition。 |
| [partners](results/partners.csv)、[battles](results/battles.csv)、[combat](results/combat.csv)、[use](results/use.csv)、[entries](results/entries.csv) | 历史 P0 正值 C 场次，每场共同携带一行。step 为绝对入口步，order 内为相对步、回合、牌名。same_turn 为同回合分别可用，same_step 为同菜单可用，current_cost_fits 只检查当前能量与当前牌费。 |
| [triggers](results/triggers.csv)、[later_C](results/later_C.csv)、[yield](results/yield.json) | 触发键为 battle、相对 step、步内 position。loss 是实际自损，before/after 是整个效果边界的 HP。力量增益后有多个触发仍按同战同绝对步只算一个后续 C。 |
| [examples](results/examples.json)、[legacy_issues](results/legacy_issues.csv)、[review](results/review.json) | 公开复演、父库内部条件异常与独立重算。 |

## 实现和边界

1. `outer.py` 复用 COMBAT-TRAIN-1 的会话设施和 Windows Job。`rp_register.py` 沿 DATA-1 的 7 轮完成账本、4,000 片 ready、bundle、index、issues 逐层验签。train 开局按 `SHA256(compact_JSON(["OE0-run-v1",整数种子]))` 排序，先导另用 `OE0-pilot-v1`。64 个先导另跑并逐局比较，主表只计一次。
2. `rp_build.py` 在独立副本插入 `world.rs`。只复演旧动作，先观察后执行，每步核对绑定。`rp_tapes.py` 比对终态与旧哈希，`rp_scale.py` 在先导后锁全量。`rp_scores.py` 只读 B-XL@32000，只传公开候选状态。`menus.py` 归并菜单与库存，`rp_tables.py` 和 `rp_stats.py` 出统计，`rp_fields.py` 记录副本和原生动作，`rp_summary.py` 与 `rp_resolve.py` 核对商店与返还。
3. `rp_synergy_build.py` 在复制的原生核心记录回合开始、狱火效果范围、自损来源、撕裂调用和真实力量变化。`rp_mechanism.py` 与 COMBAT-EXPLORE-0 对齐全部共同携带战斗的动作、手牌与 C 步。`rp_chain.py` 核对来源与顺序，`rp_entry.py` 验战斗入口遗物，`rp_yield.py` 对后续 C 去重。
4. `rp_verify.py` 脱离菜单解析器，由旧动作、原生选择前屏幕与时间序列重建关键计数。`rp_check.py` 独立走查选择、事件与入口。`rp_report.py` 用 `review.full` 冷读复核，并另作分幕标准化。独立复算共享已经绑定的原生观测，不提供第二个引擎。`check_light.py` 只依赖发布表。
5. 重资产位于仓库根相对路径 `../sts2-assets/experiment-logs/outer-explore-0/main/`。散列引用相对 `../sts2-assets`。`chain.json` 将每一场 battle 定位到带散列的原生证据块和块内 j。`start.json`、`scale.json`、`inventory.json.gz`、`closed.json` 依次标识启动、锁量、逐文件库存和封存。生产脚本保留原时限和封存保护。验真不会重开生产。
