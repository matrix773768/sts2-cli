# GRM-3-DIAG-1 复算与文件地图

[主报告](REPORT.md) · [方案](plan.json) · [核验账本](LEDGER.md) · [原任务书](original/GRM-3-DIAG-1.md)

## 报告级复算

使用 Python 3.10 以上和 NumPy。进入报告所在目录，下面的命令直接复算全部 476 个区间记录，无须游戏、训练环境或外置文件。原机为 Python 3.10.11、NumPy 2.2.6。

```powershell
python -B -X utf8 intervals.py
```

`units/Z.npz`、`units/H.npz`、`units/X.npz` 是逐根先求绝对增量误差、再平均配对种子的紧凑结果。`errors` 轴为表示臂、方法与剂量、根，`methods` 含 E 和三档各 A/B/C/V/D 共 16 个索引。`ids`、`pairs`、`family`、`template` 保存配对和聚类键。对应 [数值汇总](tables/metrics.csv)、[所有区间](tables/intervals.csv)、[方向](tables/signs.csv)。E 在单方法表 k=0，比较表沿用它的同一组值。区间表 k=−1 是原方法 A 的三档平均 G−A16。

`tables/pairs_Z.csv` 与 `tables/pairs_Z19.csv` 分别为每档 20 和 19 对，每行有两臂所有方法。`tables/strata.csv` 分开种子、族、对、请求数、模式等切片。区间按原排序在每族抽取整对，或按全局完整手牌模板重抽并在对内归一。Z、Z19、H、X 随机种子依次为 573108 至 573111。每种抽法 5,000 次。主差 A16 在 Z、Z19 分别应得 0.25860971、0.04072359。

## 本机独立封存

原始本地目录为工作区下 `GRM-3-DIAG-1`，轻量包为该目录中的 `GRM-3-DIAG-1-light.zip`。原始封存清单与封存摘要对应整个本机诊断目录及外置载荷。报告级副本只保留阅读与复算所需材料。以下命令在原始目录执行，解压后的轻量包若没有额外载荷，第一条用不带参数的 `offline.py`。

```powershell
python -B -X utf8 offline.py --external --zip
python -B -X utf8 original/check_diag.py
python -B -X utf8 original/check_diag.py ../GRM-3
python -B -X utf8 original/check_diag.py primary.json ../sts2-assets/experiment-logs/grm-3-diag-1/main/comparisons/A16/64/scores.csv
```

外置目录 `../sts2-assets/experiment-logs/grm-3-diag-1/main` 保留以下证据。

- `predictions/{面板}_{方法和剂量}.npz` 保存 48 份逐根预测，`sides` 的轴为 G/A16、七种子、根、关闭/开启。E 文件没有剂量后缀。`truth/{面板}.npz` 保存原生标签与相同顺序的两侧真值。逐根主差另见 [A16 K64](tables/primary_roots.csv)。
- `comparisons/{G或A16}/{4或16或64}/scores.csv` 共六个交接格式长表。相同的父版 `primary.json` 用于全部六次调用。比较器输出见 [reference.csv](tables/reference.csv)。
- `cases.json` 保留四根有序手牌、公开条件、原生事件和真值。`tables/case_detail.csv` 中 p0 至 p9 顺序见 [字段表](fields-map.json)。off、on_active、on 分别为关闭分支、强制激活分支与模型概率混合的开启侧。capped 表示达到敌血上限的概率，shortened 表示杀死敌人使后续请求没有执行的概率。它们可以不同。added_against_A 为该种子该根的误差减原方法误差，E 参照 K64。

原机完整重建还需要 GRM-3 原封存、同级旧规则文件与 orjson。`common.py` 负责身份校验，`register.py` 锁定规则，`wire.py` 仅提取父版已核验的纯解码函数，`evidence.py` 验证 D 的结构与事件，`panels.py` 聚合，`export.py` 生成六表，`independent.py` 和 `challenge.py` 独立复算。文件内的作业入口会写日志，封存后用上面的只读复算入口。单次实跑已经保存原始张量身份、逐根预测摘要、独立核验和差错收据，不需重新训练或运行原生游戏。
