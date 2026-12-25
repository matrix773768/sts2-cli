# 复算和证据定位

## 只用轻量包

解压到含 docs 和 experiments 的同一级目录。在该目录使用 Python 3.10 或更新版本，保留断言。第一条只用标准库。后两条需 orjson 和能用 Rust 2021 的 rustc。Windows 上优先识别现有本地 GNU 工具链，否则查 PATH。只产生临时编译物。不要为复算调用造局、重锁或封存写入器。

~~~powershell
python -B -X utf8 experiments/combat-optimal-4/light4.py
python -B -X utf8 experiments/combat-optimal-4/cold4.py 0 0
python -B -X utf8 experiments/combat-optimal-4/cold4.py 7 1 3
~~~

light4 核对轻包文件哈希、编队、端点聚合、方向、交互、首次过线、首动、配对分母和条件差。它不能独自证明 Bellman 递推。cold4 的两个必选数是遭遇 i 和构筑 a，省略时默认 0 0。可选第三数为深度。缺省使用已交付的最终 t，分别冷编译主核、无剪枝物理子集读者，逐入口重算两个端点。若指定深度则同时检查有记录的对应整体区间。大型双敌格会重新消耗大量 CPU 和内存，不依赖现成答案缓存，耗时也不等于累计曲线。原生差分、真实 P/W 对照需要历史依赖和外置记录。

## 全量本地复核

仓库目录为 sts2-rep，资产目录为同级 sts2-assets。私有原生适配从 combat-kernel-2/run01/build/h2/source 构建，规则取 combat-por-2/run01/build/guarded/simulation/crates。Python 本地分析还依赖 numpy、orjson 和原封存研究环境。时间使用 Windows 进程 CPU 和 perf_counter_ns。所有路径由脚本位置推导。本轮主分支为 research/m1-rep-9d2a，研究基点 ac7943ccf1938579dc4c2c83d7fce0bba4eed181。提交哈希可用最后一条命令定位。

~~~powershell
python -B -X utf8 tools/research_assets.py experiments/combat-optimal-4/manifest.json
python -B -X utf8 experiments/combat-kernel-1/recheck25.py . combat-optimal-4
python -B -X utf8 experiments/combat-optimal-4/identity4.py
python -B -X utf8 experiments/combat-optimal-4/verify4.py read
python -B -X utf8 experiments/combat-optimal-4/full4.py
git log -1 --format="%H %s" -- docs/combat-optimal-4
~~~

full4 无 close 参数时以已有证据复验。核对锁、构建、正式实战及冷载摘要、随机轨迹、全部图指纹、在线和初始验收快照，并重算轻表。verify4 read 把最终策略强制送入物理子集读者并用新原生进程走各入口。数值下界的重建使用 cold4，不能用指纹代替。recheck25 还校验同级 CombatLab25 下存在的结果 ZIP。外置清单从 experiments/combat-optimal-4/manifest.json 到 closed.json 和 assets.jsonl.gz，每条记录含角色、路径、字节、SHA-256。私有编译缓存、临时工作目录不作证据，未删除任何历史文件。

## 运行索引

运行根 K 为 sts2-assets/experiment-logs/combat-optimal-4/run01。除特别说明，名字中的 i-aa 表示十进制遭遇号与两位构筑号，例如 7-10 表示双 Nibbit 加 HR。构筑号只在 0–27 和另列的 29、30 使用。所有 gzip JSON 用 UTF-8。路径和二进制策略布局另见 RULES。

|相对 K 的位置|内容|
|---|---|
|open.json、survey-lock.json、lock.json、design.json|时间、旧基点、依赖指纹、抽样清单及两次锁定|
|pool.json、screen、pilot、cache-test|源表、原生首帧与浅层子帧、先导、开关及跨层复用对照|
|build/v1、build/各标签|私有原生构建和独立求解器的输入、编译命令、二进制及指纹|
|global/i-aa/dTT.json、stop.json|所有入口 [L,U,mass]、尺度、物理资源、检查点与停因|
|retry/i-aa|原停点的等值对照和限容续算，先保留原曲线再顺接，重算时间也计入|
|review/i-aa、low-final、low-test|无剪枝逐卡读者输出，独立下界专版的上端来自强制策略读取|
|cert/i-aa.gz、policy、forced/i-aa.json|上界策略、重算根值、每入口执行与强制读取结果|
|early、live-audit、live-rest|全局早停抽验、在线实际停点复核及其他检查点复核|
|paired、cold、gap|每簇每构筑的两臂日志、逆序冷载和实际访问状态的条件代价|
|online、warm、mid|在线每臂的完整曲线、根状态、观察分支选择、动作索引、耗时、预热与中途诊断|
|check、confirmed.json、review-final.json|独立随机轨迹、拒绝测试、放行记录与终审指纹|

## 恢复原则

保留原始压缩包 COMBAT-OPTIMAL-4.zip 的 SHA-256 为 22b0794ec6ea9544c259934931cbb32daa62779aaaceb0ffb7b3c17d42f029e6。调查和确认锁是轻表同名副本。主种子 s 映射到原生标识 2048s+32a+i，低位只选构筑和遭遇。每个文件为独立证据。未封存运行按 design 与锁定源码核对后可从最后一个完整检查点续算，重开进程首层重新装载，计入成本，保留旧停点。封存后的再研究必须另取新运行目录。请勿使用 pool4.py --init，它是构建新工作区时的一次性源模板工具。
