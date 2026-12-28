# 冷载与复算

在 `sts2-rep` 根目录用 PowerShell 和本机 Python 3.10。默认研究槽为同级 `sts2-assets/experiment-logs/combat-tree-5/run01`。仓库只收轻量研究代码、文档、表和摘要。工作区根的 `COMBAT-TREE-5-results.zip` 带本次轨迹、冻结键、样例、统计输入、复核记录、失败收据和逐文件清单。历史模型、现役引擎、受保护入口、宿主机进程日志和编译二进制不复制进包，完整复演仍依赖本机只读资产。封存记录 `closed.json` 在外置运行槽，登记结果包摘要，避免自引用。

## 只读验证

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
$u = 'experiments/combat-tree-5'
$n = 'docs/combat-tree-5'
$r = '../sts2-assets/experiment-logs/combat-tree-5/run01'
python -B "$u/seal5.py" verify
python -B "$u/show5.py"
python -B "$r/kit/test5.py"
foreach ($g in 'E','S','Y') {
    python -B "$r/kit/room5.py" "$n/keys$g.csv" "$r/arithmetic/$g.csv"
}
```

show5 对两个完整输入重启冻结服务，比较出牌、计费、上下界、执行键回放和条件应对，并对 12 场旧程序复查零预算。demo/reveal.gz 的 r、k 是初始输入与执行条件，v 是在线输出，plans 为单独冷求的完整见证，paths 为两条条件历史。demo/cut.gz 保留同样的初始信息、未决点和后续重试。无须加载迁移组离线答案即可出牌。

## 在另一个研究槽再生产

重新生产应在研究基点 `16b3b5ed427f7bf07059f71b8074cefa59dd96f0` 的独立本地副本放入本轮实验源码，使用新 TREE5_RUN。保留原 TREE-4、TREE-3、NNUE-5、TREE-2、SOLVE-8、G3、P 和本地 Rust 工具链的依赖布局。禁止重跑历史初始化。计时校准依赖机器，若最接近的纯树预算变化，define 的 78 断言会挡住沿用本次预锁结论。不要用不同门槛的运行替代主记录。

```powershell
$env:TREE5_RUN = 'separate-research-slot'
python -B "$u/site5.py" "$env:USERPROFILE/Downloads/COMBAT-TREE-5.zip"
python -B "$u/job5.py" reference
python -B "$u/job5.py" make5 proto
python -B "$u/job5.py" play5
python -B "$u/job5.py" depth5
python -B "$u/job5.py" calibrate
python -B "$u/job5.py" witness5
python -B "$u/job5.py" series5 define live offline
python -B "$u/job5.py" real5 live
python -B "$u/job5.py" real5 full
python -B "$u/job5.py" cold5 slow cold
python -B "$u/job5.py" stats5 outcomes physical
python -B "$u/job5.py" price5 small
python -B "$u/job5.py" focused5 plan check
python -B "$u/job5.py" finish5
python -B "$u/job5.py" focused5 combine
python -B "$u/job5.py" attest5 compare adversary
python -B "$u/job5.py" meter5
python -B "$u/job5.py" recheck5 compare deep
python -B "$u/job5.py" show5
```

预锁后不改程序、证据输入、额度或样本。job5 使用本地 Windows 作业对象并记录活动进程、内存峰值、盘余、退出码与实际墙钟。原始记录只写一次，seal5 的创建功能仅用于本次正式槽。新槽的统计表写到其 tables 子目录。

## 记录与接口

- `math/{pos}.gz` 逐场。E、J51、J173 为三条冻结链，B/X 为原树与严格接管，E-Y 走提前规则，E-78 是小组纯树。B 数组依次为实付、胜利指示、最终状态校验码、药耗。T 每行依次为序号、小端动作字、长度、实付、控制源、触发位、纳秒、回合、原赢家下标、候选数、见证宽度、换回合、抽牌、分叉、前态码、动作终点码、揭晓后码、动作终点击杀。控制源 0 原树，1 接管，2 延续，3 缺键交还。掩码 1/2/4 分别代表单敌、成本和自由决策。
- J 为请求完结，含段号、次数、原因、L、U、首动作证明、最坏实付、当前与累计节点、采用档、纳秒。原因 0 成功，1 无额度，2 生命绑定，3 无有限见证，4 间隙，5 生存不安全。K 记录每个实际见证动作的余步、余回合、界、最坏支付和分叉。R 为分档工作量，末尾保留交集 L/U、首动作证明、累计节点、采用档号、累计纳秒及本档步数与回合限。无穷哨兵为 2^64−1。
- `offline/{pos}.gz` 的 data 指向首次观察段和 states 中的完整公开输入，solves 保留每档的实际结果。O 为尺度、两端、首动作证据、累计节点、见证档和生命绑定标志。价格表在 `prices`，补充预算在 `deeper`，各分支的见证在 `checks`。有理数读回不需要估价网络替代子树。
- `native/{i}.gz` 为每场 P/B/X 真实轨迹。保留每次出牌、真实付款事件、原生动作索引、控制来源、P 分母与墙钟。G3 FULL 冷读结果见 `checks/full.json`。原始计时和任何复测分开存储。
