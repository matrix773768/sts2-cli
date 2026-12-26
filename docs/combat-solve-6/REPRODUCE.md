# 只读复核与证据索引

使用 research/m1-rep-9d2a 本轮轻量提交，父版 41c621365e9949e303aff18b0a572ac101b14120。仓库上层为工作区，重件位置是 sts2-assets/experiment-logs/combat-solve-6/run01。轻量包为 CombatLab25/COMBAT-SOLVE-6-results.zip 和同名 .sha256。原生游戏代码、用户存档、二进制及原始面板均不进入轻包。manifest.json 指向外置封条及压缩明细。先检验当前匹配版本，不要拿后续修改的库复核旧版本。

在仓库根执行以下只读检查，保留 Python 断言。

~~~powershell
python -B -X utf8 experiments/panel-access-1/access.py
python -B -X utf8 experiments/panel-access-1/test_access.py -v
python -B -X utf8 experiments/combat-solve-6/sealed6.py
python -B -X utf8 experiments/combat-solve-6/review6.py
python -B -X utf8 experiments/combat-solve-6/alloc6.py
~~~

sealed6 流式核文件长度及 SHA-256，再核对仓库轻件、集合与 ZIP。review6 不导入搜索驱动、规则库或原生模拟器，重算父锁、输入、授权、冻结版本、票数、报价、撤回、逐步支付、角色、迁移和积分。它与生产端共享授权库和原始证据。cold6 另起进程从原生轨迹重放，比较 U 通路与 D 派发、模式 2 独立计费、实际动作和未选边，再核对 D 的事件表。它复用同一数学库、投影和原生引擎，不能发现三者共同的规则错误。独立复核是分离的读者与复演程序，未开独立验收面板。

## 原始顺序

1. 在改库前使用匹配的 sealed_s5 与 review_s5。已核对任务包的 check6.py toy 及 panel 对父版 MOVEMENT.csv，前者 110 项，后者逐行独立集合。当前父版库哈希另按旧结果 ZIP 核验。access 的 4 项测试与双键校验先行。所有 DEV_ONLY 入口读前与登记表对齐，历史 2,401 个开发供体及别名继续排除，4,864 个 do_not_open 供体保持保护。
2. pilot6 锁源和父件，lead6 用隔离诊断种子发现两类各 33 张，select6 用公开构筑先定 4 个历史、16 个新开发、8 个待迁移，去重并排除历史使用供体。G01–04 对应 S22、S35、S02、S09。G05–20 仅研制组。G21–28 的结果在锁后首读，迁移依然属于 DEV_ONLY。
3. 历史 proto 和 r2 的 build、test、stress、mix、dev、proof 分开保存。最终在全新 target-clean、独立 Cargo home、Windows GNU rustc 和 cargo 1.100.1 运行 `cargo test --lib --release --locked --offline -j1`，16/16。工具链与编译日志见 logs。源构建方式见 build6.env 和 clean6。冻结版哈希见 LOCK.json。父版依赖和共享执行器均须保留，重新构建使用独立空输出目录。
4. integrate6 在锁前固定后继 Q 和 11 个偏移，lock6 在 22:15:18 +08:00 冻结策略。play6 b1 final、cold6 b1 final、scan6、perf6、breadth6、counter6、scope6 保留全部实走、未选边、报价、计时及撤回。scope6 在 22:20:52 单独锁定最终域，未改搜索、样本或预算。再次对 3,246 个入口核对菜单和报价。pools6 和 tables6 输出轻表，replay6 逐场比较冷读，review6 签发再只读重算。全部已运行。sealed 后不再运行写入流程。
5. 在另立且具有相同授权和守卫的复现实验中，单个反例可用 counter6.native_case 向 G3 诊断端传递 lead.gz 内对应来源的 Headbutt 记录。原始输入、公开帧、选项及后果见 counter.gz。stress/proto.gz 含原始首分歧和动作索引，按相同 inp 与 tape 在 G3 复现，修复后按 stress6.probe 核验。breadth.gz 是第一次尝试，含 47 条大于 64 位牌区值无法写入摘要及首次内核异常。改用十进制字符串并逐入口隔离服务后完整重跑，breadth2.gz 为全量结果，未更改策略。首次追加 replay6 的导入名被旧模块遮蔽，修正后 28 条均完全相同，原始独立冷读不受影响。
6. 报告里的实走、时间、边为派发版 D，一次性计数。COST 的三轮交错复算剔除启动，各根首报价重复五次除以五。MICRO 的 copy、menu、step、cache、expand 为 ns/次，step 不含展开，展开为生成一个票号或普通动作的整次分支调用。其余时间列均为 ns，墙钟受 IPC、原生进程和负载影响。进程 CPU 受系统计时粒度限制，有零值。QUOTES 的 offset 是动作起点，INTEGRATION 的 offset 是层内偏移。sources 是尝试来源的搜索边，generated 是实际展开的机会屏障，menus 为其中药水次数。expanded 是实际代表数，support 累计理论票数，options 是选择边。reused 是活动结果状态命中去重表的次数，不能解释为跨菜单独占节省。truncated 为内部截断计数，open 为未闭合项。raw 表示撤回前，s6 表示最终可用。full 空缺或 0 表示无计入证明。外部重件按父版授权读取，任何复现实验不得回写 run01。
