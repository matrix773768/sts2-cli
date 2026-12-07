# CEILING-0 · 复现与证据

[系列规划](../../docs/m1-rep-16-ceiling-plan.md) · [冻结合同](../../docs/m1-rep-16-ceiling-0-contract.md) · [结果](../../docs/m1-rep-16-ceiling-0-results.md)

| 入口 | 内容 |
|---|---|
| `source.json` | 冻结 24 根、3,768 个历史 Boss 入口、5C 原证据索引 |
| `jb.json`、`jb-live.json` | 原动作复放、冻结 O96 重搜及独立原生证据 |
| `roots.json`、`boss-loss-roots.json` | 公开入口证据和隔离私有快照、全失败集双冷恢复 |
| `compatibility.json` | 公开状态、合法菜单及发布词表差异 |
| `sn-host-*.json`、`sn-model-*.json`、`sn-play-*.json` | 发行宿主、原生泄漏验收、权重和固定评分账本 |
| `cs.json`、`cs-admission.json` | 已打开工程正对照与真实 Boss 旧接口的明确拒绝 |
| `dependency-sources.json`、`assets.json`、`archive.json` | 版本、指纹、资源及 Windows Job 回收收据 |

外置路径相对于 `../sts2-assets/`。私有路径以 `oracle-private`、`private` 或 Oracle 工程路径标识。SpireNet 原生探针只从官方宿主进程读取公开帧。5C 入口摘要及由真实物理前缀恢复的 Rust 快照各自保留，现有 CS 旧宿主无法读取后者。

在隔离研究副本中设置带时区的新绝对时钟，保留现有归档。下面命令从仓库根运行。源码和公开权重引用由 `dependency-sources.json` 锁定，SpireHost 使用匹配的本地游戏安装，CS 使用已有 HK1A 本地宿主。所有游戏 DLL 及大模型均留在外置目录。

```powershell
python engine/ExplorationLoop/ceiling0_launch.py ceiling0_assets
python engine/ExplorationLoop/ceiling0_launch.py ceiling0_native
python engine/ExplorationLoop/ceiling0_launch.py ceiling0_native --live
python engine/ExplorationLoop/ceiling0_launch.py ceiling0_root
python engine/ExplorationLoop/ceiling0_launch.py ceiling0_root --loss-index
python engine/ExplorationLoop/ceiling0_compat.py
python engine/ExplorationLoop/ceiling0_launch.py ceiling0_cs
python engine/ExplorationLoop/ceiling0_launch.py ceiling0_cs_admit
python engine/ExplorationLoop/ceiling0_launch.py ceiling0_sn official9
python engine/ExplorationLoop/ceiling0_launch.py ceiling0_sn advisor9
python engine/ExplorationLoop/ceiling0_launch.py ceiling0_sn_probe official9
python engine/ExplorationLoop/ceiling0_launch.py ceiling0_sn_probe advisor9
python engine/ExplorationLoop/ceiling0_report.py
```

`ceiling0_fetch v1.1` 和 `ceiling0_fetch v2.2` 可单独恢复官网下载。完整发布 SHA-256 一致后才加载对应 `.pt`。原始 HTTP 超时留下的部分文件无模型准入权限。大型外置文件不随 Git 提交。
