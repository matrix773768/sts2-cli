# 读取、复演与复算

仓库为 sts2-rep，使用本机 PowerShell、Python 3.10、原有 Rust GNU 工具链和已封存运行资产。仓库外同级 `sts2-assets/experiment-logs/combat-tree-6/run01` 是原始槽。研究代码可从 [单场复演脚本](../../experiments/combat-tree-6/read6.py) 进入。工作区根的 `COMBAT-TREE-6-results.zip` 含代码、报告、记录、逐键轨迹、独立读回、失败收据、服务源与逐项摘要。排除宿主机目录、编译产物和依赖模型。包的 SHA-256 登记于外置 closed.json，避免自引用。不要向已封存槽补写。

## 只读入口

在仓库根使用以下命令。第一个读取主版证据、工作树内容和整个压缩包，第二个与第三个可选命令独立重算某一轨迹并核对控制权。只读复演直接运行 read6，不经过会写入作业凭据的 job6。

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
$u = 'experiments/combat-tree-6'
$r = '../sts2-assets/experiment-logs/combat-tree-6/run01'
python -B "$u/seal6.py" verify
python -B "$u/read6.py" 475 E-P
python -B "$u/read6.py" 467 J51-P
Get-FileHash -Algorithm SHA256 -LiteralPath '../COMBAT-TREE-6-results.zip'
(Get-Content -Raw "$r/closed.json" | ConvertFrom-Json).package
```

原始入口来自 NNUE-2 real/source，编号为 [KEYS](KEYS.csv) 中的 index。每世界的四个条件排列为 4i+k。条件 0 额外有 E-X、E-T。入口和条件键仅供环境控制与复现。read6 依赖本机保留的 TREE-2 NIGHT v35p、TREE-4、TREE-5、NNUE-2、NNUE-5 等原件。单独复制 ZIP 可分析数据，不能在缺模型或引擎时完整重跑。

## 生产与分析顺序

以下是本轮流水线索引，供在另一个研究槽中重做工程时查阅。输出脚本只允许新建或内容相同。重测时钟不能覆盖任何已有文件。原始锁含实际机器耗时，收据、锁文件和构建摘要以本次槽为准。复算时应核对选择、结算、区间和样本集合，不能要求时间字节相同。

1. site6 检查基点、角色、隔离组、盘余与权重并建立 pool。job6 对每条写入型任务施加作业与盘余约束。compile6 按 TREE-5 的服务源和原数学库生成 b。工程先导 a 早于调度改造，原始源保留在包中 build/a/serve.rs，用当次 meta.json 的命令和与 b 相同的三个包含文件。当前 compile6 对应 b。run6、screen6、trial6、size6 生成历史控制、先导与分档记录。
2. match6 freeze 先固定配置、名单和汇总规则，live 在每一道入口上轮换各臂。real6 live full 驱动真实 P、B、R 并用 G3 复演。stats6 gather native 生成整战统计。
3. verify6 controls approvals 用物理槽与完整策略复核。cold6 cold slow 做轨迹重放、旧服务复查和慢例重跑。price6 做每次换招的固定片段复价。meter6 build live redo 单独评估补充版 c。reinject6 build review 是只作复核的绝对重算版本 d。
4. policy6 missed changed 核对历史 392 与逐局控制器，tail6、focus6 追加各自的条件图。audit6 numeric policies extended focus 从原文件独立复算。value6 只分析未混入启发式的三条严格链。seal6 review、create、verify 与 index 依次核验内容、创建归档、回读全部文件、核对暂存区与 Git 对象，之后才进行本地提交。

## 字段

- [明细](LEDGER.csv) 和 math/{pos}.gz 中，B 为整战累计实付、胜利标志、终态校验码与药耗。T 每行依次为段号、小端动作字、字节数、已付、控制源、原下标、采用下标、候选数、回合、换回合标志、抽牌、分叉、DP 节点、耗时 ns、段前态码、揭晓前终点码、揭晓后码、揭晓前胜利。控制源 0 原树、1 严格换招、2 执行承诺、3 启发式。E-X 继承 TREE-5 的独立字段定义。
- J 是请求结果，字段 0–4 为段、次数、原下标、新下标、控制源，5–10 为原 L/U、证书下标、对应 U、最坏支付、菜单标志。未获证书时这一组回填原项。11–20 为入选数、节点、边、行、命中与各截断计数，21–26 为树内参与状态、闭合数、边数、截断改价、其中深层改价、根最低价变化。27–29 为原价、修正后原项价、修正后选中价。严格换招可直接采用证明，后两项不代表证书价。末项为纳秒。
- A6 记录候选、提交片段、原与修正价格、上下界、分母、后继数、缺上界质量分子、累计访问及最坏支付。M 是每轮更新。D 是精确相同后继概率的抵消诊断。G 是独立复查时的后继输入，V 为状态和剩余预算键的策略表。区间单位为 1/5354228880000 HP，无穷为 2^64−1。树价以 10⁻⁹ HP 记录。
- [工作量](WORK.csv) 中 rows 只统计已接受 DP 分布行，不含超过支持限而舍弃的行。extra 中 W6 依次记录段号、补充计量的舍弃行、进一步拒绝的边、单次额度。[分档表](STAGES.csv) 为实际进入该档的候选更新，计时和节点在同一次请求内累计。FLOW 的 keep_all 仅指入选集合，missed_by_bound 是尚有开放挑战者且无法全部排除的请求数。
- [控制器表](CONDITIONAL.csv) 的 folder 指向 policy、tails 或 focused。base 与 controller 为真实续战策略条件期望，saved 为原策略减新策略，observed 为本次实走差。proved 沿用 [片段表](REPRICE.csv) 的锁后 min_gain，现场证明下限另见 [证明表](PROOFS.csv) 的 margin。n0/n1 是图读回的节点计数，严格证书作为一条已核验记录插入。证书内部节点另计。空栏表示尚无相应有限结果。
