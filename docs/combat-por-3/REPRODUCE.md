# COMBAT-POR-3 复算、定位与恢复

## 只读复算

在仓库根目录使用 Python 3.10 和 NumPy。第一条命令只用标准库，第二条命令只读取本次提交的文件。二者都不运行策略。

```powershell
python -B -X utf8 docs/combat-por-3/handoff/parent_cost.py docs/combat-por-2/cost.csv --check
python -B -X utf8 experiments/combat-por-3/recount.py
```

`recount.py` 不导入生产器和原生后端。它检查冻结代码、重新执行开发提名、核对逐根数组与每块调用成本，直接从同根表重算近优召回和预算收益，并用供体出现次数矩阵复算整战配对区间。与主分析按索引重抽的实现分开。不可把一场里的数十个决策点当作独立样本。

原机另有完整资产。默认使用仓库同级的 `sts2-assets`，可用 `STS2_ASSET_ROOT` 指向同布局的只读副本。保留原项目依赖、旧研究资产和受保护的本地环境。第三条命令验证轻量封存、代码与外置清单摘要，第四条重新逐项核对外置清单。外置清单不自含自身或关闭回执，二者通过 `closed.json` 和 `SEAL.json` 串联。

```powershell
python -B -X utf8 experiments/combat-por-3/seal.py test
python -B -X utf8 experiments/combat-por-3/verify_assets.py
```

## 原始记录

- 使用 [协议](protocol.json) 的二进制、依赖和参数摘要。原生研究副本位于 `experiment-logs/combat-por-3/run01/build/a2`。`meta.json` 给出逐文件摘要和离线编译命令。研究补丁以父版 l2 原目录作为只读输入。`source.json` 与 `target.json` 给出前置核查，`identity.json` 链接模型和正式配置。
- `runs/<tag>/plan.json` 给出组、起点、并发及交错顺序。每个祖先和每臂的 `row/<i>-<arm>.json` 是原子发布回执。`private/<i>-<arm>.br` 为 Brotli 压缩的原始 JSON，可用 `work.get` 校验后读取。各场凭证可在 `data[j].proof` 查到。源开局的臂名为 source，实际角色见 role。私有条件键和未揭晓未来不得交给候选。
- pilot、fixed 和 dose 是旧开发供体的不同组合，dev 是另 96 个旧供体。`Droot → roots` 是新 P 开局和按独立键均匀抽取的一步。`Dfight → fights` 是新混合供体和全部入口。`review/<tag>` 是独立读者按块重建的每场结果与逐根数组。`matched/*` 由另一遍原始入口核验产生，覆盖前缀、真实选择、菜单、恢复和成本。
- `shadow/flow` 在开发入口上另行开启明细，按 i、j、根序号定位六阶段。每条轻量记录依次为原轻量排名、H、获准编号、终评编号或空、实际 C 评分、报价后选中、兑现、已证胜、用途、转火次数和折返。原计时不含这次重放。冷载名单和语义摘要在 [cold.json](cold.json)。案例使用 [case-data.json](case-data.json) 的 tag、i、j 及 arm 定位，外置 `cold` 下的同名 .br 存完整菜单、证明和真实动作，`public-*.gz` 仅留公开盘面。
- 压缩后缀 `.gz` 的轻量文件解压后是 UTF-8 JSON。`log-*.gz` 是按祖先、臂、场次、根依次分组的定宽数组，文件内置 columns。`root-data.gz`、`dev-data.gz` 与 `fight-data.gz` 用 columns 和 rows 对齐。roots 的第一个根才是同根研究对象，其余为完成整场 FULL 的工作记录。fight-data 的正负号为 A 减 P。`blocks.csv` 中的源开局行按开局计，固定战斗按场计。
- 对比 [effects.csv](effects.csv) 和 [donor.csv](donor.csv) 时用供体等权。CPU 为秒，表中原始胜率为比例。`cost.csv` 和 `production.csv` 采用物理合计。`jobs.csv` 记录本轮启动的受控 Windows 作业，保留编译期错误及互斥锁拦下的重复尝试。文件写入量含管道和临时数据，不能直接当作存储净增长。

## 作业与故障恢复

本轮实际命令与顺序以 [作业账](jobs.csv) 的 argv 为准，调用形式为 `python -B -X utf8 pojob.py <argv>`。工作目录为独立实验工程，单实例 writer.lock，原生进程置于受控 Windows Job。正式研究前关闭其他生产入口，禁用字节码落盘，数值库每进程一个线程，设置本轮专属临时目录。开发先导后仅增加批间垃圾回收和诊断组尺寸控制，入口不变。实际策略与独立验收代码以冻结摘要为准。

仅在尚未关闭且有授权的运行中可用 `pojob.py status` 查进度，`pojob.py pause` 停止后续派发。确认交流电、剩余空间、内存和父封存后，用同一命令和参数加末尾 `resume` 恢复受支持的生产断点。对 work 先显式补齐 chunk、workers、start 参数，第一块默认起始编号为 0。完整块按回执跳过，未完块核对已有逐祖先摘要再续，孤立的完整 .br 必须通过计划和身份检查。未决保留，不换种。发生真实 FULL 分歧或泄漏时停用相应身份，已揭晓的祖先退出独立验收。已关闭的运行只可读取，不得重开、覆写或补造原计量。

### 本次两项窄范围补充

独立根 427 的原 P 在第 15 场 BOWLBUGS_NORMAL 中达到 2,500 步。原有 settled 列表只有 14 场。抽样键指向全局第 369 步，位于第 335 步开始的未结算场。派发在该祖先前暂停。第一次接口补充仍从 settled 取核查动作，触发索引异常，没有发布结果，保留在 `chain_v0.py` 及计量中。复核通过的 `chain.py` 直接取本场真实公开盘面、335 步实际前缀和随后 34 个动作。先核对该祖先已结算 14 场的入口资源解码，再用同一二进制及同一配置对 427 完成三次请求。三臂都达到步限，均保留为未决。`reconcile.py` 对这个编号使用对应的未结算入口核验，其他编号仍逐个调用冻结校验器。详见 [回执](exception.json) 和 [步限记录](step-limit.json)。

同根复核中存在未发出请求的回合，宿主省略了 decode_ns。补充 `rootreader.py` 在请求与应答字节均为零时只对副本补零，另记 noHostDecode。终局回执的读取解码分开计量。已完成块逐项比较，只有读者耗时可变。两次补充都在独立面板开封之后，已经保留原程序、异常、脚本、输入摘要和重试开销。没有改动冻结二进制、键、预算、策略、计分或排除条件。

冷载前两次遇到分析模块与历史原生宿主同名，随后发现供体 variant 的内存元组会序列化成 JSON 数组。最终 `cases check4` 通过 `coldcase.py` 隔离工作器，并先让新输出往返一次原始 JSON 格式再做语义比较。未删除字段值或放宽数值比较。`auditkeys.py` 也单独启动解释器核对身份，避免同名导入。`chart.py` 可从冻结开发表逐字节复核开发图。`chain_v0.py` 只留作原故障的代码证据。

两次 SHA-256 遍历通过后，原机写入关闭回执。仓库仅保留代码、研究报告、压缩表、校验清单与恢复索引。原始运行、完整世界和二进制均在仓库外。`MANIFEST.json` 列出轻量文件，`SEAL.json` 签收清单与关闭回执。这里的 SHA-256 用于文件完整性核对。
