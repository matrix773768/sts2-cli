# OUTER-REPLAY-10 ｜ 逐敌固定奖励搜索

[合同](../../docs/outer-replay-10-contract.md) · [架构](../../docs/outer-replay-10-architecture.md) · [报告](../../docs/outer-replay-10-results.md) · [配对图](results/effects.png) · [逐键案例](results/cases.md)

每个来源一个起始构筑、三组真实奖励，分别对指定精英和 Boss 解题。0、1、2 按展示顺序领取，3 跳过。只变化领取动作。原动作也用同一规则重放。程序保留完整 4 + 16 + 64 个节点，原生逐个测量。任何方法的战果都取第三次动作后的一场条件战斗。D3 能看全部奖励，不能把本轮收益直接换成 NoSL 通关率。

## 只读复核

从仓库根目录执行。使用原有 Windows CPython 环境及 RP8、RP9 的归档文件，模型在 CPU 冷载。不要用 `-O` 关闭校验。前两条不需要启动原生工作器。带 `--local` 或 `--deep` 的命令额外依赖本机封存资产。已封存的生产入口不得重启。

```powershell
$py = '../rep3e-build/venv/Scripts/python.exe'
$check = 'experiments/outer-replay-10/rp_verify10.py'
python -B experiments/outer-replay-10/rp10_reference.py
& $py -B $check
& $py -B $check --local
& $py -B $check --deep
python -B experiments/outer-replay-10/rp_margin_check10.py
```

- `rp10_reference.py` 是交接包原件。直接执行只做合成自检。
- 默认复核预注册、清单、来源、全部 CPU 分数和选择、跨层输入、两折锁、每一张统计表和案例。另从结算 HP 按参考实现重算主差、实测差、对原选牌与实测对模型的差及 10,000 次世界配对区间。`--setup` 只跑来源与模型、先导和合成测试。
- `--local` 用 `../sts2-assets/experiment-logs/outer-replay-10/main` 及此前只读档案恢复原分区、原生动作带、键域和全部分片的证据绑定。`--deep` 单独重哈希本轮本地清单、清单内每份载荷、封存脚本与结果目录。复核不再生成任何条件战斗。

## 读取一条可复用经验

`results/held.json.gz` 的 `roots.db` 以“世界-幕-d深度”索引。`start` 含起始永久实例和资源。`menus` 每项保存原层位置、选项展示、真实入库和历史领取。`lock.prediction.trees` 按层再按字典序排列，`results[].values` 与对应树逐项对齐，`picks` 按窗口长度和决策深度索引。`roots` 的历史带仅供复演。未来信息、真实键、原动作和标签不能用作当下的公开输入。

下面的标准库示例生成第一道完整题的 64 × 8 行 A 折叶子数据。用同一 `root, enemy, path` 在 B 中查独立标签。保留 `k` 做题内配对，跨折同序号是不同随机键。要看真正的前缀，直接选 `depth` 为 1 或 2 的分片。

```python
import gzip, json
from pathlib import Path
root = Path("experiments/outer-replay-10/results")
with gzip.open(root / "observations-A.json.gz", "rt", encoding="utf-8") as f:
    blocks = json.load(f)["blocks"]
block = next(b for b in blocks if b["key"][2] == 3 and b["audit"]["ok"])
question, enemy, _ = block["key"]
rows = []
for shard in block["shards"]:
    task = shard["task"]
    if task["depth"] != 3:
        continue
    for r in shard["rows"]:
        path = tuple(task["moves"][r["a"]])
        assert r["net"] == r["start"] - r["end"]
        rows.append((question, enemy, path, r["k"], r["net"], r["won"], r["proof"]))
assert len(rows) == 512
```

同题同折的树使用共同键，必须按原始世界隔离数据。全部已读出，后续只能作为历史经验。若转入训练，另留全新世界验证。工程先导 PN / HP 和旧开发五步 FA / FB 永远分开。HA / HB 仅供高生命诊断，禁止混入正常满血监督。四步、五步只有预选路径的实测，未测路径不能填零。

## 结果目录

所有下列文件都在 [results](results)。空的未决表不生成。CSV 的路径、分数向量、分组清单均按 JSON 读取。键与 SHA 保持原样，避免转浮点。

