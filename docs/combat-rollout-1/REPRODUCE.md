# 复算与构建

## 直接复算

在仓库根运行下列只读命令。第一条只使用轻量材料和 Python、NumPy，重新计算所有全样本配对区间、整战均值及实用线超限数。第二条还要同机原件，检查 ZIP、每个轻量文件和逐件原始清单。无需启动游戏或打开其他供体。

```powershell
python -B -X utf8 experiments/combat-rollout-1/readbackro.py
python -B -X utf8 experiments/combat-rollout-1/readbackro.py --archive --full
```

## 材料位置

- 以仓库根为基准，本轮重件在 `../sts2-assets/experiment-logs/combat-rollout-1/run01`。同级 jobs 目录为每次调用的进程回执，ZIP 为 `../sts2-assets/experiment-logs/combat-rollout-1/COMBAT-ROLLOUT-1-HANDOFF.zip`。原件文件表在 inventory.gz，其自身和最后的 closed.json 不计入清单。closed.json 保存清单和轻量 ZIP 的校验值。
- [冻结配置](FREEZE.json) 给定程序、开发测量、角色、口径和预定预算。[入口表](ENTRIES.csv) 给出所用供体和原件校验。[复核记录](REVIEW.json) 绑定构建、原始承诺、主表和复核脚本。[作业记录](JOBS.csv) 给出封存前各次调用的实参、返回码、耗时及资源。所有重试的成功结果都沿用对应阶段的同一设计。
- start.json 给出 ZIP、历史依赖和编译器。sample.json 的 split 是权威分组。历史难例和 M 项在生成阶段共用开发命名空间，入口读取器按 split 赋予实际 phase。case-origin 单存指定的历史两项。origin 中早期对部分难例用普通规则取出的第二项没有参与结论。
- bin 内 pilot 用于关闭逻辑与续策验证，one 为原子动作的初版选点，arc 是跨观察的正式候选，broad 只改模拟菜单宽度。各自有最终生成源码、实际编译命令、输入指纹和可执行文件。主研究目录的 Rust 文件为最后版本，旧原型复现以相应 bin 快照为准。before.gz 保留冻结时的本轮代码。历史实验路径均相对上述 experiment-logs。TREE-12 的 combat-tree-12/run01/hive/unified 供 b7 和外部库，combat-draw-2/run01/bin/e2 供 DRAW-2，combat-search-sharing-1/run01/bin 下 release1 与 judge1 分别供比较程序与独立续战。模型及规则以 start.json 和相应历史 pin 为准。
- S、pair、cases、widecases、wide、risk、m 保存先导和开发对照。path 保存实测在线决策及初筛、局部规则和最终新列。choices/retest.json 先于 judge/retest/book.json 写入，后者给出逐根的条件基号和实际要评的槽。judge 各目录保留逐列终局。native 是整战和验证凭据，cold 是逐场冷复演，repeat 是隐藏顺序及列序复算，back 是原 judge1 独立程序重放的强续战列。cross 与 retime 是锁后解释和核时，没有进入算法选择。

## 如何检查任意一根

在仓库根进入只读 Python 会话。以下例子独立读取正式承诺与未见条件，直接重算主比较的单根效用。大文件不需要解压到磁盘。

```python
from pathlib import Path
import gzip, json
d = Path("../sts2-assets/experiment-logs/combat-rollout-1/run01")
items = json.loads((d / "choices/retest.json").read_bytes())["items"]
for key, entry in items.items():
    a, b = (entry["votes"][m] for m in ("target", "rank0"))
    if a == b:
        print(key, 0)
        continue
    with gzip.open(d / "judge/retest" / (key + "-0000.gz"), "rt") as f:
        z = json.load(f)
    assert z["menu"] == entry["menu"] and len(z["runs"]) == 16
    def u(k, j):
        h = z["runs"][k][z["ids"].index(j)][0]
        assert h is not None
        return h + 48 if h else 0
    print(key, sum(u(k, a) - u(k, b) for k in range(16)) / 16)
```

## 作业约定

原基点为 92fd5d78bb86899d192d8c4293dee01582066898。重跑需要本地规则、权重、开发入口、原工具链、Python 依赖和独立证明程序。封存目录关闭后禁止写入。若另起一轮，应为新研究选择新输出位置，并用原基点和固定配置重建。不要将当前主工作区回退到历史版本。原始命令形式为 `python -B -u -X utf8 experiments/combat-rollout-1/job.py` 加 [作业表](JOBS.csv) 中的参数。早期 baseline 模块为避免旧代码同名导入，已改名为 anchorsro。初版的生成脚本已发展到最终版本，不应把在最终脚本上指定旧标签当成还原旧版。

复查数据关系时，根据 [独立读者](../../experiments/combat-rollout-1/independent.py) 检查逐列计费、承诺时间及结算。[数值复核](../../experiments/combat-rollout-1/reviewro.py) 重算 R12、局部和 A 的回传。[采样执行](../../experiments/combat-rollout-1/judge.py) 不导入实验策略的输出权重。重认证需要独立进程，不能把在线列当作计分样本。
