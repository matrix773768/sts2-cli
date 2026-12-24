# 证据索引、复算与恢复

## 只读复算

默认根目录为代码仓库的同级目录 `sts2-assets/experiment-logs/combat-target-diag-1/run01`，可用 `STS2_ASSET_ROOT` 指向同布局的资产根。原始轨迹、工作器、核验回执和临时构建都不进入 Git。`identity.json` 给出历史依赖和启动身份，`protocol.json` 给出唯一验收计划。主面板冻结摘要为 `4bffd64c8be40f6d8d69441de572d528fa407b0cc7b1d081b7b0c7d23b6f25da`。

在 `sts2-rep` 根目录，下列操作只读。使用相同 Windows Python 3.10、NumPy 2.2.6、orjson 和本项目的原生依赖。

```powershell
python -B -X utf8 experiments/combat-target-diag-1/tgstats.py
python -B -X utf8 experiments/combat-target-diag-1/seal.py test
```

第一条从 `paired.gz` 中的已公布入口配对记录复算。第二条验证轻量清单、封存根、外置 inventory 和既有依赖。完整重资产逐文件验真可运行以下只读片段。运行时间取决于磁盘。

```python
import gzip, hashlib, json
from pathlib import Path
root = Path("../sts2-assets/experiment-logs/combat-target-diag-1/run01")
meta = json.loads((root / "closed.json").read_bytes())
inv = root / meta["inventory"]["path"]
assert hashlib.sha256(inv.read_bytes()).hexdigest() == meta["inventory"]["hash"]
with gzip.open(inv, "rt", encoding="utf8") as stream:
    rows = json.load(stream)
assert len(rows) == meta["files"]
for name, size, sha in rows:
    path = root / name
    assert path.stat().st_size == size
    with path.open("rb") as stream:
        h = hashlib.sha256()
        for part in iter(lambda: stream.read(131072), b""):
            h.update(part)
    assert h.hexdigest() == sha
```

可选的 `python -B -X utf8 experiments/combat-target-diag-1/wincheck.py` 从外置原始记录逐战读取已找到胜路的各次规划，核对没有照原计划执行、同回合获胜和真正延后的区别。该复读只检验 `wincheck.json`，不重跑战斗。主动转火击倒标记以该物理动作内的原生事件为准。`earlierLegal` 仅说明上一步已能合法打出同一张牌并指向同一实例，无法证明当时伤害足够。`downNoRevelation` 限于事件分类为确定动作或终局。

A0 的输入和复算程序按原包保存在 [handoff](handoff/START-HERE.md)，8 份输入对照 POR-2 清单。独立输出见 [audit-check](audit-check/audit.json)。原包单测 `test_focus.py` 共 11 项。首次运行 A 时以结束回合按钮切段的预览只用于调试。[recount](recount/exposure.json) 是按真实回合和随机边界再次读取的最终统计。

## 一个入口的恢复方式

- 由 `protocol.ids` 取 [供体索引, 合格入口序号列表]。在重资产 `supply/scan/rows.gz` 查 OD1 源文件、世界、原始入口序号和重放指纹。验证文件大小、SHA-256、原始 FULL 和种子。使用 `poentry.encounter` 恢复入口以前的完整物理动作带。`entry` 绑定种子和整个前缀。`tg_ids` 只为同一战斗的实例对齐服务。
- 在 `trials/confirm/index/{供体}.gz` 中按入口和臂取得 `raw/{供体}/{入口}-{臂}.gz` 的大小和 SHA-256。其 `record` 含真实战斗、证明和报价，`world.tg` 含每步完整菜单、能量、实例、意图、动作与事件，`search_log` 以 step 关联。`target.count` 从零开始依次是排序时的进攻绑定、窄口径绑定、删除数、排序节点、根保留数、实际尝试进攻绑定、实际尝试窄绑定、入围路径、含一次以上切换、含两次以上切换。计数按出现次数，不能直接相减推导独立状态数。
- `tgread.bundle` 验证逐入口全臂记录及共同前缀，`tgverify.verify_one` 直接从原始回执重读。独立统计使用逐行随机抽样、显式顺序统计量和线性插值，主程序用频数矩阵与 NumPy 分位数。结果见 [independent.json](independent.json)。验收差异留在 `checks/acceptance-differences.gz` 和 `checks/acceptance-flips.gz`，严禁进入开发案例选择。
- 开发样本由 `case-index.gz` 定位到 `catalog.gz`。在 `trials/pilot|extra|mechanisms` 或第三幕迁移组查找原始父入口及各臂候选，`target.edges` 以菜单索引前缀为键，`target.labels` 与 `options` 一一对应。读取 `paired/{组}/cases.gz` 指定的承诺与历史，`index/{编号}.gz` 指向每条分支及独立证明。局部运行只给原生驱动器传递入口前缀、已冻结的本次动作和必要的独立键。真实后缀与动作施行结果只给验证器。不要在搜索时读取原始结算记录。`tables/local-diffs.gz` 的差值方向由 k 减 l 定义，`tables/local.csv` 是按根和祖先汇总的描述性表，`tables/events.gz` 保存定向机制事件。开发对照不提供独立确认。
- `roster.gz` 的 screen、probes 和 confirm 以及 POR-2、旧研究注册表、[第三幕入口](third-builds.json) 均不允许作未来独立证据。`deep-exclude.gz` 是合并的种子、主世界与 low32 排除清单。没有启动 DEEP。

## 认证和安全

按原始 W-safe 工程树与其已保护的模拟内核离线构建。`build/f2/meta.json` 和 `build/key2/meta.json` 记载生产与独立验真程序来源、命令和逐项摘要。`build/core/pin.json` 绑定加入纯观察钩子的内核。`fixed/cold0` 与 `fixed/cold1` 对应原版及新版本的旧故障与语义重放。新二进制升级仅适用于本研究。所有认证战斗均要求实际动作与结算、条件价格物理带、整段原生带和外部边界验证通过，核对零战斗 Actor。先导归档后才锁定独立供体。正式样本定义不依赖搜索结果。阶段重读和结果生成只在本轮工作副本运行。

本轮 Q 目录内的 `release-data.json` 固定全部研究样本分区和行清单。按其摘要排序抽取重放对象，用新进程重新冷载权重、前缀和原生程序，比较完整语义及内部报价，排除计时噪声。随后逐文件进行两遍独立摘要，发布 `closed.json`。本地 Git 轻量包以 `MANIFEST.json` 和 `SEAL.json` 约束。`cost-jobs.csv` 的 CPU 来自 Windows Job Object，包含验证、失败的准备尝试与受管子进程，不包含编辑、非作业只读查验、等待、主机其他应用或封存后的 Git 操作。`search-cost.csv` 中的每战 CPU 和作业 CPU 有重叠，不相加。

如果需要复演，保留当前只读封存，在新获授权的空命名空间按同一身份挂载并验证现有资产。先校验来源，再复核合法入口和隐藏带。缺文件、版本不一致或低位世界冲突都应就地标明，不换种、不回写本轮或此前存档。