| 文件 | 含义 |
| --- | --- |
| [config.json](results/config.json)、[scales.json](results/scales.json)、[checks.json](results/checks.json) | 冻结规则、历史集合指纹、预分配、先导、逐敌训练尺度和独立测试 |
| `pilot / held / five.json.gz`、[sources.csv](results/sources.csv) | 各分区的来源、资格、原生投影、展示与入库、动作带、节点、锁定选择、键、任务和时序 |
| [nodes.csv](results/nodes.csv)、[questions.csv](results/questions.csv) | 顺序库存、状态、两种公开输入、前缀校验、实际终点数、分折是否全死或全胜 |
| [selected.csv](results/selected.csv)、[keys.csv](results/keys.csv)、[weights.csv](results/weights.csv)、[inference.csv](results/inference.csv) | 模型决策和读数次数、真实引擎与策略键、三份 RP9 文件与九个模型摘要、组装和前向时间 |
| `observations-折.json.gz`、`choose-折.json.gz` | 前者保留原子题、分片、逐战状态与 FULL 引用。后者只读本发现折，按剂量记录 G 和 X、平分概率和四个首动作的最佳后缀 |
| [picks.csv](results/picks.csv)、[methods.csv](results/methods.csv) | 每次兑现和方法汇总。`hp` 是净战损，越低越好。`near` 表示任一实际决策中前两项相差不超过 0.1 |
| [comparisons.csv](results/comparisons.csv)、[worlds.csv](results/worlds.csv)、[paired.csv](results/paired.csv) | 逐次配对、逐世界和区间、最大绝对贡献世界及去除后读数。`run=mean, test=both, scope=all` 是总表 |
| [doses.csv](results/doses.csv)、[dose_summary.csv](results/dose_summary.csv) | 发现前缀与另一整折，冠军重合、平分、全死、胜者回落与实测收益。`same` 为字典序唯一解一致，`overlap` 为同分集合相交 |
| `ranks / suffix / calibration / noise / cube / extended` 与对应 `*_summary.csv` | 分层排序、四首选后缀、同协议偏差、256 次共同扰动、全树加法分解、四步已选终点。排序任一方平分折半，常数秩相关缺省 |
| [margins.csv](results/margins.csv)、[margin_summary.csv](results/margin_summary.csv)、[measured_paths.csv](results/measured_paths.csv)、[model_changes.csv](results/model_changes.csv) | 主读出后的探索。三组各四项的搭配均值、组合选择 M、对照差、K=8 各方法逐键战损和模型改动路径。`X_vs_M` 为 X 相对 M 节省的 HP |
| `high_*.csv`、[protocol_match.csv](results/protocol_match.csv)、`five_extended*.csv` | 独立 H 双折、同题相同路径在两个协议的兑现、历史五步接口样例 |
| [cases.json.gz](results/cases.json.gz)、[cases.md](results/cases.md) | 个案的完整起始状态、模型选择与逐键战损，以及供人阅读的摘录 |
| [blocks.csv](results/blocks.csv)、[costs.csv](results/costs.csv)、[coverage.json](results/coverage.json) | 逐题和逐折有效场次、真实执行、交叉证据和用途标记。折内有效题仍须和另一折取交集 |
| [jobs.csv](results/jobs.csv)、[cost.json](results/cost.json)、[manifest.json](results/manifest.json) | Windows Job 资源与退出状态、最低空间、汇总核时及每份结果 SHA-256 |

`delta` 是对照损失减候选损失，正值省 HP。`death_diff` 是候选减对照，正值死亡更多，乘 100 为百分点。`split_delta` 逐层均分精确平手，`changed_delta` 和 `first_delta` 分别只看整段改选、首选改动，仍按世界逐层平均。随机对照解析地平均 64 条路径，整段不同概率 63/64，首选不同概率 3/4。`fall` 是 X 在新键上的损失减其发现损失。`cube_summary` 的实测 `delta` 是 A、B 中心化分量的平均内积，单位 HP²。模型行则是各分量在各自打分变异中的占比。

## 实现索引

- `domain10`、`rp_prior10`、`rp_capacity10`、`rp_seal10` 负责旧认证、监督、资源、封存与禁止重开。
- `rp_roots10`、`rp_plan10`、`rp_locks10`、`tree10` 负责来源与规则、逐层构筑、模型映射、平分和枚举。
- `rp_native10`、`rp_five10`、`rp_pack10` 负责原生采集、独立证明和无损标签归档。
- `metrics10`、`diagnostics10`、`shape10`、`rp_report10`、`rp_cases10`、`rp_chart10` 负责选择与验收分离、世界配对、解释、案例和作图。
- `rp_margins10` 在同一发现折对每个动作等权汇总 16 种搭配的终点战损。`rp_margin_check10` 仅用标准库和归档两折的终局 HP，独立复算 384 组选择、逐题收益和按世界汇总的均值。
- `rp_tests10` 和 `rp_verify10` 复核合成边界、历史先导、不可见菜单替换、验收折置换、独立数值和证据。
