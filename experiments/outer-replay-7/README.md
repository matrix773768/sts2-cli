# OUTER-REPLAY-7 ｜ 已封存的跨幕单战语料与评价器

[长期设计](../../docs/outer-replay-7-design.md) · [任务书](../../docs/outer-replay-7-contract.md) · [实现](../../docs/outer-replay-7-architecture.md) · [结论与例外](../../docs/outer-replay-7-results.md)

主表在 [stats.csv](results/stats.csv)，取 `group=confirm, scope=all, a=progress, b=resource`。相对原跑局实际选牌的事后对照见 [controls.csv](results/controls.csv)。两项的基线和用途不同。所有留出已读出，后续拟合须另取未见世界验证。正式配置没有变化。

## 只读复核

在仓库根目录使用本项目 Python 3.10 环境，依赖 NumPy、PyTorch、orjson 和仓库内的 BuildValue 实现。无需 GPU。请保持断言开启。命令不启动战斗，不写模型或标签。

```powershell
python -B experiments/outer-replay-7/verify7.py
python -B experiments/outer-replay-7/dataset7.py
python -B experiments/outer-replay-7/verify7.py --planner --deep
```

- 默认复核仓库清单、世界分区、冷重载四臂的全部选择、开发选点、训练索引、每动作与键、缺失掩码、汇总及配对表、资源对照和搜索兑现。加 `--model` 可只做模型与分区部分。
- `dataset7.py` 从压缩语料恢复拟合和开发张量，核对全部批次索引及四臂开发损失，检查同一编码只保存一次。训练域与开发域各自有独立索引，`groups` 用于来源等权抽样，世界号不进网络。
- `--planner` 重新走一遍只读搜索，逐世界比对首选、条件均值、供体、滚动选择和动作序列。`--deep` 另需与仓库相邻的 `../sts2-assets/experiment-logs/outer-replay-7/main`，核对本地封条、源码、每个文件的 SHA-256、收据与压缩数据行、逐动作的有序构筑索引。两个开关可以分别使用。原始原生证明已在生产后用 `rp_audit7.py` 等完整读回，深核对校验其固定字节，未再次打战斗。
- `rp_*.py` 和 `domain7.py` 是当时 Windows 受管流程的实现记录。时间、基点、供电、磁盘和关闭检查保留，不要直接重启。`--pre` 仅供历史封存前使用，省去最后的清单校验。

## 重用接口

进入 `experiments/outer-replay-7` 后，可在项目 Python 内运行以下代码。模型输入只用传入切片的公开字段，调用方选择敌人，完整的 `u` 不能直接当作特征。`evaluate` 接受同一构筑的多个查询。公共部署应按已知遭遇分布先汇总同一动作，再在动作间比较。

```python
from inference7 import ROOT, load_table, evaluator, assemble
from dataset7 import dataset, batches

model = evaluator("progress")
catalog = load_table(ROOT / "problems.json.gz")
u = next(x for x in catalog.values() if x["role"] == "train" and x["kind"] == "one")
enemies = [k for k, v in model.atlas.items() if v["region"] == u["region"]]
for i in range(4):
    state = assemble(u, [i])
    print(i, model.evaluate(state, {"hp": state["max"]}, enemies))

pack, ix, truth, groups = dataset("train")
index = batches(groups)[0]
features = pack.get(ix[index])
targets = truth[index]
```

返回的 `death` 是死亡概率，`mean` 是无条件净战损，`std` 是战损标准差，`progress` 只在已定义的敌人上有值，`support` 为训练观测数。以上接口仅对应移除主动药水的协议。`plain` 的第四头未监督，不可解读。`truth` 列依次为死亡、战前 HP、终局 HP、进度、进度有效标记。进度占位零必须配合掩码。新拟合请在独立目录保存，不能复用此处选点或把确认折回填。

## 文件与连接方式

以下相对路径均在 [results](results/) 下。`*.json.gz` 是 gzip 压缩的 UTF-8 JSON。CSV 中的数组和对象使用 JSON 字符串，空值代表未定义。引擎键为无符号 64 位数的十进制字符串，不能用双精度中转。时间字段带北京时间偏移或为 Unix 秒。

