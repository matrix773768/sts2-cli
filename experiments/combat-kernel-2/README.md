# COMBAT-KERNEL-2 独立复现

本目录在 CombatLab25/research 下。依赖同一工作区中的 sts2-rep、既有编译工具链和外置 sts2-assets。入口使用 Python -B -X utf8，不把 __pycache__ 写进封存目录。父提交 a62b9fae、6e655ef2。保留原固定 b2 账本，不触碰训练样本和 DEEP 验收。

## 只读复核

在本目录运行。第一个命令验证轻量校验表、外置索引和本机 ZIP。第二个命令从原始保留 FULL 抽取并复算主比较。第三个命令冷读整战，重新比较各臂、重建记录表和统计区间，与已封存的逐项比较。第四个命令可选，补读开发时段。

~~~powershell
python -B -X utf8 ../combat-kernel-1/recheck25.py ../.. combat-kernel-2
python -B -X utf8 final2.py
python -B -X utf8 confirm2.py
python -B -X utf8 reader2.py =held =pilot
python -B -X utf8 reader2.py =roots =archived =instrumentation =bare16 =meter16
~~~

见 docs/combat-kernel-2。轻量 ZIP 只含本轮工程、表格、锁、索引入口和报告。原生程序及原始证据由 manifest.json 定位。指标以外部原始回执为准。

## 本轮生成顺序

下列命令记录实际构建路线。仅供在已隔离的新空目录按原始依赖复建。保留 K2 原路径的脚本会因目录已存在或封条拒写。重新试验应给新副本分配独立路径，重验锚点，再生成新锁。不得向历史 sealed 路径重定向写入。开工前验包，运行包内 preflight.py --self-check 和 --repo 指向研究工作树。以 host2.py 的 opening 检查和锁定开发名单。工单的模板、摘要和版本随 open.json 登记。基线第一轮的旧中间件保存在 legacy，校正后的完整开发根来源为 anchors。

~~~powershell
python -B host2.py
python -B baseline2.py legacy legacy
python -B baseline2.py anchors legacy
python -B build2.py v v1
python -B baseline2.py vbase v1
python -B trial2.py view v1 RC,V 16
python -B trial2.py barev v1 RC,V 16 0 0
python -B build2.py h h1
python -B baseline2.py hbase h1
python -B trial2.py compact h1 RC,V,H 16
python -B trial2.py fastcheck h1 RC,V,H 128 0 0
python -B build2.py test diag --profile
python -B safety2.py guard1 diag guard
python -B variant2.py h2
python -B variant2.py diag2 --profile
python -B baseline2.py hbase2 h2
python -B trial2.py slim h2 RC,V,H 128 0 0
python -B fixtures2.py fixtures h2
python -B safety2.py guard2 diag2 guard
python -B safety2.py fresh diag2 shadow
python -B safety2.py edges diag2 probe
python -B edgeaudit2.py
python -B measure2.py roots h2 cut P,RC,V,H 128 1
python -B measure2.py archived legacy cut RC 128 1
python -B reader2.py roots archived
python -B faultbuild2.py faults
python -B extra2.py corners faults stress
python -B extra2.py endings diag2 more
python -B mechanism2.py
python -B measure2.py instrumentation diag2 cut RC,V,H 16 1
python -B reader2.py instrumentation
~~~

复现资格时若没有历史 legacy 的 16 个校准件，先对 legacy 运行 baseline2.py 的 P/RC 循环得到件，再在 anchors 走完整流程。测量标签与原始数据同名。不要把已存在的分片当新计时。启动器先检查 start、程序哈希、输入和逻辑时序再按供体续跑，独立读者检查每一分片、完整顺序和全部条目。任何分歧须保留 incidents，冻结后不得替换条目。

~~~powershell
python -B back2.py orig2 e2
python -B back2.py orig3 e3
python -B back2.py orig4 e4
python -B bcold2.py
python -B backwork2.py bridge
python -B reversecheck2.py reverse
python -B back2.py reverse reverse 1
python -B paths2.py
python -B back2.py bc bridge 0
python -B back2.py bh bridge 1
python -B bcold2.py orig2 orig3 orig4 bc bh reverse
python -B gate2.py qualify
python -B measure2.py pilot h2 fight P,RC,V,H 64 6
python -B reader2.py pilot
python -B back2.py bh2 bridge 1
python -B back2.py bc2 bridge 0
python -B second2.py
python -B measure2.py bare16 h2 cut RC,V,H 16 1
python -B measure2.py meter16 diag2 cut RC,V,H 16 1
python -B reader2.py bare16 meter16
~~~

仅在复核通过后锁一次。实际执行依锁中 arms、n、workers。第二个核对程序直接读原始策略时钟，以供体权重矩阵复算百分位。结果表由 tables2.py 生成。

~~~powershell
python -B gate2.py lock
python -B measure2.py held h2 fight P,RC,V,H 128 6 hold
python -B reader2.py held
python -B confirm2.py write
python -B tables2.py
python -B calls2.py
python -B final2.py write
~~~

## 资产边界

仅新增 experiment-logs/combat-kernel-2/run01。逐程序 build/<版本>/meta.json 固定 cargo 离线参数、rustc、父源码、覆盖文件和 exe 摘要。assets.jsonl.gz 逐文件定位并划分保护级别。原始票据、冲突、依赖身份、名单、审计结果、可执行程序、摘要和锁长期保护。完整副本由父版源码和本轮 overlay 重建。编译目标、私有 cargo 缓存和 worker 临时工作目录仅登记占用，退役须确认不影响证据复算，另按资产规程处置。封存后拒写。不得删除原程序、模型、战斗素材、交易记录或旧回执。本轮没有部署或推送入口。
