# OUTER-ROUTE-1 研究交付

[任务书](OUTER-ROUTE-1.md)和[讨论纪要](OUTER-ROUTE-DESIGN.md)按独立包原文保留。结论、局限及执行状态见[结果报告](../../docs/outer-route-1-results.md)。本目录仅供研究和复核，未挂接线上入口或下一项任务。

## 边界与复核

基点为 `abe8e840f625dbdbbe9de0662bbfcb544145e2d1`。本轮作业 `OR1-1797687160248302300` 的唯一本地大件根为 `../sts2-assets/experiment-logs/outer-route-1/main`，以下记为 U。代码不依赖当前系统时区计算剩余预算。开始、绝对截止和单调钟锚点固定在 U/start.json。外置封存后禁止复派。主分析可在不装游戏、不加载模型的环境只读复核。进入本目录执行以下命令。

```powershell
python -B route_ref.py
python -B route_check.py --test
python -B route_check.py results/roster.csv results/clear2.csv
```

同样使用 `clear1.csv`、`reach1.csv` 或 `reach2.csv` 可复核另外三张表。完整本地只读复核需要对应外置根及原项目 Python 环境。

```powershell
python -B -X utf8 verify_or.py check
python -B -X utf8 paired_test_or.py
python -B -X utf8 supplement_or.py
python -B -X utf8 seal_or.py check
```

`verify_or.py` 从两幕原生回执重新构造结局，独立验证 C 阈值、首选动作、入口及配对计数，用第二种列举方法复算区间，再调原包脚本比较四张表。`seal_or.py` 核对封存索引与文件摘要。封存后只使用上述只读命令。

## 实际执行顺序

以下是已执行的工程记录。`python -B -X utf8` 为统一前缀。`register_or.py` 前先建立独占 U 与固定的 start.json，核对压缩包及 SHA256SUMS。`watch_or.py` 用 Windows Job Object 包住整棵生产进程树，按五秒采样电源、系统可用内存、磁盘可用量。关账预留至少 900 秒，额外预留按实测速率算出的尾批与冷启动开销。父封存、停止标志和训练入口保持只读。

1. `register_or.py`、`build_or.py`、`observer_build.py` 和 `history_or.py` 分别做身份核验、原生研究副本、独立原生读回与历史回放。输入清单及 OE0 来源摘要见 `results/history.json`、`history.csv`。CD1 fresh/train 的 Legacy-A2 P0 与本次 ALL96 有后端差异。只按 `sig(["OR1-hist", seed])` 排序取前 3,072 个完整自然训练开局，在原生回放中逐战核对开局、动作指纹、幕二战斗入口与最终状态。未使用旧确认、固定胜路、合成构筑。`results/exclude.csv` 列出所有本轮预留身份，含未选档位。
2. `watch_or.py batch_or control parity` 对同四个全新开局比较父入口与关闭接管的初版。`watch_or.py prepare_or` 提取原生记录及 V7 锚点。`watch_or.py fit_or initial` 固定初始表，`watch_or.py batch_or pilot` 运行十二个共同工程开局，`watch_or.py fit_or updated` 按世界合并九臂经验后仅更新一次。`results/initial.json.gz` 和 `updated.json.gz` 各保存一份解压可读表。`results/anchors.json` 是同敌同阶段参考读出。
3. 初版按本地阶段频率收缩混合遭遇。核对 `run_room_gen.rs` 后用 `legal_or.py` 编译只增加已结算敌名、楼层及房型的接管入口。执行 `exercise_or.py`、`watch_or.py batch_or checked measure`。关闭接管再验四局，复用同十二个工程身份复测最终版速度，第二轮未回灌。`freeze_or.py` 预锁确认名单、参数、依赖、主比较、倒序抽验和分档。开始生产用 `watch_or.py batch_or confirm reverse`。`results/lock.json` 和 `repair.json` 分别记录原锁与纯接口修复，不改锁文件。
4. 地图可能保留同坐标的废弃营火节点。原企图以坐标唯一定位，失败后改用之前实际执行的公开移动 ID。`repair_or.py` 仅解开重名节点，保留已有正确回执，按同一名单补齐未提交的键。`results/incidents.csv` 记录首错与管道连带错误。`follow_or.py` 按封闭区块在独立进程用原生程序回读所有真实动作，复核战斗、幕间、节点、首差与 Boss 入口。未新增模拟战斗。`audit_or.py measure`、`tables_or.py measure`、`detail_or.py measure`、`verify_or.py measure` 在工程域验收分析链。
5. 另在工程域执行 `paired_test_or.py --publish`，穷举公开子图与遇敌边际。完成生产后执行 `tables_or.py confirm`、`detail_or.py confirm`、`verify_or.py publish`、`seal_or.py account`、`supplement_or.py --publish`。补表拆开营火特效和共同抵达后的胜负翻转。写入报告并完成 `seal_or.py publish` 和 `seal_or.py check`。结果仅在本地提交。所有政策程序、生产脚本及分析脚本均保留。禁止在原封存上重建。

