# GRM-3 复算与恢复

## 从仓库复算主结果

[研究报告](REPORT.md)与[方法](METHOD.md)对应同一份原始封存。仓库内保留报告、图表、预登记和复核摘要。进入 `docs/grm-3` 后，用 Python 标准库就能复算各剂量的配对差和三档均值。筛选 64 维、主读出 K、新真实搭配 Z，按七个种子和三个剂量配对。每个误差已经在族内按对、族间按族等权汇总。

```python
import csv
from statistics import mean

with open("tables/L3_seed.csv", encoding="utf-8-sig", newline="") as f:
    rows = [r for r in csv.DictReader(f)
            if (r["width"], r["stage"], r["panel"]) == ("64", "K", "Z")]
values = {(r["dose"], r["seed"], r["arm"]): float(r["error"]) for r in rows}
seeds = sorted({r["seed"] for r in rows})
assert len(seeds) == 7 and len(values) == len(rows) == 42
gain = [mean(values[k, s, "G"] - values[k, s, "A16"] for s in seeds)
        for k in ("4", "16", "64")]
print(gain, mean(gain))
assert abs(mean(gain) + 0.08897550962903605) < 1e-12
```

[各剂量与区间](tables/interval.csv)、[逐对结果](tables/primary_pairs.csv)和[逐种子结果](tables/seed.csv)可交叉核对。[清单](MANIFEST.json)与[封存摘要](SEAL.json)对应原始本机目录。仓库版方法和复算说明调整了本地路径与引用。下文的脚本、逐根答卷和完整复核命令在本机封存或解压后的轻量包中使用。

## 仅用轻量包

解压 `GRM-3-light.zip` 后进入 `GRM-3`。下面的只读脚本不会导入训练环境。第一条按清单读取文件，第二条执行交接包的负例、完整性检查和主点计分。第三条用 NumPy 从明细和分区复算主点、跨剂量差及两套配对区间。使用 Python 3.10 或以上且保留断言。本机轻量复算使用 3.10.11 和 NumPy 2.2.6。

```powershell
python -B -X utf8 verify_seal.py
python -B -X utf8 original/check_grm3.py primary.json primary.csv
python -B -X utf8 offline.py
```

核对 [原包输出](selftest.txt) 与 [离线输出](offline.txt)。预期 20 对、四族、七种子、5,120 根、215,040 行。第一行 gain 为 −0.08897551，整对区间 [−0.17626064, −0.02278599]，模板区间 [−0.09783261, −0.07915512]。核对的是明细内的算术、绑定和汇总。重建原生真值或神经网络预测需下节资产。

## 本机完整核验

- 以仓库根目录为起点，轻量目录为 `..\GRM-3`。原始压缩包和 SHA-256 旁证位于该目录。压缩包内不递归包含自身和旁证。
- 大文件根为 `..\sts2-assets\experiment-logs\grm-3\main`。训练和正式预测在 `formal`，先导在 `engineering`。零字节互斥文件与临时缓存不入资产清单。
- 在原始轻量目录执行下列只读命令。同时检验本地载荷、外置资产、ZIP 完整性以及逐成员回读。外置核验不要求 GPU。轻量包解压到别处时可省去这两个选项。

```powershell
python -B -X utf8 verify_seal.py --external --zip
Get-FileHash -Algorithm SHA256 -LiteralPath .\GRM-3-light.zip
```

`MANIFEST.json` 映射相对路径到长度和 SHA-256，`SEAL.json` 记录其摘要、封存时点和父版状态。校验串从 [parent.json](parent.json)、[prelock.json](prelock.json)、[single-lock.json](single-lock.json)、[frozen.json](frozen.json)、[heads.json](heads.json) 到 [blind.json](blind.json)。[独立转录](independent.json) 绑定外置 `formal/independent`。原始对照配置摘要如下。

