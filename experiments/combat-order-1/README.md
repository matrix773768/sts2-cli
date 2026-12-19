# COMBAT-ORDER-1 · 局部偏序能否改善开放搜索

[实验结果](../../docs/combat-order-1-results.md) · [长期研究设计](../../docs/combat-order-design.md) · [执行合同](COMBAT-ORDER-1.md) · [先导与锁表](results/lock.json) · [全量复核摘要](results/review.json)

研究基点 `67f2157fa9d47927294864fcf98fb92c6b27fe1e`。本目录只包含研究副本。交接包的 [入口](START-HERE.md)、[设计原文](COMBAT-ORDER-DESIGN.md)、任务书、[抽象算例](order_reference.py) 和 [原始校验表](SHA256SUMS) 按字节保留。上游的程序、权重、正式配置、历史资产与旧封存均不写入。

同期收录的[局外策略复盘](../../docs/outer-research-review.md)记录既有选牌、营火和路线的证据，[跨回合搜索备忘](../../docs/deep-search.md)讨论怎样用完整预演定位关键回合。两份原件作为独立参考保留，未执行其中的后续实验。

## 复算与冷恢复

在仓库根目录运行。第一条仅验证附件算例，第二条使用本地轻表和 NumPy，最后两条需要原机器的工具、外置资产及固定父依赖。复算不产生新战斗。

```powershell
python -B experiments/combat-order-1/order_reference.py
python -B experiments/combat-order-1/recompute_co.py
python -B experiments/combat-order-1/seal_co.py --verify
python -B experiments/combat-self-improve-1/seal_si.py --verify
```

1. [封存回执](results/archive.json) 固定外置 `closed.json` 及轻表、原件、代码和两篇文档的 SHA-256。外置根为 `../sts2-assets/experiment-logs/combat-order-1/main/`。[清单](results/manifest.json) 的 `index` 指向外置逐文件账本，`ledger` 直接定位各阶段入口。路径从 `../sts2-assets/` 解析。外置文件先用 `co.open_pin` 校验大小和哈希，再用 `co.load` 解码。不把易变临时目录当恢复入口。
2. `slate.json.gz` 固定 SI1 的代次、入口、祖先和战斗键。`train/admitted.json.gz` 与 `dev/admitted.json.gz` 引用 `inputs/<entry>.gz` 和父包。每个输入保留原始 W 引用、各搜索根计数、端点与动作路径的映射、物理绑定、合法掩码、U 末层输入及 W 单 C 隐表示。没有可比较对的根仍有计数。`reserve.json.gz` 定义全新 P0 供体、先导、开发、确认和两幕自然开局。
3. [冻结记录](results/freeze.json) → `train/frozen.json` → `models`。每个模型的 `chain` 依次给出半程和末步检查点。仅对哈希相符的本地检查点使用 `torch.load(..., map_location='cpu', weights_only=True)`。`learn_co.digest` 核对完整状态，`learn_co.restore` 复位头、Actor 末层、两个 AdamW、采样器和 PyTorch RNG。导出只含 F、动作末层、不可变身份和训练轨迹，独立复训要求逐步抽样摘要、权重、优化器及导出全部一致。正式策略不引用它们。
4. `confirm/audit.json.gz` 的 `rows` 指向同一入口所有版本及其冷证。`panel.json.gz` 固定盲排名册和顺序。通过 `arena.load_entry` 读取指定供体的战前前缀和公开状态。`rp_cold_co.compare` 检查实际动作、原生见证、真实 C、B 条件样本、药水及终局。`whole/games-full.json.gz` 链回三版本自然跑局。`cases.json.gz` 仅作冻结后解释。历史作业和本轮时间锁均不重启，校验失败时以首个不符的引用为界，保留失败回执。
5. [逐入口版本表](results/anon.json.gz) 只含局部编号。同一 `id` 跨两房作为一个祖先。`recompute_co.py` 重新生成 PCG64 整簇抽样，逐列核对 [配对表](results/paired.csv)、[成本曲线](results/cost_curve.csv) 与 [两幕表](results/natural.csv)。独立程序按抽中的祖先重算两房分母，共用相同权重。`same_hp` 是同胜对全体均差的贡献，条件均差须除以 `both_win`。`rescue` 和 `loss` 是翻转频率。原始翻转数以入口与种子的组合为单位，W 和 R 在种子间共享。

