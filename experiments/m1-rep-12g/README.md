# REP-12G 实验合同与复现

研究基点 `research/m1-rep-9d2a@dbc5a39`。模型、引擎、65,536 场自然数据、随机屏障、候选生成及部署合同取自 REP-12F。保留 12D 剩余确认世界与 12F 未开的整幕面板。外置路径相对于仓库同级的 `sts2-assets`。所有物理和模型身份使用 SHA-256 绑定。

## 数据

- 从冻结 U5313 的自然第一幕运行获取战斗入口，以及由来源世界与入口步数散列固定的一处后续公开前缀。源世界预先分为先导、训练、开发、独立候选确认、开发实战、独立实战和备选整幕。未产生已决入口的来源世界单列。
- 冻结 A32 和 12F 同预算机制包入口在同一节点生成菜单并逐次比对。候选保留冻结首选、可用原参考、近分机制备选、一个更多机制差异或 seeded 随机备选。最多四条完整物理路线，同首动作的不同完整方案可以同时存在。结算读取发生于菜单封存之后。
- 对每条路线，重放原自然前缀，并在同一个根按固定样本编号独立重排未知牌的中间段、重置战斗内部随机流。保留实牌序机制、已知顶底、公开牌堆多重集、全部其他战斗变量和外层运行状态。两条路线从同一条件世界出发，后续依各自原生规则推进。各路线也在未修改的原世界进行续战核验。
- 强制完整合法路线后，由冻结 U5313 完成战斗。独立物理重放逐项复核动作、边界及结算。真实死亡记零，真实胜利记录已兑现的结算 HP。未决和失败保留状态。主样本集要求所留候选的每个主条件世界与原世界通过核验。八次独立复评与八次主标签分离。

## 对照

| 臂 | 输入 | 自然 MSE | 候选绝对 MSE | 同根中心化 MSE |
| --- | --- | --- | --- | --- |
| A | 冻结旧评价器 | — | — | — |
| FB、FC | 冻结 REP-12F 残差 | 冻结 | — | — |
| BN、CN | 12F 对应残差继续训练 | 是 | — | — |
| B0、C0 | 原始公开或公开加未来特征 | 是 | η=1 | — |
| B1、C1 | 原始公开或公开加未来特征 | 是 | η=1 | λ |

BN/CN 与四个主臂共享自然抽样、步数和初始化，用于控制继续训练本身。主四臂共享完全相同的候选与自然呈现序列。同根损失先按候选数平均，再按根平均。真实终局以原生 HP 直接计分，亦可成为中心化损失的比较锚。开发选点使用观测后悔、价值差 RMSE 和自然 RMSE 的共同加权规则。保留同更新步数的比较。独立面板开始前冻结实际实战参评名单与整幕门槛。

## 复现

使用冻结环境与本地依赖。复现名称与带时区的时钟使用新身份，避免覆盖首轮资产。

```powershell
$env:REP12G_REPRO_ID = 'recheck'
$env:REP12G_REPRO_START = (Get-Date -Format o)
python -X utf8 engine/RelativeValue/host.py build
python -X utf8 engine/RelativeValue/host.py produce pilot 32 144
python -X utf8 engine/RelativeValue/host.py produce gate
python -X utf8 engine/RelativeValue/host.py produce variance
python -X utf8 engine/RelativeValue/host.py produce original
python -X utf8 engine/RelativeValue/host.py produce train 1024 8192
python -X utf8 engine/RelativeValue/host.py produce dev 96 512
python -X utf8 engine/RelativeValue/host.py encode natural
python -X utf8 engine/RelativeValue/host.py encode holdout
python -X utf8 engine/RelativeValue/host.py evaluate encoder
python -X utf8 engine/RelativeValue/host.py produce preview
python -X utf8 engine/RelativeValue/host.py fit pilot
python -X utf8 engine/RelativeValue/host.py fit main
python -X utf8 engine/RelativeValue/host.py evaluate dev-menus
python -X utf8 engine/RelativeValue/host.py evaluate dev-battle
python -X utf8 engine/RelativeValue/host.py evaluate seal
python -X utf8 engine/RelativeValue/host.py produce confirm 144 768
python -X utf8 engine/RelativeValue/host.py evaluate offline
python -X utf8 engine/RelativeValue/host.py evaluate battle
python -X utf8 engine/RelativeValue/host.py evaluate battle-tapes
python -X utf8 engine/RelativeValue/host.py evaluate act
python -X utf8 engine/RelativeValue/host.py report
```

第二种子复核用 `fit repeat` 及 `evaluate repeat`。有余量时用 `fit zero` 及 `evaluate zero` 比较相同零残差起点。用 `produce snapshots train`、`produce snapshots dev`、`produce snapshots confirm` 独立恢复归档根的完整公开状态。使用安装 ReportLab 的 Python 执行 `engine/RelativeValue/figures.py` 可复现学习曲线。原生监督器以 180 分钟硬截止约束工作器，开发截止后留出 30 分钟用于核验与归档。
