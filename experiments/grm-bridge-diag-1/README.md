# GRM-BRIDGE-DIAG-1

研究结论和边界见[中文报告](../../docs/grm-bridge-diag-1/REPORT.md)和[方法](../../docs/grm-bridge-diag-1/METHOD.md)。可移植轻量包同时包含 docs 和 experiments 的相对路径。git 只提交轻量证据与代码。原生资产、所有权重和全部动作带留在外置目录。

## 只读复核

可在仓库或解压轻量包的根目录运行。第一项用标准库与 NumPy，校验归档、世界名单、同键四动作净损矩阵、固定选择、两项世界配对区间及两种成长差分。它直接读取便携证据，独立于训练和计分实现。另两项是交接包原始测试。

```powershell
python -B -X utf8 experiments/grm-bridge-diag-1/dverify.py
python -B -X utf8 docs/grm-bridge-diag-1/handoff/reference/audit.py
python -B -X utf8 docs/grm-bridge-diag-1/handoff/reference/human.py
```

同级存在原始 `sts2-assets` 的本机从仓库执行第一条时可以再加 `--assets`，独立流式核对外置文件清单。要再次审计父版，可执行 `python -B -X utf8 experiments/grm-bridge-1/brverify.py --assets`。本轮的 `drawcheck` 已直接从独立第二读者终值、入口 HP 和事前预测复算。`tables/recount.csv` 记录其结果。`dverify` 另从压缩逐键证据复算，没有调用生成端的归约函数。

## 运行依赖和只读恢复

本轮基点 `5dd9ecc4`。已封存目录 `sts2-assets/experiment-logs/grm-bridge-diag-1/run01` 与父 `grm-bridge-1/run01` 都保留为只读。脚本以本机目录布局、父版轻量代码、带 NumPy 和 orjson 的 Python 3.10、配对 CUDA 环境及原有 Rust 离线依赖为基础。环境版本和计时见 cost.json。源代码下 db 的归档模式拒绝生产写入。不要向已关闭的 run01 重发作业。

- 控制器 `db` 定义路径、原子落盘、分区随机种子、作业锁和资源检查。`jobs.jsonl` 记录实际指令、开始与退出。`dparent`、`dold`、`dpilot`、`dphysical` 分别复核历史证据、投影与标签、工程回放、原生调用与独立回放。`dbuild` 只在本轮外置目录编译附加接口。`dlocal`、`strength.rs` 和 `dmore` 用于局部事件和重复测量。
- `dfolds` 在原批序上运行父评分并逐折扰动，`drecover` 用父版原始归约次序保留并列次序。`dgroup0`、`dchoose0` 是初版数值问题留档。正式的修订由 `dsafe`、`dgroup` 和 `dchoose` 实现。`guard/*.gz` 包含程序、筛选及排名，`guard/*.npz` 各步按剩余候选原序存条件收益矩阵。`auto.gz` 和 `auto.json` 绑定最终 ID 与语法树。`dtrace`、`dextra` 执行事后对照。
- `dnet` 的内部早停、原数据重训与 `dridge`、`dfeature`、`dmodel` 的新标签读出彼此分开。`dcold` 复原冷载与独立首菜单预测。每个模型由 `models.json` 指向独立权重文件。`dhuman` 是人工参照入口。`dknow` 的局部知识计划在独立域资格检查前固定。
- `dplan` 的 freeze、roster、plan、admit 和 `drun` 的 predict 按顺序记录冻结、预分配、投影、原生入口和模型输出。正式开战检查 `predictions.json` 的摘要链。每根 `tasks`、`admission`、`fights`、`proof` 分别保存输入、准入、真实动作和异进程回执。`dmeasure` 独立解析全部标签，`dscore` 与 `dkpis` 统一汇总。`dtest` 是不取真实世界的负例与分母测试。`dfig` 直接渲染数据表。`dcost`、`darchive` 负责核算和封存。

如果只需恢复读数，从 `closed.json` 核对 inventory 锚点，随后对每个引用检查路径和 SHA-256，再解压 gzip JSON 或以 allow_pickle=False 打开 NPZ。用 `allocated.json` 的位置和源种子定位，菜单索引为 0 至 351，成长索引为 0 至 127，对应总表后段。先核对 holdout、plan、admit 和 predictions 摘要，再按原索引复核完整根。失败项及未入选位置不得改填。需要重做故障复盘时在独立的新运行目录挂接已核实的输入，保持原作业身份与键，跳过已验收根。新研究不得将已开封世界重新作为独立确认。没有待自动续跑的原任务。
