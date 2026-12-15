# OUTER-REPLAY-4

[合同](../../docs/outer-replay-4-contract.md) · [架构](../../docs/outer-replay-4-architecture.md) · [结论与限制](../../docs/outer-replay-4-results.md)

研究基点 `ac00d0cb3bbfe9b22493f7ea555673fad2098944`。原生后端和正式策略冻结。旧档案识别、同菜单分支、空档案发现各自分域。模型只从 RP3 的 R 发现样本学习，任何最终筛选、确认和冷复演都不反馈到本轮搜索。

## 封存后复核

从仓库根目录运行，只读，标准库即可。保留 Python 断言，使用 `-B` 避免生成字节码。

```powershell
python -B experiments/outer-replay-4/verify_results.py
```

此命令重新计算仓内清单和代码哈希，复核资格、晋级、相同条件键派生、战斗结果、世界归属、预算内外、冷复演索引、主读出与资源核算。它不会执行原生引擎。需要检查单份物理证据时，本机索引的 `path` 相对于 `../sts2-assets`，文件长度和 SHA-256 在同一对象中。原生逐条证明、权重和大轨迹留在本机。不得对已封存工作区重启生产或就地重建。重新做实验需在新任务下更换域、授权时限和计划，不能把本次确认集改当作新确认数据。

## 文件入口

| 内容 | 入口 |
|---|---|
| 三组固定档案的资格名单、确认代表与独立计费 | [逐世界 CSV](results/fixed/worlds.csv) · [汇总](results/fixed/report.json) · [各折名单](results/fixed/rosters.json) |
| 训练、留世界折、输入与权重指纹 | [配置](results/learning/config.json) · [分折](results/learning/folds.json) · [开发对比](results/learning/report.json) · [逐行预测](results/learning/result.json.gz) |
| 定向分支 | [抽样及菜单](results/branch/anchors.json.gz) · [配对数据](results/branch/worlds.csv) · [影子模型](results/branch/directions.json.gz) |
| 原生个案 | [实际路径](results/mechanism/paths.json.gz) · [首轮手牌](results/mechanism/openings.json.gz) · [独立复测](results/mechanism/case.json) |
| 空档案 H 与 M | [冻结计划与冷复演](results/main/study.json) · [逐世界 CSV](results/main/worlds.csv) · [配对区间](results/main/report.json) |
| 凭证 | [后端](results/engineering/stage2/backend.json) · [恢复记录](results/engineering/recovery.json) · [成本明细](results/costs.json) · [工作器回收](results/resources.json) · [清单](results/manifest.json) |

`results/main/owners/` 和 `results/branch/owners/` 是每个独立档案的压缩账本，保留每次尝试、菜单回溯、谱系、可见构筑、评分及真实行动、冷验和物理证据位置。`results/chains/` 每组打包冻结名单、每折计划、逐键结果和独立证明核账。`branch` 与 `direct`、`steps` 共用刷新键做配对。`direct` 已入选的第 0 行在 `branch` 取数。`case` 使用额外键。新世界的 `main` 和附属 `endpoint` 若同时存在，共享同一条件地址，物理运行独立计费。

## 实现顺序

1. `domain4.py` 固定环境、旧封存和安全门。`rp_trial4.py` 与 `rp_catalog4.py` 完成原生先导、覆盖与遗漏抽样。
2. `rp_fit4.py` 和 `rp_vector4.py` 完成留世界与部署训练。`rp_replica4.py` 另做同敌岭回归。`rp_fixed4.py` 和 `rp_roster4.py` 实施固定档案与相同物理候选去重。
3. `rp_nodes4.py` 锁定合法历史菜单。`rp_grow4.py` 运行受限生长和新世界闭环。`rp_check4.py` 区分 B 与 C 未报价回执，`rp_resume4.py` 验证已付费前缀与恢复的原始文件，原任务异常记录保留。
4. `rp_finish4.py` 盲选并执行连战。`rp_direct4.py`、`rp_context4.py`、`rp_direction4.py` 分开测量实际首条续跑与后代、P 和 Q。`rp_hands4.py`、`rp_steps4.py`、`rp_case4.py` 分别处理抽牌、谱系和定向复验。`rp_end4.py` 为可选的端到端比较。
5. `rp_cold4.py` 与 `rp_ready4.py` 处理开局冷复演。`rp_review4.py` 及 `rp_ready4.py` 读取已完成原生证据。`rp_general4.py` 只在新世界名单锁定后分析预测误差。`rp_publish4.py`、`rp_extra4.py`、`rp_final4.py`、`rp_cost4.py` 发布并封存。各子进程及启动脚本的实际版本在 Windows Job 同目录有独立代码指纹，异常退出计入总成本。

附属端到端比较只完成资格折，筛选与确认缺失。[截止记录](results/main/endpoint.json)只列已付费部分。用户时限优先。`verify_results.py` 按这个具体封存状态进行检查。
