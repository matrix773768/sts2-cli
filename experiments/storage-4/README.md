# STORAGE-4 只读核验与交接

本地交易在项目根的 `storage-4`。同级的 `storage-1`、`storage-2`、`storage-3`、`sts2-assets` 和实验代码保持原位。仅有 Git 轻量交付无法代替本地证据。

## 查询和恢复

在 `sts2-rep` 下使用 Python 3.10 或更高版本，保留默认断言。脚本只读，默认不启动实验，不导入处置器。

```powershell
python -B -X utf8 experiments/storage-4/verify.py
python -B -X utf8 experiments/storage-4/verify.py --full
```

第一条以小回执为锚，核对交付摘要、原计划、逐批意向、回执、两种变动、实删与净额。第二条还会核对封存文件、替代物、相关见证及已删原名是否仍缺席，可能需要数分钟。它们不会重扫全库，也不会把封存时的冷读结论更新成新的全量验真。

查单条时，在 `receipt.json` 的 examples 中取一个 name 和 sha256，传给 `--lookup` 与 `--sha256`。原路径区分大小写，相对于项目根，使用正斜杠。可选 `--payload` 输出保留下来的行，可能较大。也可在本目录直接调用 Python 接口。

```python
from verify import lookup, read, HERE
example = read(HERE / 'receipt.json')['examples']['por']
record = lookup(example['name'], example['sha256'], payload=True)
world = record['payload'][0]['world']
assert len(world['tape']) == world['steps']
```

- 原实删行见 `paid.gz`。值依次为原身份记录、阶段、批号、批内行号。身份记录含规范名、卷、物理 ID、链接数、逻辑和分配量、属性、秒级修改时间、原始修改及创建时间、流检查结果、SHA-256。凭阶段与批号查 `00000-intent.gz` 和 `00000-receipt.gz` 等。所有行号从 0 开始。未出现在已完成列表的意向不作实删。
- RP9、RP12 从 `storage-2/labels-tables` 读取原标签轻表。payload 是含 cfg 和 records 的对象，可交给原 `evidence.iterate(payload, "labels")` 解释实际记录。核对每个样本原票据的键、动作数、标签与终局。
- POR-1 从 `storage-4/por-tables` 取每个实际尝试，含资源、菜单、动作带、结算、real 决策摘要和 root。按原臂、种子、票据及配对表关联。保留字段里的历史 FULL 表明原采样状态。轻表本身只承诺已核的保留字段。
- OUTER-RL-0 从 `storage-4/slim` 取世界和原有奖励等字段。OUTER-PERF-1 按 retained 精确定位仍在原位的实际世界。对照票据按 ticket 读。旧重证明路径不会自动重定向。
- 中间模型查询返回训练记录、指标和保留端点。Cargo 查询返回编译指纹、依赖清单及保留程序。已经永久删除的原始权重、优化器、扩展搜索树和逐字节封包无法从本交易复原。若另有合法外部备份，只能先在独立位置按原摘要核实，不能重写历史封印。
- `compressed.gz` 记录 NTFS 处理前后身份、分区、批次、行和类别。现有读者直接读原路径。不要把 NTFS 物理压缩后读出的字节再解一层压缩。
- `scope.json` 固定任务与排除。`begin.json`、`end.json` 引用各自目录下的 gzip JSON Lines 分片。元数据行中的空链接数、空摘要及 metadata 流状态表示没有单项实核。历史摘要仅在相应原清单或映射中。按卷号与文件 ID 去重，不可把同路径或相同时间当作内容一致。
- `closed.json` 封存证据目录，`reconciled.json` 为独立差分。原扫描、NTFS 处理、提取、对账、封存程序及版本在本机交易内保留。处置授权已结清。不得重播旧脚本、手工删除账目或在旧交易下续写。未来出现缺件先用只读核验定位，不得自动补写或再次核销。

## 从 COMBAT-KERNEL-1 起的日常收尾

沿用 [资产管理说明](../../docs/research-asset-management.md) 和 [现有清单程序](../../tools/research_assets.py)。每轮只登记新增或改动的分片，记录生成版本、时间、索引位置、用途、实际读者、保留等级、再生条件、替代物及允许退役的条件。复用已有验真结果，另记退役映射，不回写旧清单。索引不符、越界、缺失或专项全审时再扩大核查。

收尾报告写清新增、释放、净增长及最大占用。正式和回退依赖、停靠断点、有效经验、固定面板与来源、关键模型、未决事故、里程碑及代表案例长期保护。普通续训点按现有轮换规则执行，轮换前验证替代点恢复能力。

只处理当轮已授权、无依赖的临时产物。有独立价值或权限不明的资料只列候选。本次历史深度精简授权不自动延续。
