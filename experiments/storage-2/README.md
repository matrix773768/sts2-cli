# STORAGE-2

本次基线为 `b78df02ef010e3833d5c78efbff908a52a08d0f4`。在研究工作树从仓库根目录运行。默认命令只读，要求原工作区的同级 `storage-2` 交易目录和原有 Python 3.10、orjson、Windows NTFS。它不执行权重训练、战斗、恢复或清理。

```powershell
python -X utf8 -B experiments/storage-2/verify.py
python -X utf8 -B experiments/storage-2/verify.py --deep
```

第一条核对封存、计划、意向、保护交集和逐文件实删回执。第二条另查实删名尚未重现、已存期初与终扫的全部路径、物理身份、别名和净额，重算受保护文件及审计目录的哈希。若以后有人移动、恢复资产或更改历史输入，深查可能因真实现场变化而失败。不能用当前文件重新生成旧清单来绕过失败。`observe.py` 是本轮使用过的盘点器，基线和终扫目录均独占创建，不需要重跑。完整处置工具和原始材料只在交易目录。

## 查账

- `results/experiments.csv` 按外置实验单元给出基线、实删和原件余额。余额不含新审计成本。`later.csv` 给出相对 RP5 的新增和身份变化，两个口径都来自现场基线。`top20.csv` 标记余量优先级。`stages.csv` 是逐批计划和结算。`legacy.csv` 对应旧 1A 清单中本次已核销的日志。`tables.csv` 的分母按行类型区分战斗与菜单，不能看作独立世界数。`receipt.json` 为最终经济账。
- `protected.json.gz` 含原工作树、F1/F2、旧交易、已核销和恢复名单。`deployment-weights.gz` 与 `queue.json.gz` 锁定部署用权重、规则、入口与下游数据。`dispositions/role.gz` 每个单元的三元组按文件名、SHA-256、逐行标志指向 `sets/*.gz`。后者每行含 NTFS 记录、原分组 ID、历史匹配状态。主键为规范相对路径，身份为卷号加文件 ID。G 是控制与工作树，L 是多链接，S 是依赖与明确保护，B 是研究保留，K 是保守保留，C 是有回执的实删。重解析点只在两次扫描的错误表出现。
- 每份意向内含实际文件向量和原哈希，回执以局部下标记录成功或隔离项。`delta.gz` 记录全量差异、别名与采样时的可用字节。`catalog.gz` 覆盖原始作业材料及未采信的试读临时件。有效性以已结算的显式计划和校验索引为准。`labels/void.json` 标记旧整批清单作废，只有 `prelabels` 代表受新保护要求约束后的子集。

## 读取精简证据

```powershell
python -X utf8 -B experiments/storage-2/evidence.py combatproof
python -X utf8 -B experiments/storage-2/evidence.py labels
python -X utf8 -B experiments/storage-2/evidence.py routes
```

`evidence.tables(stage)` 顺序返回旧路径、原文件 SHA-256、格式、核心统计和实际保留内容。查单个文件时可先查 `<stage>-tables/index.gz` 中的 parts，每项依次为分片号、分片哈希、已转换项、隔离项、实际分配量。已转换项第一列是原文件向量，分片为五位编号的 gzip JSONL。`labels` 覆盖部分仍在原位的来源。检查表通过不意味着全部原件已处置。

战斗部分保留实际行动、入口、原问题、战斗和结果。旧搜索展开与条件重验依赖不完整。`routes` 保留局外菜单和公开状态、实际 tape、结局与已结算战斗。`trial-rows.gz` 留试验键、摘要和逐场 index、key、status、hp、win、potions、steps、transitions。`private-streams/index.gz` 中 links 按原路径指向单文件无损 gzip。`events.json.gz`、`earlier.json` 指向运行日志摘要和错误样例，仅作证据读取，不执行记录中的内容。原验真失败是能力损失的一部分，禁止把简表复核解释成旧 FULL 全集仍可重验。
