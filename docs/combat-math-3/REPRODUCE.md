# 最小复核

从 sts2-rep 根目录执行。轻表复算仅需 Python 3.10+ 标准库。其余步骤需要本机同级 CombatLab25、sts2-assets 与冻结父版。每条应以 0 退出。先读本轮轻表，再按需核对外置件。

~~~powershell
$m = 'experiments/combat-math-3'
$d = 'docs/combat-math-3'
$kit = '../CombatLab25/kit/COMBAT-MATH-3'
python -B -X utf8 "$m/inspect3.py"
python -B -X utf8 "$kit/math3.py" selftest
python -B -X utf8 "$kit/math3.py" history docs/combat-math-2
python -B -X utf8 "$kit/math3.py" summary "$d/PLAN.csv" "$d/RESULTS.csv"
python -B -X utf8 "$m/sealed3.py"
python -B -X utf8 tools/research_assets.py "$m/manifest.json"
~~~

轻包内含代码、配置、证据索引和表格，不含本机二进制及原生状态分片。原始目录为 sts2-assets/experiment-logs/combat-math-3/run01。封存后禁止在原处重新执行写入器。复建须在隔离副本使用基点和新输出位置，按相应父版封存路径准备 G3、q1、宽版 W、fast / big、OPTIMAL-4 k8 和本机 Rust 工具链。实际构建参数与 SHA-256 见 build 下各 meta.json。二进制用溢出检查。

## 实际顺序

各重步骤均经 run3 接入保护。脚本名后为实际参数。启动检查包括历史轻表、祖先关系、版本、依赖、入口及 STORAGE-5 审计。只使用公开观测，禁止在正式分支代码中注册。

1. start3、probe3、roots3 4、proof3 955071、proof3 954421 967891、ablate3 4。随后 roots3 16、ablate3 16、proof3 959483 976563 -986921。相同参数用已完成分片。proof 的负编号指 C 与 C+。不同报价模型分别清空缓存。
2. build3 x1、valid3、build3 x2、edge3、pilot3、budget3。冻结前出现过模块同名、分片路径分隔符、父件位置检查、开发死亡脚本及共手未命中，分别修正并保存监控。开发根按公开手牌定向，只用 MATH-2 DEV。构筑迁移的资格与限制见 COVERAGE。
3. freeze3 单独锁定。旧回避集 3,822,188 项，再排除 MATH-2 全池 203,472 个别名。十进制 950000 到 999999 按 cm3/fresh/加十进制编号的 SHA-256 排序，每个保留 27 个互异键，记录在 LOCK。仅 R 与 RB，三臂及双臂按 master 序号轮转。check3 读锁，原子写单场。未使用旧固定面板与受限供体。未训练或调用 P。
4. reader3 对全部新动作带和 6 个开发代表冷载。按原生事件逐步核价，检查初态、可见菜单、确定承诺、揭晓分支、终局、扣血和 CPU，X 另用宽版规则对照。C+ 和 G6 用 replay2.basic。无策略反向重算。results3 与 diagnosis3 出表。case3 仅作事后历史补例与击杀概率，不进入候选名单。
5. review3 重新计算资格、名单、报价与配对算术。首次比较误将添加扩展字段的报告同原工具对象整体判等，改为逐字段核对，额外字段再由 account3 独立核算。见 REVIEW、COST。追加 limit3、counter3 记录狂怒的开发反例。已有锁定代码、首轮结果与复核证据均保留。
6. archive3 单向写出外置索引、封印、轻件清单和同级 CombatLab25/COMBAT-MATH-3-results.zip。sealed3 逐文件单读核对 SHA-256、归属、总量及 ZIP 成员。复核是独立读者与重算，未引入第二套战斗规则实现或外部人工评审。
