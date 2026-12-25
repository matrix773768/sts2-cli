# DEEP-LETHAL-1 开发复核和重建

本目录是开发检查点。正式策略不动，代表性验收未冻结。先看 [报告](../../docs/combat-deep-lethal-1/REPORT.md) 和 [病例](../../docs/combat-deep-lethal-1/CASES.md)。

## 外置资产及执行范围

在本机隔离工作树运行。Python 沿父目录定位 sts2-rep 和 sts2-assets。相邻 combat-kernel-1 提供 common25、kbuild25 和复用校验逻辑。项目依赖原有 Windows Python、NumPy、orjson、brotli、PyTorch、离线 Rust GNU、combat-night-20261224 的 n12 和 pool/b2。使用 python -B -X utf8，保留断言。开工前 STORAGE-4 的 closed.json 和 reconciled.json 均存在，pending 与 unexplained 为零。KERNEL-1 已封存。固定战池 32,768 入口、6,265 供体，使用离线权重和原生固定战回执。路径和构建身份由 open.json、build/*/meta.json、各批次 start.json 与 manifest.json 固定。

重日志在 sts2-assets/experiment-logs/combat-deep-lethal-1/run01。dev、eligible、whole 按原开局分组互斥。开发 128 供体 440 场。旧先导的 prelock 仅为暂定资源测算，已暂停。原已启动的 P 单臂筛选留在 screen，仅随封存校验字节，未供分级开发使用。没有 lock.json。不给现有资产追加试验，不用 tier_lethal.py 发起正式验收。将来继续开发另开版本目录并重新核依赖。

## 读者路径

下列命令从 experiments/combat-deep-lethal-1 执行。校验已有内容，若有差异则停止。reader 对同名输出逐字节比对。校验 ZIP 时本机保留 CombatLab25 下的对应文件。涉及完整物理回执的读者顺序执行，特别是 720 条件题。

~~~powershell
$repo = (Resolve-Path ../..).Path
$docs = Join-Path $repo docs/combat-deep-lethal-1
python -B -X utf8 recheckdev25.py "$repo" combat-deep-lethal-1
python -B -X utf8 negative25.py
python -B -X utf8 cold_lethal.py plan devplan2
python -B -X utf8 cold_lethal.py full devfull2
python -B -X utf8 stats25.py devfull2
python -B -X utf8 wholecheck25.py devwhole2
python -B -X utf8 space25.py stage1 played0 played1
python -B -X utf8 space25.py stage2 played2
python -B -X utf8 six25.py stage stage4 played4
python -B -X utf8 six25.py stage stage6 played6
python -B -X utf8 checkback25.py backmain
python -B -X utf8 checkback25.py backmore
python -B -X utf8 six25.py check backfour
python -B -X utf8 six25.py check backsix
python -B -X utf8 mechanisms25.py
python -B -X utf8 digest25.py "$docs"
python -B -X utf8 route25.py "$docs"
~~~

cold_lethal 与 replay_full25 对旧原型的评分和逐键 FULL 做两路核对。有限树的 finite25 从正序展开重算动态规划，space25 复核 P/W 的真实提交和执行，checkback25 单独检查策略承诺、菜单索引和标签、每步公开历史、连续实战轨迹、截止点与结算。six25 对大位图做解码，route25 另用公开牌袋直接排列核对两道大题。求解和参照共用原生规则与展开器，不是两套独立规则实现。原生 Driver 连续复演只验证实际选中路线。未知和副本不一致的枝条不得认证。

## 开发生成记录

以下是已执行实验的核心命令。用于新目录重建时须在隔离副本统一替换资产版本路径并按新版本登记，不能在原 run01 重做。首版综合源码保留在 first，恢复首版需在独立目录将这些文件覆盖到同名研究脚本上。e2 使用 e2/ladder.rs，并把 ladderbuild.py 的 (ncut || lesson["simulate"]==true) 换成 ncut。e1 留有首次编译失败记录。e3、e4 为当前源码。四个成功构建身份在 BUILDS.json。

~~~powershell
python -B roster25.py open
python -B build25.py d1
python -B qualify_lethal.py parity parity d1
python -B regress25.py regress d1
python -B roster25.py devscan d1 dev 160 10
python -B qualify_lethal.py missed missedDev d1 devscan
python -B propose25.py devplan2 d1 devscan/roots.gz 80 20 10
python -B cold_lethal.py plan devplan2
python -B accept25.py devfull2 d1 devplan2 8 10
python -B cold_lethal.py full devfull2
python -B replay_full25.py devfull2 5
python -B stats25.py devfull2
python -B live25.py devwhole2 d1 8 4
python -B wholecheck25.py devwhole2
~~~

建立 e2 后先做 lmini 的四根正负例，进入 scout 和 ladders。首次 8 题均未全解，作为故障诊断，重叠题不重复计分。执行 e3 的 P/W，先生成基准，再对 6 题试运行 backmini，随后完整求解。这里列出主要分片的参数。每批的实际工人数以 ready 和 processes 记录为准。

~~~powershell
python -B lesson25.py lmini e2 12,35,56,99 0,2 0 16000 2
python -B lesson25.py scout e2 all 0,2 0 40000 8
python -B finite25.py scout
python -B lesson25.py ladders e2 25,19,61,87,33,21,28,63,66,45,96,67,54,17,14,23,74,69,81,34 0,2,3 1,2,3,4 90000 8
python -B finite25.py ladders
python -B ladderbuild.py e3
python -B play25.py played0 e3 scout 35 6
python -B play25.py played1 e3 ladders 178 10
python -B space25.py stage1 played0 played1
python -B back25.py backmini e3 stage1 6 3
python -B back25.py backmain e3 stage1 213 9
python -B checkback25.py backmain
python -B extension25.py collect 7
python -B extension25.py expand 7
python -B finite25.py extended
python -B extension25.py play played2 e3 extended 21 7
python -B space25.py stage2 played2
python -B extension25.py solve backmore e3 stage2 21 7
python -B checkback25.py backmore
python -B sixbuild25.py e4
python -B six25.py expand four e3 61,74,131,156,69,129,67,28 4 0,2 190000 6
python -B six25.py census four
python -B six25.py play played4 e3 four 12 7
python -B six25.py stage stage4 played4
python -B six25.py solve backfour e3 stage4 12 7
python -B six25.py check backfour
python -B six25.py expand six e4 67,69,129,156 6 0 360000 4
python -B six25.py census six
python -B fan25.py parents 7
python -B six25.py stage stage6 played6
python -B fan25.py derive 2
python -B fan25.py trace 9
python -B fan25.py execute 9
python -B six25.py check backsix
~~~

条件分片包含全部物理排列，fan25 按 24 个一组调度，合并后恢复原开局身份。所有开发根都在 devscan/roots.gz，追加根从 additional/roots.gz 接续编号 117。每个 source/trees/题号.gz 保存原生树和 P/W 菜单。played*/actual 下的同名文件保留两臂原生轨迹。back*/policy 先写规则与预报，actual 才产生独立执行收据。名称和 SHA-256 由各层清单链接。LETHAL 先导 devfull、devfull2 与 devwhole、devwhole2 均保留。命令中没有冻结或打开正式结果的步骤。

