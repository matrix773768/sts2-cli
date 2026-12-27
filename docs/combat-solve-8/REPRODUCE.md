# 复现说明

## 先确认材料

仓库为主工作区 `sts2-rep` 的 `research/m1-rep-9d2a`。起点 SOLVE-7 提交 b61302998c1607219309bd774f0e8bfece5f878d，STORAGE-7 提交 57654582f85de76bd681f066976bcad85a0fc679。使用本报告所在的匹配版本、冻结原生规则和同一 Windows GNU Rust 工具链，保留相邻的 `infra3a-tools`、`storage-7/run01` 和资产目录。默认资产根为同级 `sts2-assets`，现场没有用环境变量改根。Python 3.10，启用断言、UTF-8、禁止写字节码。脚本依赖既有受信研究环境，包括 orjson。保持现有权限及完整原件，不在库中下载或重新生成外置材料。

* `experiments/combat-solve-8/manifest.json` 指向 `experiment-logs/combat-solve-8/run01`，下文简称 S8。索引 assets.jsonl.gz 逐个列出相对路径、大小、用途和 SHA-256。closed.json 封存索引和轻件。轻件 SHA256SUMS.txt 覆盖仓库 manifest.json，包括在封条之外追加的唯一资产清单。manifest.json 不反向索引这个校验文件，避免循环。ZIP 全包摘要在同目录 .zip.sha256。
* 主项目的 `CombatLab25/COMBAT-SOLVE-8-results.zip` 内有本轮源码、数学库、报告、逐战轻表、校验工具和清理报告。外置的 `S8/build/end8/code.zip` 保留构建时点的研究脚本、Rust 库与驱动。运行、原生见证、策略图和检查点留在本机。单独的 ZIP 无法提供底层实验资产，也不包括 8192 个原生请求或授权禁区的内容。
* `S8/parent.json` 绑定父版与入口证据。S8/contracts.json 和 verified-base.json 绑定原始卡池、基线程序、权重与调用合同。S8/freeze.json 对两份顺序表、申请放行的整板扫描、观察器、数学库、二进制和锁前脚本逐个固定。LOCK.json 为仓库摘要。锁后新增的诊断工具不改变在线版本，最终由封条和压缩包覆盖。

## 只读复核路径

在项目匹配版本、资源检查通过及受限单作业环境中从仓库根执行。先核对开发资格。检查每一步返回码，不能用优化模式跳过断言。

~~~powershell
python -B -X utf8 experiments/panel-access-1/access.py
python -B -X utf8 experiments/panel-access-1/test_access.py -v
python -B -X utf8 experiments/combat-solve-8/sealed8.py
python -B -X utf8 experiments/combat-solve-8/publishcheck8.py menu
python -B -X utf8 experiments/combat-solve-8/publishcheck8.py sample
~~~

sealed8 读取独立哈希、校验全部外置成员与 ZIP，publishcheck8 复算整板静态判定、第一菜单和附加撤回条件。sample 另复算所有可用迁移首报及每 64 个补充序号的一例。将参数改为 all 可重新调用发布域中的所有数学首报，忽略不可复现的纳秒字段，逐项比较候选、计数和路径。每个命令在独立进程执行，同一任务只跑一个重进程。不要在新的研究窗口或后继库上用旧守卫覆盖已经结束的绝对时限。

DOMAIN.json 的 api 保留初版复查程序 release8 的指纹。初版把所有撤回都假定为原战未完成，无法处理 24986 这种成功后按机制撤回的情况。保留它以供追溯。使用 publishcheck8，按 DOMAIN.json 的 withdrawals 逐个验证原因、原始结果及入口，同时校验初版读者和补充程序的指纹。发布资格必须调用 admission8.final_admit8，单用 scope8.admit8 得到的是锁定时的原值。不能把 retort37 诊断程序当作正式服务。

## 证据从哪里来

