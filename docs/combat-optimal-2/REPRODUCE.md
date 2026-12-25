# 本地复算与资产

## 只用轻量包

在 Windows x64 解压，保留 docs、experiments 的相对层级。用 Python 3.10+ 和可用的 Rust 2021 工具链，含链接器。本机 Python 3.10.11、orjson 3.11.9、NumPy 2.2.6。冷算只需要 orjson，分析及外置复核另需 NumPy。本项目目录优先发现同级 infra3a-tools 的本机 GNU 工具链。其它机器要使 rustc 和链接器可用。不要加 Python -O，证明依赖断言。以下均从仓库根或轻量包根执行。

~~~powershell
python -B -X utf8 experiments/combat-optimal-2/cold2.py --all
~~~

默认不加 --all 只重算 Fuzzy 13 副牌组。冷算在系统临时目录用 rustc -O、overflow-checks=on 生成宽整数主程序和独立下界程序，按 ROOTS 指示的深度从空缓存解算，核对前一层未全闭合及所有起手权重、值和并列。不读任何引擎、策略权重、档案证书或已有解表作为搜索输入。Windows 进程计量由 metrics.py 提供。实验工程与该冷算入口分开。

## 同机只读复核

~~~powershell
python -B tools/research_assets.py experiments/combat-optimal-2/manifest.json
python -B experiments/combat-kernel-1/recheck25.py . combat-optimal-2
python -B -X utf8 experiments/combat-optimal-2/saved2.py
~~~

第一条核对封存根和索引。第二条逐件重验、核对仓库轻文件、SHA256SUMS 和存在于原位的 ZIP。第三条重验冻结输入、重算样本统计和区间，使用已核对的独立下界程序和 Python 见证读取器核验所有节点，耗时数分钟。历史依赖需要仍在原位。单独复算统计可用 review2.py。上述入口均不写封存目录。

## 文件定位

- 任务包在 Downloads 下，解压输入在 CombatLab25/kit/COMBAT-OPTIMAL-2。轻量包 CombatLab25/COMBAT-OPTIMAL-2-results.zip 与同名 .sha256 旁置，轻量 manifest 采用相对 sts2-assets 的路径。没有训练分片。
- 外置根为 sts2-assets/experiment-logs/combat-optimal-2/run01。open.json 含规则源树、引擎、起始提交、卡组、依赖和启动记录。design.json 为主随机数名单，SHA256 为 17190f22904b78b278034a42877ad2958f0b4245648178101f00d49f2ae7558e。二进制与构建见 build，先导见 pilot，配对原始结果见 pairs/i/master-a.gz，配置与工作目录见 hosts，速度原始记录见 timing/s1。
- results/cert/i-牌组.gz 内 layers 是每层每入口的下界、上界与未决质量，first 是最早闭合层，op 为起手菜单和各段区间，graph 依次为剩余深度、敌方及持续状态、袋、手、能量、格挡、动作、已付、剩余总价值。读者摘要在 results/reader，原生上界见证在 results/witness。results/gap 保存 P/W 逐段离线诊断，random.gz 为规则轨迹，tests.json 为正负例，focus.json 为 Fuzzy 删重击的逐回合分析。
- native-review.json、review-final.json 与 confirmed.json 保存复核断言对应计数和摘要。closed.json 记录实际封存时间、剩余磁盘、保护字节及可重建字节。assets.jsonl.gz 为逐文件索引，build/target、build/cargo-home 和 work 临时目录不承诺长期保留。本轮没有清理它们。精确总字节在 [manifest.json](../../experiments/combat-optimal-2/manifest.json)。
- [ROOTS](ROOTS.csv) 的 proof 与 reader 是相应整格文件的 SHA256。原生 seed 为 104×主随机数+8×a+i，低位只选夹具。用 Lab()(seed=n,init=True,actions=下标序列) 可在未修改的 lab.exe 重放 EXAMPLES。重放器不接收修改牌序指令。

## 生成过程备查

生成端针对当时的父提交和未占用 run01，只用于审计方法。封存后不要在原址重跑写入脚本。新实验需要单独命名空间和新锁。按下列顺序可追查本轮计算。

1. 输入包 preflight.py，两次父版核对，base.py 创建身份，build.py v1 以 h2 源码副本和 entry.rs、lab.rs 创建原生适配器。依赖遵循父版 Cargo.lock、local.toml、offline、release。compile.py k1 kernel 构建短版，make2.py k2 构建宽版，make2.py r1 构建读者。原生二进制 SHA256 为 b7a8ce83e8d684ca3f82d2af76246305d83793cb5715a6ffe473e340555ffff4。
2. native2.py 首帧、dp.py D0、parent.py、dp.py fuzzy、普通遭遇与双目标和 Spinner 先导，delta.py check1 2，quick.py q1。freeze2.py 固定分层名单、资源与合同。执行脚本用 PYTHONUTF8=1、PYTHONDONTWRITEBYTECODE=1，BLAS、OMP 和 MKL 线程各为 1。
3. play2.py 4 p1 按配对簇分片。prove2.py 和 reader2.py 均以 0 2 与 1 2 分片，按整格写入。nativecheck.py 遍历已完成证书，末次确认 80 格。decide.py 以 0 3、1 3、2 3 分片。结果落盘时先写唯一临时文件再改名，既有证据不覆盖。正式计时 speed2.py s1 单独顺序轮换。
4. tests2.py、tables2.py、cases2.py、replay2.py checkA、review2.py --record，冷编译和二次只读复算。seal.py combat-optimal-2 加仓库绝对路径，完成索引、轻量 ZIP 与逐字节读回。最后只提交本轮两棵轻量目录。