## 判定及边界

1. 先恢复真实战斗的公开决策点，再用独立开发键重建假设牌堆。保留原牌多重集、手牌、费用、敌人和其余公开属性。公开指定整堆，或指定前 6−k 张和第 6 张之后的底牌。k 个未知实例完全排列，等概率且无放回。抽牌区以外的未知事件触发屏障。无药根、仅两回合，下一回合 EndTurn 不展开。控制环境不能被当作原战实际牌序或正式 FULL。
2. 正序参照枚举合法菜单。对同一公开观察历史，动作只能选一次。新观察可将条件集合拆开，子集结果相加。先最大化成功质量，再最大化按期胜叶的结算 HP 总和，最后偏好较短的动作。保证题的次目标是平均战损，未优化最差分支血量。成功、失败、未决的质量必须守恒。完全展开且全部叶有原生结论才纳入分数。遇到深度 40、边数限制、非法转移、随机屏障和副本不同即拒绝整题认证。
3. Back 只接收题索引，不读参照路径或值。另一次按相反菜单顺序展开，从叶子向前回推各动作下可实现的条件策略。共同的公开历史和既往动作决定下一个动作，同一观察不能用条件编号挑动作。冻结策略后，在各条件下先执行仍可能的世界一致同意的前缀，合法揭晓后再按公开状态重绑定。没有成功可能的子树交回 P。求解时模拟每种假设，真实执行的条件编号只进入环境。后续续战血量是指定条件环境的观测，不声称期限外其他随机也已全部枚举。
4. 未决表的代码 1 表示机制随机，2 为未知抽牌，3 为接口失败，4 为副本差异，5 为预算或深度用尽，6 为无菜单，7 为仅游标不同。相同题会保留多个原因。旧 e2 的 4 未细分 7。主计分在完整题上核算，没有将未决当成无解或保底。

## 开发封存

sealdev25.py combat-deep-lethal-1 工作树绝对路径只创建 dev-assets.jsonl.gz、dev-closed.json、轻量 manifest.json、校验清单和 ZIP。编译目标和 cargo-home、work 下临时文件按缓存计字节，未列为证据，保留原件。没有释放或覆盖历史资产。研究根目录不写正式 closed.json。本轮只封存开发检查点。
