# 运行和读回

研究基点 research/m1-rep-9d2a 上的 817b5c0f7ea5989408873a73703d43f77dd17285。正式启动 2026-12-31 北京时间 19 时 44 分，迁移预锁 20 时 13 分，两轮在线计时约 35 分钟。外置库于 20 时 53 分闭合。未改正式策略、训练库、历史封存、BV9 和 XL。无推送或晋级。

## 已封存环境的只读入口

从仓库的 experiments/combat-frontier-4 运行。使用本机 Python 3.10、numpy、orjson，UTF-8 模式，关闭字节码，BLAS 和 OMP 各用 1 线程。保留前轮本地依赖和相同目录层级。

~~~powershell
python -B archive4.py check
python -B independent4.py
python -B archive4.py light
~~~

check 重算锁文件依赖、构建、计数与两处重件摘要。independent4 在已有 INDEPENDENT.json 时只核对。light 检查交付文件形态。轻包根 SHA256SUMS 使用仓库相对路径。交付 zip 在仓库同级 CombatLab25/COMBAT-FRONTIER-4-LIGHT.zip，另有同名 .sha256。包中没有可执行文件、规则资产、权重或大日志，单独解压无法替代原有依赖。

## 证据与文件名

* 仓库同级 combat-frontier-4 为实验记录。initial、former 是先导和历史公共修复，sapling 是最早四臂，field 是开发六臂，calibrate 是 73 列校准，cases 是历史指定案例。文件名通常为 版本-入口编号.gz。solutions.gz 逐一保留受控候选及分解。forward 和 back 固定 F 轨迹交替计算 R，rebuild 从相同记录重建，secret 与 shadow 用于隐藏置换，deletion 只改预测。
* validation 文件名为 案例-条件序号-首段侧-续策.gz。条件号按实验编号、真实决策索引、独立流号散列，正式诊断用 100+k。侧 0 是 F，侧 1 是对照。相同编号和索引的两项消融可能共用物理条件，不能重复当作独立样本。smoke 的流 0 排除。trial 文件名为 遍号-迁移序号-版本.gz，第一遍为 0，反序为 1。dry 是七臂 3 入口集成检查。
* 仓库同级 sts2-assets/experiment-logs/combat-frontier-4/run01 保存构建、规则输入摘要、离线编译输出、原生观察、proof 冷复演及 extreme 反例。每库的 evidence.sha256 与 closed.json 摘要由 CLOSED.json 固定。编译工具链由旧冻结构建提供，离线 Cargo release、锁定依赖、3 个构建线程。旧 F3 原样 bridge、confirm1 和 P 使用原有授权资产。
* INTAKE、WINDOW、CHECKS、EFFECT、MIGRATION 分阶段固定当时程序与输入。源码中 F 对应战前版，R 是按需，Q 每步重查，H 不加调查，O 是公共 F0，B 是原 F3。开发 A 为 27 列，最终 A 为 73 列。作用域内的编号从 0 开始，DEV、迁移及旧 72 组不可混读。费用和生命分别看 paid 与 settled。计时原始整数若未注明则为纳秒，TIME 等汇总为秒，峰值为字节。

## 复现顺序

以下供另建隔离副本复现。现有两个存储库均已封存，不能对原目录重跑写入步骤。按旧基点及本轮两棵轻量目录建立相同依赖布局，使用独立的空输出位置。intake 要求 Git 基点、下载包摘要及输入一致。闭合守卫、独占文件和冻结摘要用于避免误覆盖。重做会生成新的时间戳、位置和二进制摘要，按新记录复核。磁盘按十进制 GB，重作业起点 >75，≤72 停止，70 硬底线。断电或可用内存不足也停止。

1. habitat4.py 校验材料和例题，base4.py 从固定 bridge 构建 public，bench4.py initial 跑首批 12 与指定 9。new4.py sapling 和 pilot4.py 运行四臂隐藏置换。edition4.py build 编译 oak，edition4.py dev 跑完整 47，history 跑旧案例。早期失败标签 pilot 和 crown 不需要重造。
2. puzzle4.py 依次用 compile、lock、run，audit_math.py 逐一验分。WINDOWS.csv 交付前将 Python csv 默认 CRLF 规范化为 LF。包内原始示例由 habitat4 的 intake 单独核验。
3. force4.py test 仅用于打通独立物理环境。pick4.py 选取预定干预，force4.py 0 2 和 1 2 完成两片。track4.py deletion rebuild secret 执行删除与重建，causal4.py lock 和 go 跑全部删除改选。observe4.py 独立验证。analysis4.py paired development 出表。track4.py forward back 单独串行计时后用 analysis4.py trajectory 汇总。bench4.run 以 calibrate、oak、单臂 A 的最终配置和 range(47) 实测。bench4.py audit 后接 initial former sapling field cases calibrate 分批核对。
4. cohort4.py dry 0 3 0、receipt4.py dry 验证七臂。写入 TRANSFER 后 cohort4.py lock 固定协议。先 cohort4.py trial 0 88 0，再用末位 1，串行运行。receipt4.py trial 核对两遍，score4.py 计分，independent4.py 另算。blind4.py 起止索引分别取 [0,23)、[23,60)、[60,88) 复查全部 F，计时结束后才并行。metrics4.py 另出分量、逐供体、行动差异表，counter4.py 重播极端样本。
5. archive4.py seal、check 重算重件，报告齐备后 light、pack 并读回。只暂存本轮 docs 和 experiments 两目录，index 逐文件对照暂存内容，轻量提交后仅回读 Git 状态和提交号。