## 模型与行动的可复算定义

- 九组共用 Ironclad A10 v0.113.0、公开 NoSL、B2-NBC、Legacy B-XL@32000、REP-5，局内沿用父部署的 ALL96-26121911，只有第二幕精英和 Boss 使用该模块。L 无接管。C 仅处理历史可绑定的双选营火。G 在 C 上增加静态整幕路线。P 与 V 在后缀 1、2、3 下分别使用 β 为 1.8、1、0.75。各组独立跑完整自然局。
- 旧营火要求原生合法 ID 列表与候选一一相等，被遮挡动作不计，且两项可投影、非满血。第一幕 HP 比例小于 0.76、第二幕小于 0.75 时偏好可治疗项。二元得分只有差 1 时越过 0.04。P/V 额外允许仅有丢弃药水按钮。主动用药、离店等混合菜单、遗物触发和特殊选项回退。满血及无有效投影时保留基础动作。升级对象仍沿用 Legacy。G 的价值为当前房间分加 0.94 倍最佳后继，当前公开 HP 和金币用于整条路径。分数顺序见 `planner_or.py` 的 `static`。
- 原生观察者将每次移动到下一次移动前的资源变化记入房间。战斗使用真实战前至结算的 HP 净损。存活战才估计损失分布，死亡吸收。普通及精英战的药水与金币包含房后奖励，Boss 截在结算。未知房转移含其可能触发的战斗。实际逐敌记录另作敌人模型，两个统计视角在同一规划节点只使用一种。特殊战单列。总死亡校准以各类别分列，混合的房间和战斗观测不可相加当作独立战斗。
- 阶段按幕内前八层和以后划分。资源格按 HP 低于 0.50、低于 0.80、其余与持药 0 或 ≥1 组合，商店改按金币 0–99、100–179、180+。每个格先在同一世界内取均值权重。表内每行 `[支持数, 死亡率, 三支存活均值]`，支持数依次为同地区同类全部、同类同资源、同敌同资源、再限制到同阶段、当前工程同格独立世界。后三级历史收缩强度 3、22、14。工程同格至少两个世界才按 n/(n+16) 混入。历史阶段成长中心按全部非 Boss 房间计算，工程阶段至少三个世界按 n/(n+24) 更新。按存活 HP 损失排序分 50%、35%、15% 三支，在每支内同时平均净损比例、药水增量、金币增量、成长量。稀疏格共享先验，存在重复利用的历史观测，权重均为启发式。
- 正式遭遇按地区、强弱、已揭晓身份及原生标签构造等权无放回袋。穷举压缩后的余袋分布，得到规划路径上各次显式遭遇的边际，避免连续同类标签，允许无可替代时按原生回退。未读取预排敌名、世界种子、未来奖励、未展示地图或牌序。未来未知房中潜在战斗对后续袋的占用、敌人与资源之间的隐含相关性未联合展开。下一次真实决策重置为当下公开记录。第二幕沿用 Hive，第一幕区分 Overgrowth 与 Underdocks。
- 真实根按公开 HP、药水、金币和 r=1 插值。格点为 10×3×3×5。用一个共同均匀变量完成四维随机舍入，最多五个节点，保持每维截断后的期望。状态格两端饱和，最低活格 2.5%，药水最多表示 2+，金币以 50、140、220 代表。存活率为 (1−d) 的 r×修正倍率次方，正战损按相同因子缩放，回复不放大。先混合物理质量，再算 m^(β−1) 乘以后继最优值的加权和。m 为零时效用为零。β 改变决策效用，真实胜率只来自自然结算。
- 遗物净增计 1、升级牌净增计 0.55，普通战斗选牌机会前期 0.25、后期 0.10。r 乘 exp(−0.09×当房相对阶段均值的成长差)，再截断到 0.70–1.40。金币只在真实购买形成永久变化时折算。未来营火近似可选基础治疗 30% 向下取整或升级，根营火用真实投影。每幕 Boss 完整转移一次。第一幕击杀后计一次缺血 80% 向下取整的基础恢复，续值为 exp(−1.6×(r−1))×(0.7+0.3×恢复后 HP 比例)。第二幕击杀值 1。未来特殊回复、上限变化及额外触发未精确模拟。精确同分保留原动作，再按原生顺序。
- V 仅在精英及公开 Boss 上使用 RP9 V7 三个冻结种子，在当前真实根将 HP 设为上限，屏蔽主动药，保留被动复活。以预期损失相对历史同敌同阶段均值之差除以均值加 6，乘支持数 n/(n+24)，加 1 后截到 0.7–1.4。每次真实构筑变化后按标准化输入和敌人重新查值。普通敌人与不支持域沿用 P。Boss 诊断使用入战前实际永久构筑的同口径读出，存在同源偏好。

