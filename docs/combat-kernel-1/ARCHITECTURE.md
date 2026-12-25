# 离专用战斗内核还有多远

本轮把通用 Rust 路径中的重复工作拆出来测量。公开信息共享、提前比较和分配器复用均做了开关实验。没有把战斗规则移到独立紧凑状态，也没有量出这种迁移的收益上限。优先做局部实验的理由是便于跟原生路径逐步比对。高频分支的克隆、投影和分配仍然突出，值得继续研究。

## 本机结构

实际构建在外置 run01/build/fast/source。以下文件名均相对于该副本。底层规则由 n12 的依赖提供。

- src/entity_input/frame.rs 中 Driver 持有 Environment、Navigation 和共享地图，内联大小 7,600 B。Frame 另存物理键、公开局内外观察、合法动作、目标、历史、可选项和屏蔽位置。R 让 RunFacts 成为只读 Arc，只有试探路径中 PlayCard、DrinkPotion、EndTurn 在同为战斗阶段才允许父子复用。其余仍重新投影。没有对可变战斗状态共享写权限。
- sts2-core 的 lib.rs、cards.rs 中，CombatState 含阶段、双方、随机状态、实体、牌、能力、遗物、药水、玩家、盟友、敌方 UID 及事件状态。生物、卡牌和能力底层有 Vec。手、抽、弃、消耗、结算区各自用 SmallVec 保存卡牌 UID，内联上限分别为 16、32、32、32、8。置顶和置底各 4，敌人 UID 为 8。达到上限仍可以向堆扩容。类型大小不代表包含动态数据的完整快照。
- src/bin/collect.rs 在兄弟之间共享父节点，出队用 Rc::try_unwrap。能独占则取走原对象，否则 clone Driver。分支保存新父节点仍有复制，动作路径会扩展。出队段同时计入 branch。表内 queue 只覆盖已插桩的子节点调度段。front.rs 中 Registry 哈希定位后做等价复核，Repeated 在 C 边界先核实完整 CombatState，已确认重复才省去公开终点评估编码。碰撞测试把定位键压到同一桶，强制同时走旧编码比较。
- 正常动作进入 environment.rs 的 apply_public_action，内部调用 rm.take_action，并为战斗更新格式化历史。随后 project 检查地图，重新取菜单、公开 Board、目标及历史副本。搜索内仍可见用于屏障、终点、候选和诊断的 serde_json 值。构造值与最终序列化、跨进程传输应分别计量。没有证据表明所有历史都能省略，也没有证据证明 JSON 是主耗时。
- 原有未知抽牌、其他随机事件和 C 的开放搜索停点都经原生屏障返回。保留结果不允许先查看实际未来。计时外影子可读完整状态做差分，不能参与排序。零差分的适用范围为已测试的固定入口和程序版本。

## 对照阅读

本机实现先于这次上游逐文件核对。2026-12-25 经 GitHub 读取 Torch1230/CombatSolver 的 main，版本以各文件 Git blob 标识为准，不把分支名当永久版本。只核对[架构说明](https://github.com/Torch1230/CombatSolver/blob/main/docs/ARCHITECTURE.md)及状态、工作区和搜索存储代码。没有编译上游，也没有导入权重、策略或数据。上游吞吐没有参与任何基准。

| 源码 | blob | 观察和本机差距 |
|---|---|---|
| [CombatHotState.cs](https://github.com/Torch1230/CombatSolver/blob/main/src/HotKernel/State/CombatHotState.cs) | `d77b1f9bee4e759ee0bbe9947378ba9713ce4977` | CopyLiveFrom 先复制 1,128 B 固定区，再按有效数量复制敌人、能力、遗物状态及牌。它与 Driver 的功能范围并不相同，不能直接除出性能倍数。本机没有这样的可替换活跃区。 |
| [HotExecScratch.cs](https://github.com/Torch1230/CombatSolver/blob/main/src/HotKernel/State/HotExecScratch.cs) | `a46166faba270e2b9003e55f939d4006dd231f6b` | 重用洗牌缓冲、监听器、能力变更及选择数组。本机有少量线程局部状态，仍通过通用容器生成观察。 |
| [HotStatePacker.cs](https://github.com/Torch1230/CombatSolver/blob/main/src/HotKernel/State/HotStatePacker.cs) | `970d221811bbbec7c3a0086086d4ad3dd97f2971` | 支持打包、解包、规范化和引用维护。公开 Board 或状态摘要无法用于无损恢复分支。 |
| [HotNodeArena.cs](https://github.com/Torch1230/CombatSolver/blob/main/src/HotSearch/HotNodeArena.cs) | `7cc2f5a0e9233ae37f5621a3cc1ba1fed60231bd` | 用分块租用数组管理节点、父编号、状态句柄和选择。当前 Rc 共用父对象，仍保留路径及完整状态。通用分配器池与按寿命管理的节点池异质，前者负结果不能替代后者实验。 |
| [HotParallelExpander.cs](https://github.com/Torch1230/CombatSolver/blob/main/src/HotSearch/HotParallelExpander.cs) | `6842958dd911e7c5e302c8f742ca3e7e5feeb843` | 工作器私有执行缓冲、选择探测与结束回合前缀、临时状态区。当前按供体并发，尚未对单根展开做保序并行。 |

## 建议的下一步，均未实测

1. 先以现有规则为唯一语义来源，给规则增加只依赖必要战斗字段的接口。把不变卡牌定义、区外数据及低频事件历史与高频变动区分开。给常见局面做一次无损导入及导出，保留 UID、计数、触发次序、随机流和选择状态。不能表示时从未污染父节点重走原生路径。
2. 对相同动作带比较按活跃区复制、写入日志回滚和现用克隆。每工作器复用合法菜单、选择、洗牌和触发缓冲。以每条边实际读写字节、分配、回退率及转换开销决定是否扩大覆盖。先解决不产生随机结果的动作，再单测结束回合、抽牌与复杂事件。
3. 试验按寿命分配的节点和快照区，动作路径用父编号回溯。将公开投影和 JSON 按消费者需求延迟生成。只有相同的公开历史和相同的停止合同才能复用前缀，过首个未知点必须分开。保留完整比较及固定顺序。
4. 若只加速推进区段，开发生成墙钟占比约 49.4%。即使该段快 10 倍，整个生成约 1.80 倍，极限约 1.98 倍。若目标为整段 10 倍，按串行占比至少要覆盖 90% 且被覆盖部分几乎无成本。完整决策还包含报价及神经网络。这里给出的是固定工作集上的条件估计。实际提速需要把命中、回退、投影和端到端提交都放回验证。

尚未启动上述重构。