|问题|依据|
|---|---|
|样本为什么进入|S8/donors.gz、census.gz、gates.gz、layers.gz、memory-all.gz、life8.gz、scan/end8.gz 和 SCOPE.csv|
|哪些版本变化过|DECISIONS.csv 中 M 系列为机制，S 系列为策略与审计。S8/build 按版本保存快照，monitor 按纳秒时间及程序名保存调用参数和资源|
|哪些是实际承诺的行动|S8/schedule/transfer.json 和 balance.json 按 j 从 1 起，paired/组名/j.gz 中 order、results、repeat 分开，0 为预热。原生 tape 是索引，数学 codes 是内部动作，hashes 为观察摘要|
|揭晓后如何恢复|同一记录 law 为物理权重与总量，bills 为逐次支付，quotes 为各决策边界的候选、样本和承诺。cold/cold/组名/j.gz 绑定原件摘要和第二次独立回放结果|
|什么是新的统计|S8/study/valid-transfer.gz、valid-transfer-stats.gz、valid-balance.gz 对应主读者。independent8 从逐场压缩件重新核算覆盖、支付、极值、分层和供体区间，输出 CHECK.json|
|为何给某个开局证书|GOLD.md、BOUNDS.md、EVIDENCE.md 和对应 CSV。原始图按公开状态稀疏保存，复读恢复每个节点，逐个动作和正概率子边核对，按有理数回传|
|如何核对资源|S8/control 记录时间、锁、预估和下一动作，monitor 记录守卫阶段与峰值。最终交付监督日志在 CombatLab25 下，以免向已封目录追加|

若重做全流程，需要新授权的独立运行编号和新的守卫窗口。原实验的步骤顺序为先对照父版，再恢复公开历史和规则，开发期间记录逐次原生差分，随后锁定版本和样本，顺序运行 transfer 的 timed8、cold8、tally8，之后同序处理 balance。最后是独立统计、迁移开局复价、证据审查和封存。本轮 guard8、delivery8 及清理脚本都不用于重放历史交易。S8/observer-clean.json 只涉及本次新建的编译缓存。

## 只用交付轻件验算

解开 ZIP 后，在其根目录执行下列命令。此读者只用 Python 标准库。也可给它传入原 ZIP 的完整路径直接读压缩件。它会核对逐文件校验表、版本、原始分母、主比较逐臂损失、最大时间比、缺测、撤回与证书宽度。它不能替代原生复跑、重构完整策略图、外置重件核验或实际磁盘清扫的独立账审。

~~~powershell
python -B -X utf8 experiments/combat-solve-8/auditlight8.py
~~~

按 rank、source 和 j 联接 [SCOPE](SCOPE.csv)、[ELIGIBILITY](ELIGIBILITY.csv) 与 [主表](PAIRED.csv) 或 [补充表](EXTRA.csv)。j 在各表的 source 内从 1 开始。时间列为纳秒。补充组没有 W，空白不等于零。未完成和撤回状态不覆盖原始行。读 [最终分层](FINAL-STRATA.csv) 时可用 group 为 room 或 total 的行核对发布量，其他组会重复计数。

[OPENINGS](OPENINGS.csv) 对应 r 的两档价格。直接构造策略及下界见 [STRICT-OPEN](STRICT-OPEN.csv)。首次交集与定向首段对照见 [CERTIFICATES](CERTIFICATES.csv) 和 [FORKS](FORKS.csv)。额外复核在 [EXTRA-PRICE](EXTRA-PRICE.csv)、[TARGETS](TARGETS.csv) 和 [HARD-PRICE](HARD-PRICE.csv)。合并后按同一份冻结上界给出 [FINAL-CERT](FINAL-CERT.csv)。各表的 j 对应同一迁移序号。最终表的 witness 相对 S8 外置根。若仍有工作量或时间未决，该路径记录的是停止原因。termination 为 bounded 才可能计入有限步证书。almost_sure 只对应带回路的 17065，单列，不与有限步数合并。

## Git 换行核对

首次关账后，Git 将两个 .gitattributes 文件末行的 CRLF 正常转换为 LF。归档与提交逐字节比较发现仅此两处差异。首版 ZIP 原样保存在 CombatLab25/solve8-first-seal，SHA-256 为 c3e4d760e594bee9fd43b189a2be76e8cfe88d94fc4e06224769afe6b378c584。原始 run01/closed.json 和所有实验文件保持封存。最终 ZIP 采用 Git 暂存的两个 LF 文本，补入本段说明，重出 manifest.json 和 SHA256SUMS.txt。其余 219 个成员与首版完全相同。

manifest.json 的 files.original_seal 指向实验封条，files.seal 指向同级实验目录的 git-delivery-v2.json，后者保留原始索引、冻结身份、材料总量和旧封条摘要，更新三项轻件指纹。总字节数仍按 run01 计算。用封存读者和轻件读者核对最终版本。若在另一台机器取出本提交，使用保留 LF 的检出设置，防止本机换行转换影响源码散列。
