# COMBAT-DATA-1 读库与复算

[执行合同与既往研究](../../docs/combat-td-1-data-contract.md) · [报告](../../docs/combat-td-1-data-results.md) · [两个实验库的封存指纹](results/archive.json)

仅研究。代码、轻量逐场结果和原合同随仓库提交。完整数据、原生程序、训练权重、历史引用及多层证明保存在本机相邻资产库。PowerShell 在 `sts2-rep` 仓库根执行，使用原 Python 3.10、项目 CUDA 环境和现有本机证据。保留 Python 断言。

```powershell
$e = 'experiments/combat-td-1'
$gpu = '../rep3e-build/venv/Scripts/python.exe'
python -B "$e/seal_data.py" --deep
python -B "$e/recheck.py"
& $gpu -B "$e/learn_example.py" --policy P0 --steps 1
```

第三条命令可单独启动。它核验训练投影、加载 B40、从新自然训练区每房型取 80 个 C，检查 λ=1 和真实净战损等价，执行 W40 的 MC 前向、反向与优化。默认限新开局，`--all-sources` 才合并本续策其他合格来源。`--policy P1-TD` 和 `--policy P1-MC` 指定提供真实结算的策略，两者在示例中均用 MC 损失。限 1 至 8 步，模型只在内存变化。正式训练另建独立资产和任务身份。示例不写回本轮目录。

## 数据面

- 主根 `../sts2-assets/experiment-logs/combat-data-1/night/`。唯一正式读表入口为 `catalog/release.json`，指向四个只读内存映射、枚举和全部原始片。`catalog/smoke.json` 与 `results/smoke-*` 仅为早期工程子集。`shards/<来源>/<片号>/ready.json` 是完成标记，绑定压缩公开层、索引、局部 W 缓存和证据引用。校验路径均从 `../sts2-assets` 解析。
- `act` 为 ACT2 直取，`legacy` 为原 OS1 正式路线，`routes` 和 `diverse` 为原其他局外路线，`fresh` 为新正式自然开局，`paired` 为试产自然供体，`pairtrials` 为两 P1 各自真实续战，`third-*` 为原生延伸。二幕入口来源 P0 的配对副本不重复入账。三幕按父段标识，继承父世界分区。
- `Dataset(verify=True)` 校验所有投影文件的 SHA-256。`draw(rng, n, 2, 'Boss', policy='P0', partition='train', td=True, sources=('fresh',))` 按祖先、战斗、C 三级均匀抽样。房型另有 `Elite`、`Ordinary` 和 `Special`。按房型的有效祖先不足批量时有放回。`torch_batch(ids, 'cuda')` 只提供公开实体表、实体索引、组数及独立目标。`fights` 记录研究身份和终局，`points` 中 `h-y` 是有符号净战损。不要把整个结构化记录输入模型。
- `chain(battle)` 返回一个完整战斗有序边界号。`next` 为下一边界全局号，−1 为已证终局，−2 为禁用 TD。每个批次开始计算 TD 前按战斗边界恢复局部编号。`targets.returns` 输入完整有序链、下一边界局部编号和冻结终局生命估计。不得把抽样次序当成回合次序。
- `public(r)` 返回公开局面和永久牌组。`history(r)` 只返回入口至该 C 的公开时序和稳定敌人槽。`temporal.materialize(history, act)` 保留意图、公开预览及段数、能力、历史与缺失掩码。局部卡牌项保留公开属性及重复次数，不提供跨变形永久序列号。精确基础伤害、隐藏相位、未来行动和未移植条件规则均标未知。`T_fields` 为公开原料，`T_slots` 为实例槽可用，`T_v1_species_only` 仅为旧图物种命中，`T_certified` 才是已认证的时间规则覆盖。`bootstrap` 为非终结 TD 边数。
- `conditional_mc.endpoint_pairs('P1-TD', 'train')` 返回共同菜单的公开输入与 2×8 净战损矩阵，行依次为 P0 部署和同菜单替代，列为相同条件键。原始键与证明留在 `paired/shared-C-mc.json.gz`，不进入特征。55 个训练祖先、9 个开发祖先。该表没有 TD 边，不回填旧前缀。`python -B "$e/conditional_mc.py"` 可单独核验。
- `results/inventory.csv`、`sources.csv`、`encounters.csv`、`overlap.csv`、`fresh-waves.csv` 为训练量及交集。相同祖先、构筑和公开状态可在多个房型或来源出现，跨行直接求和仅适用于互斥的战斗和标签。`quarantine.json.gz` 绑定未决、失败或不兼容来源。`verified.json` 记录物理计数、审核完整性和保留域交集。
- `natural.csv` 单列新开局、含配对来源、历史正式路线及含变体的各口径。`rp_proof.py` 只读验证事后开发诊断，按祖先重新聚类并复算 28,024 个新自然开发 C 的误差和区间。

## 原实验断点与只读复算

```powershell
python -B "$e/resume.py"
python -B "$e/recheck.py" --pairs-only
python -B "$e/rp_proof.py"
python -B "$e/recheck.py" --parents
```

- 原实验根为 `../sts2-assets/experiment-logs/combat-td-1/night/`。`resume.py` 校验旧历史索引、原训练锁、三份采样序列、20 个完整检查点及冷载选点，返回可延续的研究状态和未开域摘要。后续起点为新任务下独立工程先导、按原任务书锁定实战剂量。命令止于恢复断点，不运行游戏，不重开已封存目录。原正式检验尚未登记剂量或实施。
- `recheck.py` 从逐场证据重算三臂配对、同 C、替代路线及聚类区间，复核索引及库存。`--pairs-only` 限配对，`--parents` 额外顺序逐片复核全部父引用和轨迹，需保留相邻旧资产。`seal_data.py --deep` 对两库及仓库证据重算物理 SHA-256。上述入口均只读。
- 生产历史顺序可由 `results/jobs.csv` 和两个根的 `design`（原训练用 `training/lock.json`）、`tasks` 与 `ledger` 查证。`rp_history` 核历史，`rp_register` 审域，`rp_train` 与 `rp_cold` 训练和冷载，`rp_direct` 与 `rp_recover` 提取，`rp_assign`、`rp_sources` 与 `rp_trial` 配对，`rp_fresh`、`rp_third` 采集，`rp_audit` 按片复核，`rp_catalog`、`rp_stats`、`rp_verify`、`rp_finish` 核定最终产品。生产入口 `night.py` 绑定原时钟和关闭标记。勿在旧目录直接重放生产。
