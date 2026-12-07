# PORTFOLIO-5C · 整幕复现

冻结配置见 [实验合同](../../docs/m1-rep-15-portfolio-5c-contract.md)。实验目录保留工作树中的账本和外置资产指纹。外置路径相对于同级资产仓库 `../sts2-assets/`。每个原生收集分片包含原始种子、动作带、地图与选牌记录、战斗 C、逐场结算、最终库存、分房间评分器身份和计时。对应 `-proof.json.gz` 以同一分片指纹绑定独立原生重放。

| 账本 | 用途 |
|---|---|
| `clock.json` | 实际运行绝对时钟 |
| `world-plan.json`、`source-audit.json` | 冻结开局、批次、顺序、来源隔离 |
| `policy-lock.json`、`build.json` | 评价器、局外、原生桥及独立重放身份 |
| `pilot.json`、`jobs/` | 原生先导、失败收据、进程组资源与回收 |
| `production.json` | 同一初始世界的双臂执行、重放、已分配分母及分片索引 |
| `analysis.json` | 汇总、配对区间、成本、路线与死亡诊断、逐局摘要索引 |
| `assets.json`、`archive.json` | 原始外置资产字节指纹、归档复核与代码指纹 |

以下命令应在仓库根目录及可写的隔离研究副本中执行。若复现原冻结开局而原截止已过去，应在副本中设置带时区的新绝对时钟，独立保存原始钟及既有归档。运行端按 Windows Job 绝对截止回收进程树，安全停止线在 `world-plan.json` 中。

```powershell
python engine/ExplorationLoop/act_portfolio_test.py
python engine/ExplorationLoop/act_portfolio_launch.py act_portfolio_build
python engine/ExplorationLoop/act_portfolio_launch.py act_portfolio_run --pilot
python engine/ExplorationLoop/act_portfolio_sources.py
python engine/ExplorationLoop/act_portfolio_launch.py act_portfolio_run
python engine/ExplorationLoop/act_portfolio_report.py
```

绝对截止前可重启同一未封存任务。程序保留已登记的整批开局，校验分片身份并复用已原子写入的独立原生执行及重放。完成一臂的重放后才更新对应账本字段。恢复计时与完整当次实跑计时分开，未齐尝试保留在其分母中。最终分析可单独读取两臂账本及外置资产，无须重跑游戏或访问封存的确认结果。
