# 复算、追踪与恢复

基点为 research/m1-rep-9d2a 上的 49cb0ebcbb6d4d506aba3b8cf2742884979eb243。G6 为 4c14667697fdf8d6c41b5ae652c83bcf896875d6。没有切分支。根路径和二进制身份见 INITIAL.json、LOCK.json 和外置 dependencies.json。Python 3.10，NumPy、orjson、父版环境和本地冻结原生服务。使用 -B -X utf8，必须启用断言。轻 ZIP 不含历史资产、原生二进制、面板私有标识、明细和编译工具链。

## 只读核验

在本机仓库根运行下面的 PowerShell。重新计算配对表无需开启面板战斗，外置路径里的原始身份均保持字符串。sealed1 只读本轮清单、ZIP 和外置记录。measure_a 不调用战斗或修改写入。若源或持有清单已变化，勿沿用旧入口许可。

~~~powershell
$exp = "experiments/combat-math-1"
$run = "../sts2-assets/experiment-logs/combat-math-1/run01"
$kit = "../CombatLab25/kit/COMBAT-MATH-1"
python -B -X utf8 "$exp/sealed1.py"
python -B -X utf8 tools/research_assets.py "$exp/manifest.json"
python -B -X utf8 "$kit/math1.py" paired L+ "$run/plan.csv" "$run/first-results.csv"
python -B -X utf8 "$kit/math1.py" paired L+ "$run/plan.csv" "$run/reverse-results.csv"
python -B -X utf8 "$exp/measure_a.py" verify
~~~

最终提交可用 git log -1 --format=%H -- experiments/combat-math-1/manifest.json 在本机查询。清单与报告互相引用，封存写入的是实际父提交。轻包 SHA-256 另存同目录 .zip.sha256，以避免循环引用。原生版本以及访问视图、源码与模型摘要固定于锁和 dependencies.json。封存程序只为本研究目录建索引，不触碰旧资产。

## 证据地图

|位置（相对 run01）|内容与核验方法|
|---|---|
|initial.json、seeds.gz、panel-split.csv、dependencies.json|初锁、排除域、双键身份分组与依赖|
|freeze.json、screen.gz、plan.json、plan.csv、samples.json|二锁、按血量筛查、原始顺序与两个预选名单|
|build/{q1,q0,check,exact,w4,w8,ws,wg}|每份代码、参数、二进制、日志、版本摘要。早期 w2 也留存|
|serial、mid、high、scalar、smoke.gz|先导、同工作量位判断对照和原 G6 四例小基准|
|first、reverse|批开始记录、每簇 1 个压缩分片、完成摘要和工作器统计。原始 record 保存每次报价、计量边界与已选分支，tape、paid 和帧摘要可驱动原生重建|
|read、comparisons.json、两个 results.csv|另一读者重算的每臂数据、交接包复算、配对差与反序稳定性。CELLS.csv 的 a 与 i 见 VERIFY.md|
|build-all、probe-all、dev0、coverage.csv、costs.gz、transfer.json|恢复 6,515 / 1,677 个入口，耗时约 129.2 / 46.8 秒。新旧资格、拒绝、预选、行动和 P 的完整验真结果分别留存|
|qa、profile.json、stress、exact|专项、所有冲突前缀、冷复核抽查、同条件成本和两个严格根值|
|review-final.json、assets.jsonl.gz、closed.json|复核摘要、逐文件大小和哈希、封存状态。独立脚本再读每个文件并核验轻包|

## 复现顺序和中断处理

本次运行编号固定为 run01。所有写入器只用于未封存的运行，已封存目录禁止再运行初始化、重测与发布。重做开发请在单独的新目录配置 ctx 的研究和文档输出、工具包和封存目标，保持父路径只读，另开保护清单核验与新种子域。旧确认名单只能做回归。本轮主要入口顺序如下。

1. 开工核实基点、父表、access 和工具包，交接工具导出 panel-split.csv。opening.py 一次性初锁，baseline.py 四个 G6 开局。builder.py 的生成参数为 q1=fast、q0=scalar、check=audit、exact=exact、w4=wide、w8=wide8、wg=wideGrant、ws=wideStat。所有实用生成代码由 finalcheck 重新生成比字节。
2. pair.py pilot 依次使用 serial 4 q1 1、mid 8 q1 4、high 20 q1 10、scalar 8 q0 4。review.py high 4 做冷读。diag.py、roots1.py、qa1.py full 40、qa1.py stress 16、edges1.py、bridge1.py 和 profile1.py 负责不同证据，最后一个需等待 after 和开发整战。
3. panel1.py build all 5 恢复公开入口，wide1.py build dev0 产生静态表。real1.py 的参数次序为版本、分组、范围、工作器数。开发与历史范围为 dev、history、recheck。修正前留存失败，recheck 只取原失败 5 条。P 起步时未传 nframes，无法取 opt5 计费，修正后原生 FULL 冒烟 3 例通过。
4. freeze.py 锁名单、约束和源码。此后才执行 panel1.py probe all 4、wide1.py probe dev0。对 build、probe 各执行 real1.py dev0 分组 main 及 reference.py 同参数，工作器分别为 5 / 4 和 3 / 3。after.py unseen extra 在冻结后声明新组合，cert_b.py unseen build probe 逐动作冷读，diverge.py build 21121 new 留存最小观测前缀。sown1、measure_b 和 profile1 供专项和汇总。
5. 主测为 pair.py first、pair.py reverse，再执行 review.py first 8、review.py reverse 8。measure_a.py publish 导出，verify 只读重算。finalcheck.py 在发布后验证两锁、程序、身份、配对和分母。archive1.py 单次封存后运行另一进程 sealed1.py。正式代码摘要在 LOCK.json 中，后加的只读脚本、诊断和保守入口不改动锁内代码。
6. 写出使用独立临时文件、关句柄后同目录改名，已有目标必须逐字节相同。主测某工作器中断时，保留已落盘整簇及异常记录，先核对同一 freeze、start、程序身份与分片完整性，再用原命令续跑缺簇。坏分片、阶段无完成账本、分片哈希错误均不可交付。若跨中断，整批墙钟需单独记录中断前已用时间。真实面板未完成的分片保留，另起版本重新核对，禁止以已开 probe 修订同次验收。认证失败不替换成员，不把未知写成零。
