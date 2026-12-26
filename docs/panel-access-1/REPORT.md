# PANEL-ACCESS-1 固定面板开发登记 v2

2026-12-26，基点 `research/m1-rep-9d2a@4c14667697fd`。第一幕 Weak 和 Normal 各 4,096 个入口，合计 **8,192 个入口、2,401 个原开局**，仅供数学求解器开发。相对 OPTIMAL-5 的 109 个入口、38 个供体，新增 8,083 个入口、2,363 个供体。只登记元数据，未恢复战斗、读取保护战果、训练或试跑。原有机制覆盖和战斗结论不变。

## 旧预占的影响

按原开局 world_key 归组。直列是该名单在本范围直接列出的入口。Weak 与 Normal 计入同供体其它入口。

|原用途|供体|直列|Weak|Normal|整组入口|
|---|---:|---:|---:|---:|---:|
|DEEP-LETHAL-1 eligible|879|2,830|1,361|1,469|2,830|
|DEEP-LETHAL-1 whole|1,484|2,048|2,688|2,565|5,253|
|OPTIMAL-5 开发|25|66|30|36|66|
|OPTIMAL-5 已揭晓迁移|13|43|17|26|43|
|额外保护|0|0|0|0|0|

前四行供体和入口两两无交集，与额外保护、原始 do_not_open 的交集均为零。whole 连带排除了 3,205 条同开局入口。每种房型各有 deep1 128 条和 od1-fresh 3,968 条，原始角色为 prior_development 的供体 145 个，fixed_development 的供体 2,256 个。DEEP-LETHAL-1 原开发组另与原可读范围重合 28 个供体、86 条入口，已包含在表内。

## 保护与复核

- 按 [开发封存说明](../../experiments/combat-deep-lethal-1/README.md) 和本机 run01 核对。仅有 prelock.json，dev-closed.json 记载 acceptance 为 paused，未见正式 lock.json 或后续运行。全池 eligible 为 13,242 行、3,493 个供体，whole 为 8,192 行、2,527 个供体。仅在本视图停用这两份暂停候选的整池预占。保留旧筛选、预锁与屏选记录，不读取屏选战果。
- 核对本地后续登记与提交。KERNEL-1、KERNEL-2 均已关账，KERNEL-2 的 S 档已结束。OPTIMAL-1 至 5 的受控实验均已关账，OPTIMAL-4 固定面板调查和 OPTIMAL-5 迁移已报告。未发现另有在用的盲测占用，显式登记空保护表。该判断截至[回执](receipt.json)时间。新实验启用前核对新增保护，身份或用途不明时整簇停用。新增保护另开版本并重审，不覆盖本版。
- 任务包校验后，先运行无参索引检查，再以 `--retire-dl1-pools` 和显式 `--extra-holds` 写独立 run01，两步退出码均为 0。[独立读者](../../experiments/panel-access-1/access.py) 不导入生成器，不依赖候选 CSV。以 b2 的 32,768 行完整索引、map.gz、原始角色与 DEEP-1 roster 复算，逐项核对三组原始记录、OPTIMAL-5 split 和 COVERAGE 的身份列、v2 全表与汇总。36,440 个角色记录的 seed、master、low32 无别名冲突，4,864 个 do_not_open 全部拒绝。4 项测试通过，覆盖错键、同供体越界、角色异常、别名冲突、保护表变化与摘要不符。
- **全部 2,401 个供体均不得进入新独立验收**，包括同一开局的其它战斗及别名。重启 DEEP-LETHAL 时，专项和整战两组均须从未用供体重新抽取、相互隔离并另行锁定，不沿用旧候选或已揭晓的 43 条迁移。继续核对 [DEEP-1 排除表](../combat-deep-1/deep-exclude.gz)、上游实际占用、保留后缀和其它历史使用。排除表有 781 个 master 与本视图重合，仍禁止用于独立验收。第二幕、精英、Boss 不获本次开发授权。

## 后续引用

从 sts2-rep 根运行，Python 3.10+。首条命令独立复算并输出计数与摘要。逐条检查时传入原始字符串，失败或缺件即停止。

~~~powershell
python -B -X utf8 experiments/panel-access-1/access.py
python -B -X utf8 experiments/panel-access-1/access.py --check "$entry" "$world_key"
python -B -X utf8 experiments/panel-access-1/test_access.py -v
~~~

批量读取时将 `experiments/panel-access-1` 加入研究脚本的模块路径，使用下列接口。每次启动先验证完整视图，再对来自 b2 的每条请求核对双键。仅允许明确的 DEV_ONLY，禁止以候选表、旧角色、序号、单个供体或浮点转换后的键替代。

~~~python
from access import load_dev, require_dev

dev = load_dev()
for row in requested_b2_rows:
    require_dev(dev, row["entry_key"], row["world_key"])
~~~

外置根为 `../sts2-assets/experiment-logs/panel-access-1/`。后续实验冻结 [receipt.json](receipt.json) 中的依赖，特别是下列三项 SHA-256。复核只读，勿重跑父版 initial.py。正式策略及训练库冻结，BV9 停靠，XL 暂停，无推送或晋级。收尾盘余约 98.8 GB，高于 70 GB 保留线。

|文件|SHA-256|
|---|---|
|run01/roles-v2.csv|76717c9690fc5a73d27140390c7db0e1a79f149f92c445602f9a9bb7d5bd9f23|
|holds-v2.txt|e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855|
|run01/summary.json|8a0e0dfb0baf2ca9a0ab13c0f56ac9387341b09e72101c0238fd1630a68e623b|
