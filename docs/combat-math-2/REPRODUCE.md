# 复核与复演

## 本机只读检查

在 sts2-rep 根目录使用 PowerShell，先确认外置 sts2-assets 和 CombatLab25 与仓库同级。运行目录已封存，勿在原处启动生成任务。所有命令逐条检查退出码。推荐先执行独立封存核验。

~~~powershell
$m = 'experiments/combat-math-2'
$kit = '../CombatLab25/kit/COMBAT-MATH-2'
$a = '../sts2-assets/experiment-logs/combat-math-2/run01'
python -B -X utf8 "$m/sealed2.py"
python -B -X utf8 tools/research_assets.py "$m/manifest.json"
python -B -X utf8 "$kit/math2.py" verify
python -B -X utf8 "$kit/math2.py" selftest
python -B -X utf8 "$kit/math2.py" paired L+ "$a/plan.csv" "$a/results.csv"
python -B -X utf8 experiments/panel-access-1/access.py
python -B -X utf8 experiments/panel-access-1/test_access.py -v
python -B -X utf8 experiments/combat-math-1/sealed1.py
python -B -X utf8 experiments/combat-math-1/measure_a.py verify
~~~

轻包包含两个本轮目录，ZIP 文件和相邻 SHA-256 位于 CombatLab25。sealed2 不调用求解器，复核外置每个对象、尺寸、清单、轻件、ZIP 成员、CRC 与逐件内容。PLAN 与 RESULTS 是外置同名小写 CSV 的字节副本。paired 仅负责计划形状与统计。原任务工具放在独立的 kit 目录，原包 SHA-256 为 7425e5de7b2a11b9c2832dcb1c554f25c97b477cbaca9938cdba8c4ac7e994ba。工具文件摘要列在 INITIAL。生成环境为 Windows、16 逻辑处理器、约 34 GB 内存、Python 3.10.11，需本机原生 G1/G3、父版生成物、NumPy、orjson 与固定 Rust 工具链。轻包不分发历史引擎、保护资产、日志或权重。

## 实际顺序与重建依据

1. 读取 AGENTS、交接、父版合同与授权，核对本地分支及祖先。init2 固定 MATH-1 b4e72aa173e3ae3bf02d8ec79363dd0f00df6ffe、ACCESS-1 49cb0ebc、OPTIMAL-5 4c14667697fd。初锁 open.json 对应 INITIAL.json，二锁 freeze.json 对应 LOCK.json，两个独立摘要见 REVIEW。运行时使用的是提交前的固定基点，后继分支不能原样重新初始化。
2. 域从 [950000,1000000) 依照 cm2/域名/十进制号 的 SHA-256 排序。排除历史 registry、DEEP、夜间全部角色、保护及面板角色、父版构造和折叠别名。每个 s 留出自身、2048s+i 与 2048s+128+i 的原 ID、规范 master 和低 32 位，四个显式加牌配置共用 2048s+i。同框内跨构筑共用随机入口，未把新构筑套入旧编码。预留 7,536 个 s，203,472 个互异别名，与 3,822,188 个排除键无交集。开发与诊断各 640，主测与整战各 3,000 候选，跨机制 256。真实面板是父版预选的开发入口。
3. 先导程序为 build2、regress、roots2、equiv、pilot2、battles pilot、p_arm、transfer2 scan。每版生成 Rust、编译参数与二进制摘要在 build/标签 下。W0 用 w:base:8 和 wl:base:32。候选用 fast:leaf,memo,counts,direct:8 和 big:leaf,memo,counts,direct:32。无剪枝复核用 oracle:plain:8，断言版用 proof:leaf,memo,counts,direct,plain,prove:8。引号包裹含逗号的实参。旧失败和早期试验按当时源码的 code.rs 及 meta.json 查看。冻结比较程序的源由 freeze2.buildcheck 重新生成核对。旧试验的工具修订不替换原产物。
4. freeze2 预筛 D0 血量，主测 716 次、整战 600 次，各留下 480 个不同 master。Cubex 70 与 Mawler 76 各取 120。双 Nibbit 从 44 至 48 的不等有序对各取 6。Seapunk 39 至 42 与 47 至 49 的有序对各取 10。按 cm2/order/域名/十进制号 排序。二锁前未据其他起手、未来或效果筛选。受控组合按 transfer 前 128 个，每组 32 个，遭遇依序轮换。
5. 二锁后按脚本及参数依次运行 time2 first、time2 reverse、read2 6、result2。独立进程重造逐臂语义摘要，事前名单与执行顺序由 grid.json 和 order.json 固定。正式 SEMANTIC 摘要在解锁生成四格公共帧后绑定。实际顺序可在 first 和 reverse 的 48 根原子分片中交叉核对。计时重复两次，每臂冷逻辑表。单次计数取第一份，时间为两份之和。
6. 整战用 battles official main、p_arm all main 4、replay2 war 1。W0、C、C+ 逐步适配，G6 仅 R，八进程序号轮换。P 是固定 POR 上限 192 的父策略，按遭遇和构筑设独立 fixture，四进程分两批。原生完整前缀与终局由 G3 复演。追加 transfer2 panel 3、transfer2 ref 2、transfer2 combo 6、replay2 extra 3。面板参数是每个 build 和 probe 的进程数。每次载入使用当前双键授权、房型和保护记录。身份发生变化时拒绝继续。
7. result2、analyse2、support2、forks2、review2、notes2 完成发布与辅助复算。support2 的历史插桩、notes2 的慢根与跨机制断言均为诊断，不进入提名、估计与调参。读取上一步的退出状态和 done.json，校验冻结摘要、分片、缺行、重复、逻辑计数、原生执行与 CPU。所有正式阶段最终退出码 0。失败原型和中断信息见 qa/b-first.json、REVIEW.json。review2 固定 15 个完成批次，随后 notes2 的辅助见证由最后全量资产索引保护。最后 archive2 单向写入，sealed2 独立重读，再核对 Git 索引与 ZIP，提交限定本轮两个目录。

