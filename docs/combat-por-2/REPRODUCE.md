# COMBAT-POR-2 复算、冷载和停点

## 轻量离线复算

在仓库根运行以下命令。第一条需要 Python 3.10+ 和 NumPy。附件测试只依赖标准库。最后两条还需要本机存档、orjson 和原项目依赖，不会启动战斗。

```powershell
python -B -X utf8 experiments/combat-por-2/replicate.py
python -B -X utf8 docs/combat-por-2/handoff/test_trace.py
python -B -X utf8 experiments/combat-por-2/followthrough.py
python -B -X utf8 experiments/combat-por-2/seal.py test
```

[paired.gz](paired.gz) 保存生产端的每个独立入口与开局简表。每行依次为祖先序号、世界、臂、供体、记录数组。数组每项为胜、HP、药水数、CPU 秒、回合数或过第一幕、步数或抵达第二幕 Boss、开根数、开放转移数、即时数、深层数。技术未决用空值。主计算从外置原始记录独立复读后的分片起步。离线复算从这张位置表重建分母、祖先权重、胜负翻转及 10,000 次区间，使用频数乘法交叉核对直接抽样。[复算输出](replication.md) 记录终验时的结果。

## 研究版本和证据路径

原工作区下 `COMBAT-POR-2` 为本次隔离工作目录。轻量交接包放在该目录。大型文件存放在 `sts2-assets/experiment-logs/combat-por-2/run01`。可以通过 STS2_ASSET_ROOT 指定对应资产根。外置 [闭卷记录](closed.json) 绑定 `inventory.json.gz` 的路径、字节数和 SHA-256，清单按相对路径、大小、摘要列出所有先前文件，含失败和中断。封存前分两次读取文件，使用不同块大小。仓库 [MANIFEST.json](MANIFEST.json) 绑定本轮两个目录的内容，清单自身由 [SEAL.json](SEAL.json) 锚定。原始证据没有放到 Git。

- `build/guarded` 记录冻结原生依赖与屏障副本的逐文件对照。`build/safe`、`build/i1`、`build/r1`、`build/l2` 分别为保护版、独立方案一、根提案工程版及最终版。每个 meta.json 记录真实命令、源哈希和二进制。源码副本里 Cargo 本地依赖为本机绝对路径。异机重建时需同版本离线依赖和工具链，路径变化会改变字节身份。原版 W 与 Official 仅用父级 P10。保持实际部署正式入口原样。
- `prior`、`fixed`、`test`、`stage1`、`M-initial` 保存冷载、事故、私有带对照和分阶段源码。先导旧角色名与最终角色名以 plans 内完整配置为准。`runs/任务/rows/祖先序号.gz` 给出逐臂原始记录位置和哈希，`raw` 含配置、FULL 证明、动作、真实结算、原生候选、报价和计时。`review` 是独立第二读者重建的分片，`repeat` 保留冷载再生成物和逐语义摘要。秒表和显式诊断计时不作为决策身份。
- 冷载复演需独立可写命名空间。按 plans 取同一二进制、种子与 cfg。自然从初始世界执行 polab.full。固定入口以同祖先供体的真实 tape 截至 entry_step，按 encounter 与 battle 重入，重建自然键偏移。对照 repeat.normalize 和 poread.one。以原始资产和原始程序为准，不从报告数字逆推策略。仓库路径下的运行器禁止新增生产，原命名空间存在 closed.json 后也禁止续写。
- `teachers` 是按原始祖先顺序保留的训练块，内含任务、序号、世界、来源、决策步和候选。`fit/p0`、`fit/main`、`fit/extended` 对应 4,096、16,384、131,072 个有效根。后两档均保留索引、逐祖先贡献、输入矩阵摘要和三个种子的逐轮权重。扩量版本核对前档完整索引及数值字节。先导独立验证根固定 4,913 个。只将末档 [价格](price-extended.json) 用于最终学习臂。
- `looks` 保存每次查看与继续决定。`confirmWorld` 是预分配的排重角色名。只实际运行 [读数表](look-results.json) 记载的前缀。未使用的保留号仍从未来独立集合排除。

## 时间与异常处理

按作业对象每约 1.5 秒记录交流供电、内存、磁盘、进程数、CPU 和 I/O。每战 CPU 使用原有运行环境累积计时，含策略、原生调用与证明。开放生成的秒表、条件费用及整个作业树 CPU 有包含关系，不能相加。墙钟分开记录原始生成、独立复读、冷载、双遍封存。末尾报告撰写和 Git 开销不进入策略计时。为本轮明确授权的剩余空间底线为 70 十进制 GB，75 GB 暂停派发，另有在途保留。AC 或 3.9 GB 内存门禁不变。

初次故障重放比较把 generation_ns 也纳入，导致比较器报错。保留该次记录，剔除该单个计时字段后完成七例回放。l1 构建的诊断模块缺少 Environment 类型路径，修正为完整路径后生成 l2。两次用户变更均在祖先边界停发，T1 保留 191 个连续祖先，T2 从下一序号 287 接续。DD 按原身份复用已发布分片，仅补齐剩余供体。四个非零作业退出全部保留在 meters.csv。研究封存后不应按暂停记录恢复队列。

原始 n32768、BV9 停靠、XL 暂停、正式策略和历史目录均保持原样。研究结束没有推送、自动晋级或开启其他研究。