## 工程边界

- `co.py` 使用独立 Windows Job、带时区的固定截止和单调时钟，检查交流供电、卷剩余和进程树。每个任务分配独立工作目录，供电或空间异常停止发放，禁止覆盖既有回执。`rp_lock_co.py` 只读先导，保留 20% 浮动和 1,200 秒收尾。原工具的最低 105 GB 计算不作改动。本轮按用户补充授权，单独计算 90 GB 停发线。训练单价为两个优化器共同执行及复算耗时除以两类更新总数。全预算点使用先导整批版本槽均价，实测变化按账本披露。
- `rp_build_co.py` 在本轮根编译隔离工作器。`head.rs` 读真实 U5313 的最后 64 维仿射输入，保留原偏置和其他评分项。`rank.rs` 只在目标房外层改变动作候选排序，原参考链首位及回退保留 U，贪心单列。`live_co.py` 保持 W 长期分与条件内层，近分窗含边界 0.5 HP，B 的原报价胜出时不介入。F 只在有多个合格终点时调用。未决、终局及当前不可部署的确定路线不接管。
- `order_co.py` 对同一公开根下真实 C 签方向。H 要求除玩家及逐敌 HP 外公开字段相同。M 仅放宽同多重集弃牌顺序，排除列明的弃牌风险，作为近似标签。HP 临界值、敌人状态、阶段、资源、待决项以及复杂机制受保护。没有证明所有长程效应都被观察到。F 训练遵循平方铰链，A 按去掉共同前缀的完整可执行后缀更新。`order_review.py` 用另一种分组方法重建签向。
- [训练](results/train-census.csv) 和 [开发](results/dev-census.csv) 普查的 `all` 为全体，不同切片有重叠。`*-roots.json.gz` 每行依次为匿名入口、步、回合和稀疏计数，未出现的计数为零。`*-entries.json.gz` 保留整战分母。`front` 仅统计有长期评分且非待决的根。`groups` 按可比的公开后继条件分组。`dominated_choice` 表示原选被直接比较边支配，`near_H_action` 进一步要求近分 H 边。
- [排序表](results/rank.csv) 中 `F`、`W`、`margin` 为命中数，除以 `n` 得到按对计的比例。`rootF`、`rootW` 和 `rootM` 为各根比例之和，除以 `roots` 得到等根结果。`ref`、`actor` 是两版路线对数概率方向，`improve` 表示相对偏好朝标签方向移动。按 `usable` 归一。[生成对照](results/coverage.csv) 和 [逐根明细](results/openers.csv) 以固定开局首根的跨预算观测并集为准。`frontier` 统计可签向范围内未受 H 或 M 支配的唯一状态，`new` 为其中相对 W96 增加的个数。缺少展开时间序列时不估算第一次发现所需转移。
- [作业表](results/jobs.csv) 计入失败、先导和复演。策略 CPU 取进程及原生工作器在运行策略期间的累计核秒，`full` 包括单场原生校验。整 Job 另含启动、加载、压缩、独立冷证和见证。`encode`、`forward`、`search` 为程序内部计时，不与进程核时相加。`actor` 统计外层动作评分菜单，`W` 为确定菜单评分次数，`F` 为实际局部调用，`b` 为条件样本数。`block` 与 `exhaust` 使用既有严格事件，`_post` 为事件后有真实 C，`_C` 为这些 C 的去重个数。`offered_*`、`tried_*` 反映候选和行动中的卡牌机制，不能认作已生效。`id` 是按具体卡名保留的未归类项。`focus` 为有目标绑定的出牌次数，不能证明集火成功。
