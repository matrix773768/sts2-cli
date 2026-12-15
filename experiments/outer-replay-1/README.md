# OUTER-REPLAY-1

[合同](../../docs/outer-replay-1-contract.md) · [架构](../../docs/outer-replay-1-architecture.md) · [实验报告](../../docs/outer-replay-1-results.md) · [长期研究设计](../../docs/outer-replay-design-notes.md)

固定世界的三幕求解实验。四条完整胜路来自看过结果后安排的追加搜索。48 个预分配组合均未在各自预算内出现完整通关。不要将胜路出现比例用作 NoSL 胜率。

## 轻量复算

在仓库根目录运行，Python 3.10.11、标准库，启用断言。无需安装游戏、原生工作器或网络依赖。

```powershell
python -B experiments/outer-replay-1/rp_marks.py
python -B experiments/outer-replay-1/verify_results.py
```

预期最后一行 `verified 38 57`。检查范围包括三种 Boss 进度正反例、分配名单、每次收费与截止、同种子自然起点、分组和逐世界指标、模型检验算术、配对测量键、相邻阶段差、满血终结样例、首胜中 Uppercut 的可见贡献、全部追加分支与四条完整复演凭证的关联、文件 SHA-256 和作业回收。这里用的是轻量摘要。独立 FULL 及从开局冷复演在生产中完成，脚本不会启动游戏或再次运行原生证明。

| 位置 | 用途 |
|---|---|
| [逐世界结果](results/search/worlds.csv) 和 [主对照](results/search/comparison.json) | 按臂、世界和核秒切点查看。`groups.json.gz` 含预算外最后一次尝试，用 `inside` 区分 |
| [模型](results/search/model.json) 和 [菜单抽查](results/search/diagnostics.json) | 旧祖先、训练权重引用、同敌人方向和动作覆盖 |
| [成长片段](results/diagnostics/segments.csv) 和 [筛选计数](results/diagnostics/screen.json) | 一行一个相邻阶段与敌人。`hp_before` 和 `hp_after` 为路线实际生命，单挑取对应满血。`picked` 和 `removed` 是带等级的多重集差，升级会同时出现于两列 |
| [相邻路线](results/diagnostics/conditions.json) 和 [阶段快照](results/diagnostics/stages.json.gz) | `ready` 为独立满血单挑，`carry` 继承真实首战后资源。`followup.json.gz` 同时含第三条胜路、保药与过高评分抽样，`fourth.json.gz` 为第四条 |
| [完整胜路](results/witnesses/victories.json) 和 [成长记录](results/witnesses/paths.json.gz) | 按动作摘要连接四次空前缀重算、局外动作、真实牌表及计数。终幕逐动作见 `diagnostics/win1.json.gz` 至 `win4.json.gz` |
| [追加搜索](results/witnesses/summary.json) 和 [分支记录](results/witnesses/branches.json.gz) | 组内尝试费用、重复、后代及首次命中，`deep` 组的 `parent=-1` 代表给定起点 |
| [资源](results/resources.json) 和 [清单](results/manifest.json) | 任务 CPU、日志与源快照引用、关闭前磁盘统计及轻量证据指纹 |

## 代码和生产边界

- `cradle.py` 只在本进程重绑上一轮监督接口。`rp_compile.py` 和 `rp_actions.py` 用独立构建和只读动作观察。`rp_marks.py`、`rp_assay.py` 和 `rp_pairs.py` 区分实战终结、单敌标准化和继承资源复测。
- `rp_panel.py`、`rp_guide.py`、`rp_opportunity.py` 执行主对照。`rp_lessons.py`、`rp_kernel.py`、`rp_extension.py` 和 `rp_more.py` 提供历史实测、二阶核、增补分配和部署。`rp_tail.py`、`rp_next.py`、`rp_finish.py` 处置本轮特定中断和继续点。
- `rp_pursue.py`、`rp_rescue.py`、`rp_window.py` 和 `rp_lineage.py` 仅在事后选定的世界内探索。`rp_confirm.py` 从原种子空前缀重算。`rp_growth.py`、`rp_resources.py`、`rp_belt.py`、`rp_overrun.py` 等在独立副本诊断。
- `rp_book.py` 汇集收据。`rp_stats.py`、`rp_findings.py`、`rp_segments.py` 提供不依赖原生工具的统计。`rp_release.py` 在封存前分批生成轻量证据。程序版本以各作业代码快照为准，`source/files.json` 是最终研究脚本的指纹。

这批 Windows 一次性作业已关闭。原生构建、完整轨迹、模型权重及作业日志在 `../sts2-assets/experiment-logs/outer-replay-1/first`。文件引用均相对 `../sts2-assets`，以字节数和 SHA-256 定位。生产使用上轮只读原生源码副本、Rust、Python、NumPy 及既有原生依赖。入口内固定的时间、世界、代码基点、工作根和保护线记录本批作业。历史根保持只读，后续生产使用不同的实验根和单独预算。

## 从外部封存复查阶段预测

这项补充分析使用本机原始资产和 NumPy。下列 Python 在仓库根目录运行，仅读取文件，不调用原生模拟。只测量旧权重从未拟合的祖先，实际条件战斗仍以 `stages.json.gz` 为准。第一行输出依次为比较数、种子数、方向正确数、观测上升数和预测变化绝对值至少 0.20 的数量，预期 `54 8 28 36 0`。

```python
from pathlib import Path
import json, gzip, hashlib, sys
root = Path("experiments/outer-replay-1")
sys.path.insert(0, str(root))
from rp_kernel import Readout
from rp_segments import segments

def read(path, ref=None):
    data = path.read_bytes()
    if ref:
        assert hashlib.sha256(data).hexdigest() == ref["sha256"]
    return json.loads(gzip.decompress(data) if path.suffix == ".gz" else data)

def pinned(ref):
    return read(Path("../sts2-assets") / ref["path"], ref)

fit = read(root / "results/search/model.json")["fit"]
model = Readout(pinned(fit["weights"]))
waves = read(root / "results/diagnostics/stages.json.gz")
states = {}
for batch, wave in waves.items():
    for case, item in enumerate(wave["plan_detail"]["cases"]):
        if item["case"][2] in fit["seeds"]:
            continue
        record = pinned(item["ref"])
        assert record["verified"]
        by_step = {t["step"]:t["ov_pre"] for t in record["world"]["rows"]}
        for q in wave["groups"]:
            if q["case"] == case:
                s = by_step[q["step"]]
                assert (s["floor"],s["max"]) == (q["floor"],q["max"])
                states[batch,case,q["floor"]] = dict(s,hp=s["max"])

rows = []
for t in segments(waves):
    if t["seed"] in fit["seeds"]:
        continue
    a,b = model.predict([states[t["batch"],t["case"],t[k]] for k in ("begin","end")],t["enemy"])
    rows.append((t["seed"], t["batch"], t["case"], t["begin"], t["enemy"], t["delta"], b-a))
print(len(rows), len({x[0] for x in rows}), sum(x[-2]*x[-1]>0 for x in rows),
      sum(x[-2]>0 for x in rows), sum(abs(x[-1])>=.2 for x in rows))
for sign in (1,-1):
    r = [x for x in rows if sign*x[-2]>=.2]
    print(len(r), sum(x[-2]*x[-1]>0 for x in r))
    for x in r:
        print(*x[:-1], round(x[-1],4))
```
