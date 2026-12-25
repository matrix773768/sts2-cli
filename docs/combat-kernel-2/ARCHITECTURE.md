# COMBAT-KERNEL-2 的执行路径与字段合同

## 冻结参照

外部原件为 KERNEL-1 fast，来自 n12 的受控 overlay。h2 在同一个 release 内保留 P、RC、V、H。P 的 cap 为 192。全宽固定 N2816m28，POR mode 2、variant 6、anchor 0，开关分别为 3、35、99。低两位沿用局外事实共享和 C 预判重。32 选择观察，64 选择 Active FIFO。没有修改原生结算、Actor、风险偏好、排序、平局、剪枝规则或任何模型。没有引入其他求解器的代码或权重。

真实局的 Driver 不交给分支复用。搜索从 Environment::search_copy(salt) 的独立副本开始，按旧规则替换规划随机流、blindfold_root、deferred_draw_order。裸露的真实隐藏顺序不进入新观察、去重或选择器。全宽分支每次固定执行 Environment::apply_public_action → RunManager::take_action。REP12_OPEN、SPECULATIVE、KNOWN 及预抽牌回调在停点还原。未知抽牌、机制随机、OpenSettled 和 PLAN_C 沿用原生捕获，条件报价和真实动作仍由父程序完成。

## V 的实际读集

| Frame 字段 | 读者与时机 | 可见性、失效与改动 |
|---|---|---|
| key | Driver::step / vstep 执行前和 Environment 的物理版本比较 | 内部版本，动作后失效。跨版本拒绝，快照恢复前一代。不能作政策输入 |
| run | 初始计划、公开局外事实、边界 | Arc<RunFacts>。只有 RC 原来允许的 PlayCard、DrinkPotion、EndTurn 在同战斗内共享。选择、丢药等重新投影 |
| combat | all_ranked、排序、行动绑定、费用、目标、多段和触发后的可见内容 | 每次从新原生状态生成公开手牌、敌人、角色、能量、能力、遗物和药水等。普通分支省掉未读的 bag、top、bottom、discard、exhaust。combo 排序可能读取其他区的 PerfectedStrike 留在手上时仍造全 Board。选择保留全 Frame |
| map | 重导航、局外消费者 | 同战斗只读 Arc，普通步不再遍历地图。原生完整投影负责刷新 |
| menu | native_index、por::pin、可见行动绑定、排序、实际 take_action | 原生 get_available_actions 每步生成，保留菜单顺序、每个槽、手牌位置及目标实例。禁止按牌名合并 |
| targets | offered_deck_index 局外牌组选择 | 与战斗 RunAction 的目标索引分开。普通战斗不消费此向量，选择和完整投影仍从旧路径生成 |
| history | 规则层历史、实际执行、完整观察和重放 | Environment.history 保留原格式并随状态复制，仅省去投影到临时 Frame 的副本。尚未取消逐步格式化 |
| offers | 局外奖励、选择位置、范围 | 普通步为空，强制选择和离开战斗时回完整 project |
| masked | 导航取消、actor 下标映射 | 重复导航、已屏蔽动作、无战斗或相位切换退回原入口。普通战斗为 None |

V 保留 Driver 的分支复制与队列结构。公开构造在 search_board 中直接省掉未用牌区，没有先生成全量再清空。轻量 Frame 只传给冻结的规划读者，不能作为通用推理输入。边界复用的是原生战斗状态。C 碰撞照旧做完整相等检查，非重复才调用 public::boundary_board 和 CardTable::encode，重新生成完整牌区和合法的已知顶底。规则、模型和条件报价需要的信息不会从空向量猜测。诊断版 Tape::witness 在另一份父状态上重建完整观察，比较下游读集、原生战斗状态和边界。未使用的目标和牌区只由完整入口负责。

## H 的持久工作区

