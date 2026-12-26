# 复算、索引与资源

工作区 sts2-rep，分支 research/m1-rep-9d2a，基点 29a4b86695da1c9840e61116a5a1b1a831e6c273。任务包 SHA-256 为 1492d99a2857fea5f2043ee51367355a26a0a4f45d7a5f523a16a4b4e24c0953。仅新增本轮目录。原生和研究父资产只读。本轮完整证据在同级 sts2-assets/experiment-logs/combat-solve-3/run01，轻量 ZIP 与校验值在同级 CombatLab25。

## 只读验证

从仓库根执行，使用本机 64 位 Python 3.10、已装依赖及原位构建，保留断言。先核对新增保护及别名。任何身份或权限收紧均停止对应读取。不能用 ZIP 单独运行整战。

~~~powershell
python -B -X utf8 experiments/panel-access-1/access.py
python -B -X utf8 experiments/panel-access-1/test_access.py -v
python -B -X utf8 experiments/combat-solve-3/sealed3s.py
python -B -X utf8 tools/research_assets.py experiments/combat-solve-3/manifest.json
python -B -X utf8 experiments/combat-solve-3/replay3s.py card=RipAndTear
python -B -X utf8 experiments/combat-solve-3/replay3s.py T01
python -B -X utf8 experiments/combat-solve-3/replay3s.py T27
python -B -X utf8 experiments/combat-solve-3/replay3s.py recount
python -B -X utf8 experiments/combat-solve-3/review3s.py
~~~

replay3s 在受限作业中运行，可用 T01 到 T48 单例重启原生和数学服务。recount 重算同一批四阶段开局，卡牌模式只在内存再生。review3s 读原始见证独立还原汇总。sealed3s 另行逐字节读账、验轻文件和 ZIP。结果目录单向封存，不得用 run3s 尝试写回。新实验须另建研究目录及对应预算。

## 固定面板与试验次序

权限来自 PANEL-ACCESS-1，按原字符串双键 require_dev，逐条核对分组、房型、前缀、首帧与哈希。Host 对每个物理请求检查已绑定的入口。仅第一幕 Weak、Normal 各 4,096 个 DEV_ONLY，2,401 个供体及别名不可转为独立验收，4,864 个 do_not_open 供体继续封锁。未开受保护结果，无自然跑局、训练、外部提交或策略替换。

1. scan3s 与父版逐项核对，按真实版本定位失败。随包 audit_gaps.py 输出与 opportunities.txt 一致。此前 519 个单卡标签与 95 个双或三标签均为机会。origin3s 在首次提取前分开发牌和预留牌。原生接口、内容与编译工具链均按构建记录核验。
2. emit3s、exercise3s、gate3s 完成受控与 6 场先导。每场墙钟 33.3–101.5 ms，最慢单报价 13.71 ms，先导峰值 263,180,288 字节。依据资源、6/6 FULL、可复用族和 Normal 机会，在 plan.json 选择 L+。19:12:06 冻结提取器和模板。19:12:08 first.json 记录首次迁移，随即编译。新旧两版源摘要分别见外置 build/prod、build/dev 的 meta.json。
3. map3s 与 cross3s 审查新旧交互，19:15:46 锁定 [版本、输入和选择](LOCK.json)。先导在冻结版重跑，不重复计。T01–34 为开发组，含旧 T17 回归一例，其余避开 SOLVE-2 的 56 个供体。先取组合案例，再优先 Normal、少见机制及敌人。T35–48 为未用作本轮调试的 probe 供体。以公开首帧选样，供体全异，未按结果补位。6 个先导以外的旧版整战从未并入下限。
4. runset3s 按序交替 U/D 先后，检验动作、权重、值、报价、终局与 FULL 一致。cold3s 每场重启，基于物理 tape 复核，复演所有初始未选动作类、有关牌及待选动作。isolate3s 按相同查询核对父版，另在两个开发样本改一个预算。recount3s 对源、字典、阶段、投影和菜单独立重算。review3s 逐项验证证据与表。独立性来自分离的只读复核程序和原生执行，仍共享父版公共编码与物理检查函数，无外部人工盲审。

## 读表

- [CARDS](CARDS.csv) 采用 pool_order.rs 对当前版本的 Ironclad 分支 IRONCLAD_V0111 共 90 种，含基础池，未把衍生、跨职业、无色等并入该分母。面板并集另计 252 种，其中铁甲 83 种。OTHER 为未落入所枚举八个池的对象。scope 表示工程状态，pattern 仅表示处理体匹配。extract-only 还缺外部资格。prior 和 now 是含该卡且放行的入口数。 [VARIANTS](VARIANTS.csv) 是打印参数、变体、附魔、费用、重演、变量等公开字段的 425 个规范键，计数按实例。
- [PIPELINE](PIPELINE.csv) 以牌种计，基础和升级合并。identified 到 panel_search 都只统计生成路径，existing 复用旧代码，played 和 chosen 包含扩展组合的真实行动。other 包括未选动作，也可能由普通旧规则执行。以 D 的实际 play_inner 调用计 uses，含搜索树中的重复结算，不能当作不同状态数。
- [DIAG](DIAG.csv) 的 primary 为原先诊断不全者首个失败，object 是可重叠的可见风险。Normal 包括未知牌种 875、附魔 239、三只 TwoTailedRat 224、不支持的药水组合 97、初始能量 72、减费与重复攻击冲突 63。 [AXES](AXES.csv) 可重叠，[GAPS](GAPS.csv) 按完整标签组合记数，拼接后超过三个分段合并为 longer，完整场外表为 gaps-all.csv。 [PACKS](PACKS.csv) 为最终实际放行的互斥分组。
- [STAGES](STAGES.csv)、[ORIGIN](ORIGIN.csv)、[SCOPE](SCOPE.csv) 分别记录顺序增益、旧编码反事实和分母。automatic 含冻结迁移，final 增加 3 个现有规则的受限检查。joint-old 和 joint-new 需要生成程序与现有检查同时打开。 [BATTLES](BATTLES.csv) 以本轮 T 号标识。 [COST](COST.csv) 墙钟含编码、查询、逐动作校验及原生交互，截止首次终局，后续 FULL 与冷读另计。报价时长包含传输，排除计数读取。D 每场中位墙钟 53.62 ms，最慢报价 40.12 ms。U 对应为 52.65、56.36 ms。非专用性能实验。另见 [先导](PILOT.csv) 与 [束宽诊断](SENSITIVITY.csv)。

## 资源

[资源回执](RESOURCES.json) 记录 24 次守护作业，含受控测试修正。单重作业、单读者，Windows Job 上限 3 GB，启动和发布均检查储备。系统、构建、数据、临时和分页在 C 卷。监测初始 80.098 GB，最低 80.066 GB，重阶段结束 80.066 GB，封存时余量另见 closed.json。物理可用最低 19.04 GB，提交率最高 51.68%，树峰值 305,471,488 字节。分页文件已分配 27,586,502,656 字节，首尾不变。run3s 每 0.9 秒请求检查，STORAGE-5 对正常 tick 仅更新分钟极值，max_event_log_gap 是落盘事件间隔，无法从日志还原每个 tick。全部守护结束均为 GO，未越线。汇总前外置目录 14,645,918 字节，最终字节数和保护、可重建分类见 manifest.json。所有重作业均已退出，未清理历史资产。
