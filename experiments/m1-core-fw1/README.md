# CORE-FW1

Rust v0.113.0，Ironclad 单人 A0。代码起点为 CORE `c85568242960479ec2548237e1090378e7b8d01c`，规则与公开投影固定到 INFRA `e02ad61da33e1b0f6fdae1fd9cf7f92fd5e27c61`。工作机的 CORE 分支起始状态与远端跟踪引用一致，stash 为空，分支、reflog、实验和日志目录中未定位到额外 CORE-L1 权重。历史 m1-l1 是候选探针。L0-18 和 G2/Guide 由 L0.2 已冻结适配器部署。冻结四臂完整跑局二进制 SHA-256 为 `3d646ef4fb1b9d1207f71e1a6efdd441c233ab7c19efa8fae17f9e9112fed07e`。

## 本机续训

在包含 sts2-cli 和 fw1-build 的工作区根执行。下列命令在当前训练预算结束后从最新完整更新继续，每次写入为原子替换，Windows 文件锁防止两个生产者同时写同一轨迹。

```powershell
python -B sts2-cli/experiments/m1-core-fw1/train.py --out fw1-build/trajectory --minutes 120 --workers 3
```

若只有 Git 内的封存物，使用新的目录名：

```powershell
New-Item -ItemType Directory fw1-build/restored
Copy-Item sts2-cli/experiments/m1-core-fw1/evidence/resume.pt fw1-build/restored/latest.pt
python -B sts2-cli/experiments/m1-core-fw1/train.py --out fw1-build/restored --minutes 120
```

从原始冻结源独立装配并编译的命令如下。两个目录参数依次为含 sts2-rs 的发行源和新建的构建目录。prepare.py 从本地 git 对象提取 INFRA，执行签名清单中各源文件的 Git blob 核对。训练入口的 `--build` 可指定已编译目录。恢复代码核对可执行文件 SHA-256，主机上已有经过验证的 fw1-build/target/release/fw1.exe。

```powershell
python -B sts2-cli/experiments/m1-core-fw1/prepare.py infra3a-src fw1-rebuild
./infra3b-cargo.ps1 -CargoArgs @('build','--release','--offline','--manifest-path','fw1-rebuild/Cargo.toml','-p','spire-engine','--bin','fw1','-j','3')
```

本机专属工具链配置来自 infra3b-cargo.ps1。PyTorch 2.12 CPU，单线程训练，三个生产子进程。两个附加 CPU 槽用于低频独立贪心发现。训练批大小目标 4,096，每个工作进程把完整回合写为 ragged 二进制。推理在 Rust 内逐步运行，Python 按 384 个状态组批，校验全批 Rust/Python 一致性后进行两个 PPO epoch。

## 输入与优化

统一网络有 327,801 个可训练参数。8,192 桶的共享 40 维 embedding 汇聚公开实体和动作 token，状态向量与每个合法动作向量作内积。动作分数加入单个可训练的 Lightweight logit 系数，初值 0.85。Lightweight 没有独占决策头，所有菜单都经过网络并按实际枚举序号执行。网络压缩来自公开 Board、RunFacts、INFRA legal rows 的特征。包括当前牌区、无序摸牌多重集、能量、HP、意图、敌方能力、牌组及升级、遗物、药水、菜单项及部分指向对象。地图与当前路线在局外投影。离散分桶与哈希有损，未接入 D1.1 的完整敌人转移图，少数多选及特殊奖励仅有动作类别与菜单序号。两类价值头分别估计整局和专项战斗。可重建的私有引擎状态只保存在环境内部。

A 从新游戏开始。B 用种子和实际执行过的合法动作前缀在原世界重建第二幕以后或幕末 Boss 的完整跑局。C 使用训练供体中的自然精英、Boss 和后期战斗根，终点为战斗结束或死亡。此版专项池只取自然构筑，尚无合成配方。每轮用 A 的新根更新最近 2,500 根的池。world-visits.zip 登记使用的世界、策略 RNG、前缀长度、终局和步数。正式指标只用新开的完整跑局。

按有效动作目标 A/B/C = 50/30/20，按各类近期平均长度调整下一批局数。全程以单条轨迹 PPO 更新。A/B 每推进一层奖励 0.002，每次击败前置 Boss 奖励 0.05，最终 Victory 奖励 1。C 的战胜奖励采用 1 + 0.5 × 战后生命比例，专项损失权重 0.4。GAE 的 gamma=1，lambda=0.97，PPO ratio clip=0.2。战斗伤害与格挡没有逐步奖励。训练观察到首胜后，一百万次决策内线性降低进度奖励和 C 的损失权重，降至原系数的 5%。截断、引擎异常和未解决轨迹分别入账，跳过整条异常轨迹。此处理会使训练样本偏向规则能解完的局。

## 种子、校验与证据

- 四臂起点评测从 52,000,000 开始，轻量两臂各 512 个，历史两臂各取前 32 个。
- 固定开发面板 53,000,000 起连续 96 局。首次成功后的独立确认使用 54,000,000 段。
- 独立贪心发现使用 60,000,000 起四个互不重叠的区段，每个里程碑至多 2,048 局。成功后用 64,000,000 起的独立 512 局确认。
- 另一次冻结采样发现预设使用 300,000 里程碑，65,000,000 起至多 12,288 局，64 局一批，首胜后用 66,000,000 起连续 512 局确认。首胜轨迹另经冻结的 L0.2 二进制逐步核对公开 Board、完整菜单、当前资源、构筑及终局。该面板独立于训练供体。
- 训练和训练供体在 1,000,000,000 以上单调分配世界种子。策略采样使用独立 StdRng，跨更新续训恢复 Python RNG、PyTorch RNG、下一世界种子和供体池。
- 首次成功的模型按相同初始条件重新执行，要求全部菜单序号、战斗开场位置、资源和最终胜利完全匹配。压缩回放保留每步公开状态、菜单和索引。正式证据属于 Rust 规则内核。
- 热启动检查点、里程碑和最新状态存于 evidence。curve.json 记录各类局数、终点、实际网络参与阶段以及优化指标。ledger.json 分列墙钟、Rust worker 和 PPO 用时，CPU worker 时间可重叠。新状态的周期评测与保存最多延迟一个整批。

`baseline.py` 可再次运行原冻结四臂。独立发现入口为 `python -B sts2-cli/experiments/m1-core-fw1/discovery.py fw1-build fw1-build/trajectory`。发现区段、基线和固定开发局均不产生课程根。每个实验输出目录仅应有一个写者。