- active_plan 直接从冻结 open_plan 生成，保留真实 VecDeque、候选队列预算、优先动作连续执行、兄弟入队、尾部计数和去重。仅用于没有动态调度的 mode 28。没有全局缓存、通用并行搜索或撤销栈。
- 每个根保存未污染的盲化 anchor，创建一个可变工作区。Rc<(Active, Frame)> 是队列父柄，记录路径、原生动作号、名次、参考标志和局部位置。恢复时 Rc::try_unwrap 独占移动，否则克隆活跃区。普通连续动作直接在安装好的 combat 上运行。保留兄弟才生成新快照，出队后不共享可变内容。用所有权避免悬空槽。离开战斗后重置工作区。
- Active 内联 4,232 字节，包括原生 CombatState 4,192 字节及历史向量头、版本和 opening。玩家、敌人、实例 UID、手牌和抽弃消耗区、费用、计数器、遗物、选择、事件、盲化随机流都保留原有规则表示。工作区持有局外 RunManager、地图、导航和上下文，原生动态容器仍会分配。没有将所有监听器、行动缓冲或事件池化。没有实现逐字段活跃槽压缩或独立 SoA 规则引擎。H/V 包含队列载荷、活跃状态复制、所有权移动和工作区复用的联合变化。
- h1 首版只接 PlayCard、DrinkPotion、EndTurn、CombatResolveChoice。h2 加 CombatResolveChoiceTakeFirst 和 DiscardPotion。限制检查先于当前动作。手牌超 10 或域外动作由 kernel::prefix 从 anchor 经原生 step 重放已确认的动作，当前动作恰好执行一次，其后本段用原入口。手牌容量和计数器溢出注入是独立诊断模拟。实际引擎计数器仍采用父程序的数值范围。
- 回退记账包括导入次数、回放前缀步数和实际后继。CPU 总额来自提案与策略原始时钟，单次回退另有墙钟。没有把跨线程墙钟误当成独立 CPU。计时版没有逐边影子、分配计数或诊断结果替换。工作区在可用路径上跨兄弟持久存在，尚未证明对其他搜索模式安全。

## 可复演的同父分支

开发入口 0 为 LAGAVULIN_MATRIARCH_BOSS，entry_key 为 f52be9c3a04e3448d6f19c4c459f521594cec387dfeb2934b95394cf221ffce5。见 guard2/proof/0-H-1024.gz 的 nplan.audit2 和 options。根菜单有 7 项。以下两条路径分别使用两张同名打击，排序、费用、实例和目标在本步重新绑定。第一条在 C 边界得到 80 HP。

| 动作位置 | 观测、保留和首次重建 |
|---|---|
| 1，StrikeIronclad | 初始完整菜单和手牌，按 hand_idx 与 target 执行。下一步手里尚有 PerfectedStrike，构造完整 Board，省一次完整 Frame |
| 1，DingyDagger | 消费新费用、当前手牌、敌人和目标。PerfectedStrike 仍在手中，保留 Board，省一次完整 Frame |
| 3，PerfectedStrike | 从原生区结算并更新攻击计数。手里已无这张牌，下一帧只构造窄 Board，再省一次完整 Frame |
| 0，EndTurn | 在预抽牌停点截取 PLAN_C。恢复边界专用全盘并编码，完整候选保持原序 |

兄弟路径 [4,2,3,0] 同样到达 80 HP。路径 [1,1,3,0] 在 guard2/proof/0-H-1152.gz 中还可查到强制回退前缀 [1,1]，回放后 3 是当前动作。该根共 221 步，130 条尝试，92 个 C、38 个未知抽牌。完整 RC、V、H 都从 1 次盲化导入、1 次初始观察开始。RC 与 V 各有 49 次活兄弟父克隆及 81 次共享父恢复。H 有 1 次工作区初始化、50 次含根的活跃区快照、49 次移动和 81 次克隆恢复，入队 7+123，出队 130，连续 1/2/3/4 步的段数为 67/38/22/3。正常没有回退。强制两步后回退运行有 118 次回退、278 次额外原生前缀推进。每个计数均可用相同路径的原始回执和程序分支核对。

## 适用范围

入队微测额外创建一个含路径的单槽队列，测量小段保存与销毁的成本。它与真实 FIFO 中按需共享、移动和连续执行的频率不同。每边读取、状态创建和传输嵌套，无法用微测的局部改进率直接外推整战。没有观察到的未知规则组合仍需逐版本差分。保留完整 Driver、独立冻结版本和拒绝路径。