| 文件 | SHA-256 |
|---|---|
| prelock.json | `f9ef8700e1b8553fc927aa0dda869dc991bdc3146ed5cf824797abed0a7453c0` |
| frozen.json | `c5bececcf9a35c83df28112888115779b694fed3f9ac21370fccdfa3341b1d7f` |
| primary.json | `38f44bc3f262952dffbe348f7dc99c5302d46a05c3ee8fd3ee4e47713b5c8278` |
| primary.csv | `d9607bee99833e57cac117ab3898014e5b67c33bd7a717e6025bf05a2313cf95` |

## 证据地图

1. `lists/*.gz` 是 gzip JSON，分别列实体、单卡条件、匿名事件和组合根。`scope.py` 规定公共语法与范围，`entities.py` 规定虚拟合同，`worlds.py` 固定题目，`generate.py` 按块原子写数据、事件与 done 回执。`production.json` 给出每块长度与摘要。
2. `formal/<分区>/<四位块号>/data.npz` 保存实际数组，原生事件另在 `events.gz`。块序以分区内位置为准。组合每 1,024 根一块，每根按关、开两条存事件。`independent.py` 重建原生物理量，`crosscheck.py` 独立重建主量和区间。Windows 的导出入口为 `crosscheck_export.py`。冻结的 `curves.py` 输出后须用 `dose_columns.py` 修正二级表。`overview.py`、`diagnostics.py`、`modes.py`、`charts.py` 对已冻结的分数做汇总和作图。
3. `moments.npz` 存前缀统计及两条排列，`prior.npz` 存每个种子的旧特征。单卡头与组合头输出在 `formal/predictions`，组合条件读出在 `formal/scores`。`parent_T.npz` 仅供揭晓后的具体 P0 共同题比较。P0 恢复依赖同级 GRM-2、GRM-1 和对应旧外置封存，七套父 P0 权重位于 `sts2-assets/experiment-logs/grm-2/main/fit/<seed>/P0.pt`。权重摘要按 `<seed>P` 索引。
4. 系统 Python 用于原生和统计，包含 orjson 3.11.9。GPU 作业用同级 `rep3e-build/venv/Scripts/python.exe`，CUDA 确定性模式见 `base.py`、`model.py`。原生程序身份取父版本 `engine.json` 两个 SHA-256。独立验证的另一可执行文件与标量读取器不能替换为生成侧预测。

## 中断恢复口径

本轮已经封存。复算明细直接使用上面的只读脚本。训练、生成和复核入口会写作业日志，重演须在独立工作副本和对应外置副本进行，避免改变本轮或任何父版。沿用 `GRM-3` 末级目录名及相邻目录布局。源清单、环境、输入摘要和配对种子应与预登记一致。任何新输出另行留档。

- 数据块按 `done.json` 及 tag、逐文件摘要验证后跳过。缺回执的块要先核验，不能仅按文件存在推算已完成。
- `formal/models/<d>/e3.pt、e7.pt、e11.pt、e15.pt` 分别存第 4、8、12、16 轮完成态，各自包含三个臂与七个独立种子。`model.restore` 核验参数哈希，传入优化器时同时恢复 AdamW、CPU 与 GPU 随机状态。`train3.fit1` 在最近完整轮次之后接续。训练抽样按种子与轮次确定，见 [训练流摘要](tables/schedules.csv)。
- 组合头文件为 `K4.pt、K16.pt、K64.pt` 与相同后缀的 PK，64 维另有 N。`fit3` 按已完成的累计剂量接续。先重建 `snapshot.json` 绑定的固定表示，`encode` 的 embedding 及 raw 哈希必须一致。K 只有 G、A，PK 有 G、A、P，N 是额外共享前缀头。
- 本轮 `recovery.py` 已经从 d=64 的 e11 重放最后 4 轮共 128 步，从 K4 重放新增的 32 步至 K16。两项均达到原参数哈希。新进程还对五宽度的所有单卡输出和 K 的三剂量读出做逐位复现，见 [冷载记录](tables/cold.csv)。PK、N 的所有检查点均核对文件摘要，未逐档做中断续训。冷载检查和重放不构成新增训练样本。