## 资源偏差及恢复

初锁可用 98.975 GB，先导 32 个 master 的多臂开发批约 7.922 秒，验证批约 6.046 秒，160 组整战约 1.65 MB。冻结预计主测两遍约 120 秒，实际含预热与输入约 173 秒。正式受控整战墙钟约 78.703 秒，P 74.079 秒，最终单读者约 176.219 秒。面板、面板 P、跨机制、三项冷读依次约 15.766、24.204、14.516、11.656 秒。各段含不同并发和原生回放，不能用这些总墙钟代替主性能指标。

首次整战冷读由六进程各自反序列化全部八份 P 详细日志，低估了嵌套对象放大。2026-12-26 13:27:55 +08 实测可用内存 51,998,720 字节、磁盘 34,682,195,968 字节，低于要求的 70 GB。此为观察到的低值，缺少连续监控，不能保证瞬时最低值。已中止该批，未发布任何分片。任务目录当时仅 171,548,854 字节。进程停止后磁盘恢复到 81.45 GB，变化符合系统分页压力，未直接测量分页文件归因，未清理历史资产。改为单读者按记录解析，每块检查可用空间、进程峰值及内存。一次 Windows 分隔符键不一致在写出前退出，修正读者后完整重读，峰值 514,273,280 字节，结束余量 81.68 GB。未重测或调整任何策略、样本和结果。资源底线曾失守，不能声明全程符合资源要求。

封存只读。需要重建时使用新 runNN 和独立的结果、锁表、包名，先更新本地研究副本的 cm2 路径与写入目标并固定依赖。保留旧生成物。save 只接受独占写入或同字节重读，发布前用临时文件和原子重命名。只有完全相同的锁与计划可复用已验证分片。重开后已见样本只可复现，另行确认须选未见域。避免同时展开整组详细 P 日志。

## 数据字典

- ROOT-TIME.csv 含首动、有理数、CPU、两次总 ns、Rust 时间、工作集、第一份访问和机会表计数。PERF.csv 为分位数及各构筑汇总。PILOT 与 DEV-ROOTS 记录先导、历史插桩及负例，未插桩的字段不可作观测。t0/ct 列见 support2.names 与 accelerate.rs 的计数实现。
- BATTLES.csv 每个策略一行。war 的 id 为 master 加构筑号，1 表示 R，3 表示复合。cross 为显式构造 master，panel 的 pNNN 为预选零基序号。拒绝、未适用与完成分列。CPU、wall、aborted_ns 单位 ns。FORKS.csv 只列发生分歧的配对。所有轨迹摘要均可追至原生 tape。
- ARMS.csv 和 PAIRED.csv 为逐臂与成对汇总。净省血为基线减候选，CPU 比为候选除基线，死亡按实际扣到零，治疗不回冲。整战按遭遇内 master 整簇，面板同供体整簇，10,000 次同步重抽。各遭遇单列方向，置信区间在总体与构筑、房型等边际层给出。零 CPU 基线单列，不作为倍数分母。P 行无此情况。PANEL、STATIC 和 DENIALS 说明门槛。
