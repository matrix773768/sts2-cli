# 复算与资产

## 身份和边界

- Windows，Python 3.10，保留断言，UTF-8。原研究目录为 C:\Users\31830\Documents\ChatGPT\Slay the Spire 2 AI\sts2-rep。分支 research/m1-rep-9d2a，冻结基点 4ba8e8001e2e4b6247610205288333d29e3e3114。
- 同级目录 CombatLab25 内保存任务包解压副本和 COMBAT-OPTIMAL-5-results.zip。任务包 ZIP 的 SHA-256 为 31e8193b005492e0b92949e88c337365c4c9cfaf6589d50f404a3eb2e90946ca。父版、模型、原生和运行时身份见 INITIAL.json、SEARCH.json 和 LOCK.json。实验目录的 check5.py 等同于包内原件。
- 运行根是同级 sts2-assets/experiment-logs/combat-optimal-5/run01。下文的路径除特别注明外都相对此根。时间按北京和单调计时中较早到达的截止点执行。开始 2026-12-25 23:49:03，单调起点 998886.78，截止 2026-12-26 09:49:03。早期 forecast.json 显示标签误填起点，实际时间限制沿用第一次锁，另有 forecast/h1、h4、h7、h9 的时间、实测成本与余量。封存时间读 closed.json 的 complete 及 monotonic，Git 提交时间另计。
- 正式参数和旧封存只读。主确认不读取受保护的 DEEP 供体。开发用的原生初始化输入、原始重放和私有身份均在本地重资产。保留未支持、未闭合、超限和失败的原件。没有新增正式经验。

## 只用轻量包复算

解压到独立目录，以同时含 experiments 与 docs 的目录为起点。以下命令也可从仓库根运行。成对检验需要 NumPy。PowerShell 中每一步应检查退出码。轻量哈希表不自包含，表本身由 ZIP 哈希保护。校验时保留原始换行。

~~~powershell
$env:PYTHONUTF8='1'
$env:PYTHONDONTWRITEBYTECODE='1'
$e='experiments/combat-optimal-5'
$d='docs/combat-optimal-5'
python -B "$e/check5.py" selftest
python -B "$e/check5.py" paired L+ "$d/PLAN.csv" "$d/RESULTS.csv"
python -B "$e/check5.py" coverage "$d/COVERAGE.csv"
python -B "$e/check5.py" coverage "$d/COVERAGE-AFTER.csv"
Get-Content "$d/SHA256SUMS.txt" | ForEach-Object {
  $hash,$file = $_ -split '  ',2
  if ((Get-FileHash -Algorithm SHA256 -LiteralPath $file).Hash -ne $hash) { throw $file }
}
~~~

预期 1,920 个簇，13,440 个三臂组，死亡 91、88、14，交还 P 为零。覆盖输出中 known 有 109 行，excluded 有 8,083 行。缺项的独立比例、逐层交集及供体计数见 COVERAGE.md，不能把 known 当作已接管。

## 本机全检查

需要原目录结构与本地版本的依赖，包括 orjson、NumPy、父版 Python 模块和相应的 Windows 可执行程序。只运行可信本机副本。无需重新生成样本、下载权重或重新编译。哈希检查和重演在不同批次运行。

~~~powershell
python -B "$e/check5.py" parent "$PWD"
python -B tools/research_assets.py "$e/manifest.json"
python -B "$e/recheck5.py" 5
python -B "$e/review5.py" main
python -B "$e/coldcheck5.py"
python -B "$e/coldcheck5.py" 8
python -B "$e/verifycost5.py"
python -B "$e/verifycost5.py" all
python -B "$e/anticipate5.py"
~~~

- recheck5 重新枚举盘上文件，拒绝重解析点、重复、越界、尺寸不符和缺项。逆序读取每个索引文件的字节重新计算 SHA-256，逐项比对轻量目录与本地 ZIP。私有构建缓存只核总大小。若只带走轻量文件，没有重资产就不能作此检查。
- review5 main 核对两次锁、冻结代码、权重、原生入口与适配器，重读 blind、checked、reverse 原始分片，重建 RESULTS、MEASURES、CI、CLUSTERS、SCORES、LATENCY，按字节对照并与任务包复算比对。JSON 的遭遇分组键为字符串。最后对照 109 个入口及 850 条扩展复演。final 模式只在封存前生成 review-final.json。
- coldcheck5 无参数检查分片 1919、0582、0000，给并发数时按逆序重演全部 40,320 场。原生进程从动作及种子重放，无需重新调用策略。核对延迟时钟记录，不改变原计费。完整决策复演另见 reverse 及其哈希。verifycost5 默认读取四份新增等界见证，all 逐份读取 21 个全分支策略文件。独立上界读者共享规则原语。分数形式比对，原生单条轨迹不作全分支证据。
- anticipate5 重新合并 1,047 个条件，独立按阈值计数检查两阶段药水选择。读取的是公开牌池和结果，不检查物理战斗。检测及生成机制可能有大量未支持组合，参见 APPLICATIONS.md。

## 实验生成与恢复索引

主线从原生开发仪器、校准及锁定的候选出发。历史次序为 initial、registry、dev / valid、freeze5 summary / nominate / lock、run5 blind 8、audit5 及 retick5、run5 reverse、stats5。开发和确认域见 INITIAL.json。分片编号对应 PLAN.csv 中连续七行。0582 的计时例外和复查方式见 VERIFY.md。每次写入先做临时文件，再原子改名，已有不同内容不会覆盖。恢复只允许原实例、原计划和原版本。历史锁内含时间、二进制和私有输入指纹，不能在不同目录通过改写锁来制造原盲确认。

扩展从 coverage 的供体分组出发，realpw 保存 P/W 轨迹和重演。固定模型版本先测 diff，再跑 grid 或指定生成分支。reach 和 cert 按键、层、预算、源版本保存输入散列、两端、读者结果与动作文件，build 下各版本有数学核快照和构建元数据。遇到超限只保留已核端点。查看失败可从 REAL-LAYERS、CROSS-LAYERS、DIFFERENTIAL、ATTAIN、RESCUE-WORK 和 REPRICE 的来源反查。试验后期的构造器不适用于所有早期批次，按对应版本重放。特定见证中终止标记只是布尔值，不是 HP。

manifest.json 经仓库资产管理器定位 closed.json 和 assets.jsonl.gz。后者逐文件记录角色、字节数和摘要。预扫描仅复用路径、长度及修改时间均一致的首遍摘要，封存后另一个读者完整重算。没有删除、覆盖、移动旧资产，释放量为零。外置二进制、失败现场、见证和检查材料继续保护。轻量提交只含本轮两个目录。
