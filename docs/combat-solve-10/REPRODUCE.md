# 复查与重建

## 身份

工作分支 research/m1-rep-9d2a。SOLVE-9 基点 979199dc8286cca32f93a1a4509d7ec01f769e00。r 来自 SOLVE-8 的 3020494ef73272f0a92622a038e923388bf17331。旧服务、训练库、规则、面板与历史实验保持只读。正式策略冻结，BV9 停靠，XL 暂停。交付物没有真实开局状态、权重库副本、可执行文件和隐藏序列。

任务包及源码、实物、数据与价格身份见 [封存回执](RECEIPT.json)。在工作区的 sts2-assets/experiment-logs/combat-solve-10/run01 目录保留完整输入门禁日志、诊断图、独立条件复价、原生记录、冷读和进程监测。index.json 对证据逐个列出 SHA-256 和字节数。target 中仅编译结果主程序和诊断探针进入证据索引。临时编译缓存不属于证据。曾在统计检查中发现同价复核数与战损持平数共用列名，已拆为 tie_checks 与 tie，并用逐对实付再次验算。旧汇总草表保存在 rejected。轻包以两个仓库相对路径保存，SHA256SUMS 校验解包后的原始 LF 文件。必须在已授权且依赖齐全的本机才能恢复原生入口。

## 入口与重建次序

[guard10.py](../../experiments/combat-solve-10/guard10.py) 将子进程树挂入受限 Windows Job 后才放行，不并发执行两项重作业。看守器监控物理内存、提交量、分页文件、整树用量和卷余量，沿用 75 GB 启动、72 GB 停重活、70 GB 硬底线。每批进程退出后核对活动数。回执写入后不再向原目录启动作业。重建需使用新的隔离副本，保留相同目录关系和原有授权，另设新的空输出位置，不能直接复用已经封存的目录。仓库以 LF 保存，运行锁中的源文件散列是运行时原始字节口径，Windows 原始末行可能是 CRLF。轻包与提交内容按 LF 统一。

在 sts2-rep 顶层，以 python -B experiments/combat-solve-10/guard10.py 加下列参数执行。研究用输入包单独在输出目录 kit 中解包并校验 SHA256SUMS。不要把包内示例当作原生测试。

|阶段|参数与核对点|
|---|---|
|准入|setup10 先运行 PANEL-ACCESS-1 的 access.py 和 test_access.py -v、任务书两项快速检查。load_dev 与 require_dev 对原始字符串双键校验后才恢复入口，final_admit8 二次判定。严格排除 5786、24978、24986 和 4864 名禁止供体。|
|构建与自训|build10 test，train10 6000。离线锁定工具链，单任务编译。网络仅依赖合成规则样本，也可直接核对本次 WEIGHTS.txt。|
|开局与枚举|pilot10 diag aABCDKWGHIJF all，small10，evaluate10，local10。原先两次较小调试的首波上限是 14。保留其日志与锁，现有方法取 6。|
|先导|native10 trial PrABCDKGHIFJ。首行只预热。|
|迁移|native10 matched PrABCFDKI，native10 curve PrBCbcLUX。参见[预案](DESIGN.md)和[首组锁](MATCHED-LOCK.json)、[复查组锁](CURVE-LOCK.json)。|
|冷读|audit10 matched，audit10 curve，audit10 trial。原生回放核验包括状态哈希、动作、账单和终局，数学核验逐步比对完整菜单、实际边及概率。主组每条首测报价去掉时钟后重新计算，r 另抽一条未走边。重复轮保留全路径验证。|
|解释|trace10 编译独立 probe 示例，重建内部决策，检查 18 状态上限和静态信号。trace10 wide 做 r 同池复价。trace10 neural 复算网络前向和两层策略实际成本。review10 later 复算先导后期决策，review10 later focused 只复算三项首批。review10 mask 以合成训练的常数输入检验敏感性。|
|统计|report10 输出轻表。review10 price 自顶向下按有理数重算图及诊断表。review10 从原生付款、时戳和行动带重算配对统计及供体区间。独立复核指单独程序和新读入的记录，没有另请人工或外部评审。|

初次 match 的第 2 行 24266 带公开最大生命 80，进程误用了只适用于无生命上限图的断言。保留失败的 7 个试验槽位以及其他成功记录，见 [启动记录](STARTUP.csv)。仅把该条件限定到 exact 命令，在线和复价允许有效的生命绑定。没有修改体力、死亡、复活、抽样、排序或名单规则。修正后更名为 matched，核对首版与修正版锁中的方法、预算、名单和预案完全一致。修正前成功项另核对动作与所有状态哈希，不重复加权。新环境重建时，先在新的输出目录按原字节将 [首次启动锁](MATCH-START-LOCK.json) 复制到 match/lock.json，供 matched 检查样本与配置。首次启动锁中的 protocol 是原始 DESIGN.md 字节的散列，Git 检出后的 LF 摘要若不同，仅在隔离副本恢复文末 CRLF 后核对。需复核故障前后的二进制时，原始版本在外置 rejected 中，trial 锁记录原始哈希。轻表复算依赖原始历史锁及失败证据。

## 表的使用

[PAIRS](PAIRS.csv) 一行一个入口和方法。wall、cpu、各阶段时间均为纳秒，损失按实际付款。每场从恢复和适配开始，到终局返回为止，含网络、缓存、通信、模拟、菜单与重规划。常驻进程和权重只装载一次，先预热再轮换。FULL 检查及复核不算在线成本。[REPEATS](REPEATS.csv) 为逆序重测，[RESULTS](RESULTS.csv) 和 [CONTRAST](CONTRAST.csv) 分别直接对 r 或指定对照。分组 n 为实测入口数，donors 是供体数。计时线取每对墙钟比的最大值。

[PLAY](PLAY.csv) 给出卡牌级真实行动和付款，目标与动作码见[案例](CASES.md)及外置动作带。[REQUESTS](REQUESTS.csv) 的 stage 从零计，step 为此前执行的原子动作数。动作词在同一根内按小端顺序编码，不能跨构筑直接比较数字。战后效果按现场卡牌实例解码。参与重算的服务桥分别在 [base10.py](../../experiments/combat-solve-10/base10.py) 和 [native10.py](../../experiments/combat-solve-10/native10.py)。
