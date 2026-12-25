# OPTIMAL-3 复算与证据索引

在 Windows 的 sts2-rep 根目录运行。实际使用 Python 3.10.11、NumPy 2.2.6、orjson 3.11.9。脚本依赖断言，保留默认解释模式，关闭 Python 优化。建议从轻量包原样解压以保留各文件的原始行尾。

## 仅用轻量包复算

需要 Windows x64 及可工作的 rustc 和链接器。优先取仓库同级 infra3a-tools 中的 GNU 工具链，否则从 PATH 解析 rustc。冷复算从轻量源码在临时目录编译，不读旧求解器二进制、牌局、权重、循环分解缓存或历史证明图。只用轻表选取已知检查深度和核对答案。需要保留 docs 与 experiments 的相对位置。

~~~powershell
$e = 'experiments/combat-optimal-3'
python -B -X utf8 "$e/cold3.py" --cycles
~~~

默认是 Fuzzy 的 D0、单重锤、双重锤、重锤耸肩、剑柄耸肩。上面的命令额外求解 Spinner 双耸肩，重新建立强连通分量、求解策略、检查上界和物理下界。这组实跑通过。换成 --fuzzy 会复算 Fuzzy 32 个构筑。--all 复算全部 148 格，需要明显更多时间，完整研究时逐格验收，封存前未再串行重复 --all。命令会在不匹配时以非零状态结束。

## 带本地资产重查

默认路径为仓库同级 sts2-assets/experiment-logs/combat-optimal-3/run01，简称 run01。身份核查还需要同级 CombatLab25/kit/COMBAT-OPTIMAL-3、KERNEL-2 的 h2 源树、POR-2 规则源、父版锁和对应策略文件。原生重放使用本轮留存的 lab.exe。下列操作只读已封存证据。

~~~powershell
$e = 'experiments/combat-optimal-3'
python -B -X utf8 tools/research_assets.py "$e/manifest.json"
python -B -X utf8 experiments/combat-kernel-1/recheck25.py . combat-optimal-3
python -B -X utf8 "$e/check_light.py"
python -B -X utf8 "$e/verify3.py"
python -B -X utf8 "$e/review_raw.py"
python -B -X utf8 "$e/reject3.py"
python -B -X utf8 "$e/breakdown.py"
python -B -X utf8 "$e/example3.py"
python -B -X utf8 "$e/trace3.py" 0 10 3329545
~~~

第一条核对封存记录与重资产索引。第二条遍历索引逐文件重验，核对 SHA256SUMS 和轻量包。check_light 对菜单赢家、间隔、权重、同厚度差和 CSV 摘要做复算。verify3 由独立原生重放结果重新计算角点、分层区间和边际，复播见证、反序和随机轨迹。review_raw 从最初的动作带重放全部策略样本并比对报价。reject3 以真实见证为基准做拒绝测试。breakdown 重算副本分解与归因。trace3 的三个参数为遭遇号、构筑号和主随机数。

## 原始计算过程

以下为实现导航。批处理写入器仅用于最初建档，run01 是只读结果。向同一路径重复采集会触发写保护。验证无需运行建档、冻结、采样或封存命令。

|环节|源码|run01 内证据|
|---|---|---|
|起点、构建与固定名单|base.py、build.py、entry.rs、lab.rs、freeze3.py|open.json、build/v1、pilot、design.json、lock.json|
|有限期限求解|make3.py、kernel.rs、dp.py、prove3.py|build/k*、results/cert|
|循环格|cycles.py、stationary.py、cycleproof.py、lower3.py、lower.rs、upper3.py|results 下的 strategy.gz、potential.gz、lower.json、upper.json 与 cert/4-22.gz|
|下界与见证|reverse.rs、reader3.py、rules3.py、tests3.py|build/r*、results/reader、results/tests.json|
|原生入口与差分|native3.py、delta.py、nativecheck.py|results/witness、results/random.gz、results/randomT.gz|
|P/W 与反序|host.py、play3.py 的 one、roll3.py、triple3.py、swap3.py|pairs、hosts、swap/pairs.gz|
|访问段与标签|decide3.py、refine3.py、tighten.py|results/gap、fine、tight|
|独立实战与图引用核查|audit3.py、public3.py、links3.py|audit/rows、results/public、links.json|
|性能、汇总与封存|speed3.py、evidence3.py、tables3.py、decisions3.py、matrix3.py、verify3.py、seal.py|timing/rate、review-final.json、confirmed.json、assets.jsonl.gz、closed.json|

设计锁记录采样时的源码哈希。正式分片调用 roll3.py，锁前 play3.py 的旧 worker 不是正式入口。按遭遇与构筑分片，例 0-07.gz 指 Fuzzy 双重锤。原生样本按 pairs/遭遇号/主随机数-构筑号.gz 读取。每个文件含同簇 P、W 的真实下标、候选、分数和终局。处理顺序为先采集再打标签。续算按格取 tight、fine、gap 中首个存在的版本。原始版本不覆写。

## 轻表与公开图

[编号与规则](RULES.md) 给出卡号和敌人号。原生编码为 512 × 主随机数 + 256 × 反序位 + 8 × 构筑号 + 遭遇号。主随机数只用于建局及事后配对。

- [ROOTS](ROOTS.csv) 以 i、a、root 连接 [OPENING](OPENING.csv)。root 为敌人号、各槽血量和初相位。起手 weight 为入口内概率，joint 含入口权重。proven 中多条等价段用竖线分开。t 为检查点，0 为平稳证明。
- [MARGINAL](MARGINAL.csv) 的 have、take、after 均为构筑号。first、second、third、B、replication 区分干预。PAIR 的 a、b 指单卡，ab 指组合。MENU 和 RANK 的选项 0 是跳过。区间字段 lo、hi 为配对分位点，bias 为数学减实测。含死亡对照留空 bias。DECISIONS 的各类 rate 与 hp 是每场次数与代价。
- [SAMPLES](SAMPLES.csv) 保留簇、入口、两臂失血和死亡。same 指逐帧摘要一致。[DEPTH](DEPTH.csv) 时间单位为 ns，峰值为字节。[PERF](PERF.csv) 和 [ONLINE](ONLINE.csv) 中带 ms 后缀的时间为毫秒。
- results/public 每格一份 gzip JSON。states 以数组下标编号，每项按敌人与状态、余袋、手牌、能量、格挡排列。卡计数用 SDBCHIPRFV。敌情向量依次为遭遇号、两个血量、两个易伤、相位、敌方力量、减益、两个格挡、离场编码。原始决策日志的 start 则将手牌列在余袋前。
- roots 存入口、状态号、概率分子和联合分母。optimal 用状态号查最优访问值。choice 为动作边号与期限。edges 依次存边号、来源状态号、动作序列、已付 HP、分母、后继引用与权重。空后继表示胜利。非负引用直达状态，负引用 r 转到 deals 数组下标 −1−r，按该项的发牌分母与权重继续。
- visited 按主随机数和策略臂存一条访问序列，逐段记录状态号、标签号、回合与原生动作偏移。labels 含边号、V 下上界、Q 下上界。proof 和 gap 给出来源哈希。最优策略图覆盖选定策略的全部正权重分支，P/W 图只保留实际访问和相关一步后继，未展开每一种反事实策略。

[清单](../../experiments/combat-optimal-3/manifest.json) 给出实际字节数、分类和封存哈希。run01/closed.json 记录起止时间与卷余量。purpose 中 OPTIMAL-2 指沿用的控制夹具，任务身份由 task、run01 路径及本轮 LOCK 确定。历史资产及模型不包含在轻量包内。
