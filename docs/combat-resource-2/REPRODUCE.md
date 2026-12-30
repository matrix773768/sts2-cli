# 复核与复现说明

工作目录为 sts2-rep，运行环境为任务时的 Windows、Python 3.10、orjson、原离线 Rust 工具链、同级 sts2-assets 以及已授权私有输入。原分支、基线和依赖由 [冻结清单](FREEZE.json) 及 budgetenv.py 绑定。主程序、模型、游戏规则与物理前缀不在轻量包中。[任务流水](JOBS.csv) 保留原顺序、退出码和本轮作业对象的资源峰值。轻量目录不能独立替代这些私有依赖。

## 只读核验

在原本机仓库根运行以下命令。核验命令校验轻量文件、封存索引和包内每个 SHA-256，不启动研究。封存后不要重跑会写回原目录的阶段。

```powershell
python -B -X utf8 experiments/combat-resource-2/sealbudget.py verify
```

外部记录位于同级资产库 experiment-logs/combat-resource-2/run01。closed.json 绑定 inventory.gz、review.json、freeze.json、轻量包与基线。轻量包为该 run01 目录的同级文件 COMBAT-RESOURCE-2-HANDOFF.zip。首次构建的准确原生插桩以对应 build 子目录下的 collect.rs、look10.rs、input.json、pin.json 为准。plain 的 environment.rs 来自冻结 H2，其他版本叠加 funding.energy。b1 的失败尝试使用原存档源，后来已将工作源改为 b2 的延迟抽牌版本。

## 阶段顺序

如需另行复现实验，应使用隔离的原基线副本、完整依赖和新的空研究输出位置，保留历史校验。命令格式为下例，参数为 [流水](JOBS.csv) 的 args 列。job.py 提供磁盘、内存、供电、互斥和作业回收检查。每个任务只处理授权 DEV 供体。没有任何重开留出组或直接重跑封存目录的需要。

```powershell
python -B -u -X utf8 experiments/combat-resource-2/job.py budgetenv
```

1. 复核输入、打包校准和基线，构建 plain、b1，跑 12 个先导，entrybudget 登记公开牌组。构建 b2，前 12 个不变，扩至 36 个。measurebudget 预取开发根，branchbudget 配对，measurebudget 输出表。
2. b3 加入短名单与参照删牌控制，同样的 36 个入口，另一组 4 列，运行开发时间校准与 diagnosebudget。冻结匹配两点、单侧需求和普通补提，确认预算与房型见 [预登记](LOCK.md)。
3. lockbudget 分三步冻结方法、公开机会和首段表。branchbudget 仅在保存 scored.gz 后评分。racebudget full 1 单通道交错，正反序均完整运行。原始对局、价格、指令、动作、顺序与两遍成本分别存于 scored、registered、native 子目录。
4. replaybudget 从配对回执和原生动作重建结果，safetybudget 对盲化票重演、费用和失败关闭作专项检查，budgetstats 汇总，independentbudget 再读逐列及整战表独立核算。所有技术错误和后续处理见 [复核记录](AUDIT.md)。最后使用 sealbudget 的 prepare、seal、verify 生成并复核封存。仅轻量目录进入本地提交。
