# 复现与封存

## 轻量包

从结果 ZIP 的根目录或研究仓库根目录执行。采用 Python 3.10，需 orjson。不要用 -O，校验器依靠断言。默认只运行首个完整真实遭遇。加 --all 时验证全部七类，实测约 59 秒，无需原生程序、GPU、网络或历史日志。

~~~powershell
python -B -X utf8 experiments/combat-optimal-1/cold.py --all
~~~

该入口从冻结表读取根和证明深度，重新求值、验证所有被选择的正权后继及每手最优延伸，另以关闭支配的整数下界核验。没有加载外置策略或把首动当作求解输入。报告中的根 ID、牌型与相位见 [RULES.md](RULES.md)。

## 本机完整只读复核

在主工作区 sts2-rep 根目录执行。保留同级 sts2-assets、CombatLab25 和原生依赖。另需 numpy。所有输出仅写到终端。封存后不要给 review.py 传 confirm，该参数专供首次封存。若只想读结果，轻量包已足够。

~~~powershell
python -B -X utf8 experiments/combat-optimal-1/review.py
python -B tools/research_assets.py experiments/combat-optimal-1/manifest.json
python -B experiments/combat-kernel-1/recheck25.py (Get-Location).Path combat-optimal-1
~~~

起始提交 dc8f45d76ba0d3aa45c0fb389ebb0b72adea00a8。分支 research/m1-rep-9d2a。确认 a62b9fae、6e655ef2、7eca67dd 均为祖先。源包 COMBAT-OPTIMAL-1.zip 的 SHA256 为 b8f9143c7e55ca9ae96ea9060ac8ac2a98112f183ec391cb9c7c8ecdce065ae4。原包只读展开到 CombatLab25/kit，check_contract.py 对数学样例和实际仓库各运行一次。原工作区的 BV9 等未跟踪文件未纳入提交。

## 本轮运行索引

外置根为 sts2-assets/experiment-logs/combat-optimal-1/run01。manifest.json 指向 closed.json 和 assets.jsonl.gz，每个外置条目含大小、路径、摘要和保留角色。保护原始轨迹、证书、名单、故障留档、程序及复核结果。私有缓存和临时工作目录只作为可重新构建项，本轮未清理任何旧资产。执行前检查资产卷并预留至少 70 GB。完整重做需创建新的研究命名空间并更新 base.py 的 K，不允许覆盖 run01。

|位置|作用|
|---|---|
|open.json、lock.json、design|构建来源及依赖摘要，冻结口径，抽样种子与首帧摘要。LOCK.json 与外置锁逐字相同|
|build/v1、v2|第一个为 Rust 原生对照，第二个仅增加 micro.rs 计时入口，未重跑或替换已冻结策略|
|build/f1、s2、s3|分别为非史莱姆整数求解器、史莱姆 34 位、同源 78 位版本。meta.json 有构建实参和摘要|
|pilot|先导、原生起始帧、故障、逐动作和加深对照。slime.txt、deep.txt、tail.txt 记录首个史莱姆入口的多档实测|
|results/proof 与 reader|按 0 至 6 编号，包含每一层的根、完整见证 DAG、首手所有合法段的 Q 界及独立重建摘要|
|results/slim、s3、checkslime|等价组各深度的首手报价和根界、高精度残差以及两组短域独立复算|
|results/hold.gz、exhaust.gz、caseproof.gz|原生差分、首回合穷举和示例执行凭据|
|results/pairs|cfg.json、run.gz、raw 每场每臂原始日志、diagnosis.gz 逐回合补算|
|results/bench|micro.json、root.json、online.gz 包含轮次、原始时钟、动作、缓存与内存数据|
|confirmed.json、review-final.json|第二读者、样本重放、表格和轻量源码快照|

在新命名空间重建时先用 base.py、build.py v1、compile.py f1、compile.py s2 slime、probe.py、audit.py、ref.py、plan.py、bridge.py 与 run1.py pilot 进行先导。原生构建继承本地 KERNEL-2 h2 锁定依赖，使用 cargo offline locked release 与 rep3-probe。数学 Rust 通过同一工具链 rustc -O 并开启溢出检查。sample1.py 按 SHA256 域派生种子。freeze.py 在原始基线生成首次锁。重做原实验须保留原 design 和锁作为输入。原始脚本采用只增不覆写，含运行时间的文件应在新目录生成。

该轮主数据按以下次序可定位。cert.py 0123456 逐层加深到同遭遇全部入口首次同时闭合。reader.py 0123456、replay1.py、run1.py pairs、diagnose.py 各自读取独立证据。bounds.py slim 4567 01 对史莱姆按深度分片，深度 8 使用 bounds.chunk 按 84 组排序、每 12 组一个分片，两种中怪分别处理。extra.py 将移位数改为 78 单独构建，首例在深度 7、10、13 后以相同 Slime.query 补 16。slimcheck.py 独立检查短域。microbuild.py v2 只用于 timing.py。cases.py、tables.py 8 write 首次产表。最后执行 review.py confirm、seal.py combat-optimal-1 加仓库绝对路径，并由 research_assets.py、recheck25.py 回读。

## 表格口径

- ROOTS.csv 的 weight 是给定遭遇下的入口权重，first 是首次闭合，t 是用于全图验证的深度。proof 为外置证书的 SHA256，史莱姆指深度 8 组文件，并按同组路径取 4–8 逐手交集。unresolved_hand_mass 表示两界仍不相等的第一手概率。
- OPENING.csv 的 p 是给定入口的手牌概率，proven 是数学动作段等价类。n_pairs 为实际 P/W 完整配对数，空单元保留为 NA。每个条件单元样本少，不独立检验。史莱姆仅给合法保守区间。
- DEPTH.csv 的 states、moves、deals、edges、hits、prune 是一个遭遇同层内截至当前根的累计量，分别对应抽前状态、预生成终点、抽牌分支、实际评估段、命中、等价或支配跳过。core_ns 为本行核心耗时。史莱姆改为同组分片累计，moves 为行动递归数，edges 为结算次数，prune 为末端定界跳过，重复物理入口不得重复累加。mass_lower_policy 是下界策略在期限未胜的质量，史莱姆使用尾策略，未记录其截断质量。
- GAP.csv 记录配对整战均值、基线 95% 区间、确定性证明区间、差额、比值、逐回合增量及其区间。对已公开 HP 和相位分层，每种非史莱姆入口有等量独立开局，史莱姆按未筛选的 128 个种子。成对整簇重抽 5000 次，两个宏均值是逐遭遇等权描述。同臂的对照、报价与排序保存在原始日志。未解域无精确增量。
- PERF.csv 的时间单位为毫秒。短操作先除以 n_each 再按批汇总，total 表示各批单次等效时间之和。进程累计峰值按字节，非增量。原生与 Python 微测为首遇 seed 0 的打击或打击、打击、防御、E，预热后 8 批。整根冷启轮换 5 批。online 每场重建 Rust 局内表，轮换 6 次计 168 场每臂。P/W 采用冻结宿主的累计 CPU 时钟，数学决策计宿主和求解子进程，含命令转码、求解、响应和槽位映射。宽口径包含复演等待和宿主复核，不计独立原生环境进程自身 CPU。全部预热后单工作器。证书生成与 reader 时间另列，开发时可有其他分析分片并行。

文件 SHA256SUMS.txt 列出轻量文件，ZIP 及其独立摘要位于主工作区同级的 CombatLab25。提交仅限研究代码与报告，外置数据不进 Git。