## 表格与大件索引

所有轻表在 `results`。百分数与百分点均乘过 100。`paired.csv` 的 a 为比较名左臂，b 为右臂。主比较 `clear2 / P2-C`。`outcomes.csv` 给全开局、进幕和抵达分母。`resources.csv` 为总量，按行内 n 除得均值。`per_world_act.csv` 为逐开局逐幕分解。地图前沿在首次真实可移动状态计算，精英损失是所选后继降低的精英上界，早期是选择第 1–8 层。`elite_with_2` 和 `elite_with_3` 的空格代表不可行。`events` 按发生选择的楼层去重，`unknown` 统计地图问号。战损单位 HP，死亡以实际归零计，`damage` 只累计正的净损，`won_loss` 是存活战含回复的净损。

`camp.csv` 的 both 行覆盖所有同时有休息和可升级项的决定，其他分类互斥。`restores` 为实回 HP 直方图。可确认的溢出按基础治疗加 Regal Pillow 后截顶计算，与实际回复不一致的单列 NA。`callbacks.csv` 统计实际回调，`cost.csv` 同臂两行重复同一个全臂 CPU 和控制器总时长。`separation.csv` 按同世界完整动作带第一次分歧分类，`first.csv` 为对应净胜。`entries.csv` 每个实际 Boss 一行，`boss_pairs.csv` 只在双方共同抵达同一 Boss 时比较状态，`boss_summary.csv` 包含单臂到达者。`risk` 越低表示预测战损越小，`finish` 死亡计零。`correction.csv` 是 V 根查询，`v_coverage.csv` 和 `v_actual.csv` 取本幕真实遭遇前最近一次有风险修正的决策，分组界线 0.95 和 1.05。`calibration.csv` 与 `by_enemy.csv` 评估共同基础表在观测资源格上的死亡率和存活战损，未加入滚动成长及 V 修正。

治疗与溢出以 `camp_effects.csv` 为准。`all` 覆盖全部实际选择，`dual` 为同时有两个可用选项，`controller` 仅含进入比较的决策。`camp_bonus.csv` 从快照逐条复核初表 NA 项，分列 Stone Humidifier 引发的上限增量与基本治疗，补全溢出。`boss_signs.csv` 的 favor 指左臂 HP、比例、遗物、升级牌或药水更多，risk 则指预测战损更低。共同击破和共同落败合称 same。

根据 `entries.csv` 用 `U/confirm/{world}-{arm}.gz` 及 receipt 校验原始整局。`world.od_entries[index]` 是原生 Boss 构建前快照，`world.tape[:step+1]` 可从合法祖先恢复，`boundary`、`tape` 分别为快照及动作前缀摘要。`U/audit-confirm` 含逐战、逐房和见证。`U/reuse` 按臂保存未来可另行研究的紧凑观察、首差、改选、地图与营火。所有确认世界仍须隔离，未经新授权不回写训练。独立 FULL 在整局进程内检查原始条件战斗及实际战斗，再保留压缩回执、各项计数及真实动作带。未重复保存完整搜索树和所有内部候选战斗。
