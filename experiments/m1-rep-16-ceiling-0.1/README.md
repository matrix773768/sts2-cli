# CEILING-0.1 · 复现与证据

[合同](../../docs/m1-rep-16-ceiling-0.1-contract.md) · [结果](../../docs/m1-rep-16-ceiling-0.1-results.md)

| 索引 | 证据 |
|---|---|
| `environment.json` | Steam 目标构建、当前本机程序集和清单访问结果 |
| `rust-prefix.json` | 冻结 24 根双冷 Rust 恢复、按序物理状态、合法菜单和待选动作执行 |
| `control-prefix-diff.json` | v0.114.0 .NET 的原始长种子工程对照及首次差异或绑定停止点 |
| `host-*.json`、`sn-public-control.json` | 独立官方公开宿主、ABI 构建、CPU FP32 与隐藏扰动证据 |
| `cs-live-control.json`、`hk-native-potion.json` | 活体对象导入实验、ABI 拒绝、v0.113.1 原生用药胜路与负例 |
| `admission.json`、`archive.json`、`jobs/` | 两系统的逐根准入、外置指纹复核和 Windows Job 回收 |

外置路径相对于 `../sts2-assets/`。文件名含 `private` 的原生账本只用于物理恢复和 Oracle。公开模型复验只读取官方宿主的 wire 观察。程序不把私有原生输入转给 SpireNet。

在隔离研究副本设置本轮 `clock.json` 的时区和新绝对截止，保留现有归档。以下命令从仓库根开始。使用 CEILING-0 已认证的外置依赖和 5C 的原始动作带。

```powershell
$env:PYTHONPATH = ((Resolve-Path engine/InfraFast1).Path, (Resolve-Path engine/ExplorationLoop).Path) + (Get-ChildItem engine -Directory | Where-Object Name -ne 'RunReview' | ForEach-Object FullName) -join [IO.Path]::PathSeparator
python engine/ExplorationLoop/ceiling01_launch.py ceiling01_native
python engine/ExplorationLoop/ceiling01_launch.py ceiling01_host control-1140
python engine/ExplorationLoop/ceiling01_launch.py ceiling01_host root-capture-1140
python engine/ExplorationLoop/ceiling01_launch.py ceiling01_host abi-1131
python engine/ExplorationLoop/ceiling01_launch.py ceiling01_host oracle-1140
python engine/ExplorationLoop/ceiling01_launch.py ceiling01_capture
python engine/ExplorationLoop/ceiling01_launch.py ceiling01_public
python engine/ExplorationLoop/ceiling01_launch.py ceiling01_solver
python engine/ExplorationLoop/ceiling01_launch.py ceiling01_hk_replay
python engine/ExplorationLoop/ceiling01_archive.py
```

ABI 探针可能报告编译或导入失败。两个系统是否准入以 `admission.json` 状态为准。重新执行 `ceiling01_hk_replay --reuse-build` 只复用已验指纹的本轮宿主，再冷启动求解与原生执行。