| 文件 | 内容 |
|---|---|
| `partition.json.gz`、`origins.json.gz`、`sources.csv` | 初始与扩展种子身份、先验分配、自然跑局、H 谱系、菜单候选与排除原因。`sources` 不含四个新工程来源，包含历史训练和开发 |
| `frozen.json.gz`、`entrance.json.gz`、`registry.csv` | 训练设置、优先级、角色、名额、策略、二进制、入口对照、编队、进度掩码。`legacy` 指旧入口有可比结果 |
| `problems.json.gz` | 用 `id` 连接，含 `start` 的永久牌实例和资源、历史前缀、`menus` 合法选择、投影 `options.stored`、菜单资格数、`ref` 及预验收指纹。`history` 为真实动作，禁止作为特征 |
| `observations.json.gz`、`ordered.json.gz` | 分组块含 `t` 和按 `a,k` 排序的 `rows`。`t.moves[a]` 为完整动作序列，0 到 2 对应三张牌，3 跳过，空序列为快照。`n` 是每动作键数。`prob` 是该敌人的条件抽取概率。`t` 经 orjson 排序键编码后 SHA-256 得到索引，`ordered` 给出每个有序终点、配置和两个文件的指纹 |
| `audit.json.gz`、`coverage.csv`、`workload.csv` | 独立全量复核、核验动作及内部条件计数、来源和构筑覆盖。`prefix`、`actions`、`play`、`verify` 为各块总量，后两项单位 CPU 秒。不同组可能共用构筑和世界，不能把分组数相加去重 |
| `incomplete.json.gz`、`exceptions.json.gz`、`cap_increase.json.gz`、`duplicates.json.gz` | 技术缺失、重试、终局超过初始上限的原生证明、跨域重合与敏感性排除项 |
| `training.json.gz`、`tests.json.gz`、`curve.csv`、`models.npz` | 训练元数据、边界与缓存测试、逐检查点损失、以 `arm/参数名` 为键的数值数组。按 `allow_pickle=False` 读取。迁移只发生于单独一臂的初值 |
| `lock.json.gz` | 实测前冻结的 610 个问题及四臂全候选预测。原始六列为死亡率、无条件均值、标准差、进度、存活条件均值和条件二阶矩。进度另查掩码。平分按原顺序 |
| `choices.csv`、`paired.csv`、`stats.csv` | 模型选中项、原始同根差、世界区间。`gain/delta` 是 B 减 A 的 HP 损失，`death_pp/death_delta` 是 A 减 B 的死亡百分点。`unique` 排除跨折同牌组、遗物计数、Fairy 重合，`resource_overlap` 另计上限、槽数、金币和幕，`intact_root` 去掉有未决项的根 |
| `errors.csv`、`calibration.csv`、`reliability.csv`、`hp_change.csv` | 全候选校准、噪声、折间方向、半血对照。死亡十分位，标准差按 5 HP 分箱，末箱 ≥30。`cross_loss` 由互斥两半交叉选择。`hp_adapt` 用满血选择和半血选择在同一半血标签上比较 |
| `controls.csv`、`control_pairs.csv`、`enemy_change.csv` | 补充对照，包括同分牌均值、原选择、均匀随机、固定跳过，以及同菜单遇到两种假想敌人的选择差异。没有用于挑模型 |
| `inheritance.json.gz`、`hp_control.csv`、`queen.csv`、`queen_pairs.csv` | 模板 HP 单战、连战与仅补 HP。`prior` 是第二次移动前生命，`hp` 与 `opened_full` 是开场后生命。阶段死亡数组从第一阶段开始，`stage` 自 0 计，3 为末战获胜 |
| `wuppy.json.gz`、`wuppy.csv`、`wuppy_pairs.csv` | 同一批首战胜者的额外资源干预。按 `case,k` 与 Queen 对照连接，四臂不增加独立来源 |
| `chance.json.gz`、`search.csv`、`search_pairs.csv` | 五菜单供体、真实问题与叶子实测、完整决策记录、根选择和滚动执行。`calls` 按候选评分计，`leaves` 是最后一层实际评分数，`common` 成本只记根，`rolling` 记五次总和 |
| `jobs.csv`、`cost.json`、`cost_by_group.csv`、`manifest.json` | 含失败的受管任务、采样和资源账、分组耗时和 SHA-256。`scheduled` 是最终成功批次的净新增量，`confirm` 只记录断点后 1,472 场，不能用其墙钟除全部 8,384 场 |

每行的 `start/opened/end/net` 分别为条件设置、开场后、结算和净战损。`pots/tail` 保留战后药水与复活遗物。完整的战前、开场、战后、搜索报价、原生动作及条件证明在本机资产。`ordered` 的 `location` 相对资产根，追加 `.gz` 或 `.receipt` 分别定位载荷和回执。训练与开发不读取未测组合。`probe` 只分层，`confirm2` 只估计噪声。P1 与 P2 单列，P2 的原生实测块在 `chance.json.gz`。

## 实现索引

- `rp_origins7.py`、`rp_late7.py`、`rp_register7.py`、`rp_schedule7.py` 登记来源、分层、剂量和停止规则。`rp_build7.py`、`rp_query7.py`、`rp_pilot7.py` 处理原生协议和入口校验。
- `rp_batch7.py`、`rp_audit7.py`、`rp_evidence7.py`、`rp_cap7.py`、`rp_export7.py` 分离生产、复核和导出。`coverage7.py` 只从已导出数据生成有序指纹。
- `risk7.py`、`rp_units7.py`、`rp_train7.py`、`rp_choice7.py`、`inference7.py`、`dataset7.py` 实现模型、抽样、训练、冻结、推理及重新载入。`metrics7.py`、`controls7.py`、`verify7.py` 为只读统计路径提供计算函数。
- `rp_carrybuild7.py`、`rp_rearm7.py`、`rp_carry7.py`、`rp_inherit7.py`、`rp_petbuild7.py`、`rp_pet7.py` 负责两战继承和资源对照。`chance7.py` 和 `rp_future7.py` 负责未知菜单。`domain7.py`、`rp_capacity7.py`、`rp_seal7.py` 给出历史运行边界。
