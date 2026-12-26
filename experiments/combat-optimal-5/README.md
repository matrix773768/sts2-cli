# COMBAT-OPTIMAL-5 NIGHT

[结论和主表](../../docs/combat-optimal-5/REPORT.md) · [复算说明](../../docs/combat-optimal-5/REPRODUCE.md) · [适用范围](../../docs/combat-optimal-5/COVERAGE.md)

本目录是研究实现。正式策略、权重、训练方式和既有封存没有修改。相邻的 combat-optimal-4 提供入口、牌袋数学与正式基线适配。版本及数据根定义在 opt.py。启动程序时保留 Python 断言并用 -B。不要重建已封存目录。

## 入口导览

|环节|文件|
|---|---|
|任务包与锁|check5.py、initial.py、registry.py、freeze5.py，文档目录的 INITIAL、SEARCH、LOCK、PLAN、REVIEW-PLAN|
|整战策略|roll.rs、live5.py、controlled.rs、resume.rs、trial.py、dev.py、valid.py。run5.py 按主种子分片，blind 与 reverse 独立启动|
|独立核查|audit5.py、retick5.py、stats5.py、coldcheck5.py、review5.py，后两者有只读入口。qa5.py 和 empty5.py 记录负例和空袋|
|归因、案例和迁移|parent5.py、gap5.py、cases5.py、transfer5.py|
|第一幕调查|coverage5.py、support5.py、history5.py、portfolio5.py、gate5.py、surveyreport5.py、expread5.py|
|数学状态与规则|math5.py 绑定公开观察，machine5.rs 及各机制模块维护效果，mathbuild.py 生成可执行研究核，compare5.py 逐动作对照原生|
|整战严格证明|reach5.py、proof5.py、floor5.py、evidence5.py、packing5.py、attain5.py、supplement5.py、bulk5.py、verifycost5.py|
|困难机制|delay5.py、timing5.py、timeverify5.py、ratthree5.py、ratdual5.py、acidtwo5.py、nestudy5.py、extend5.py、jointlast5.py、wealth5.py、latejoin5.py、anticipate5.py、threshold5.py|
|封存|walk5.py、archive5.py、recheck5.py、manifest.json。ZIP 与原始轨迹不入 Git|

开发经历多个版本。单个脚本的文件名不代表它是主策略。主线准确身份见 SEARCH.json 和 LOCK.json，迁移适配见 EXPAND-LOCK.json。扩展模块在各自 Python 进程内注册卡牌、替换本地构造器或生成 Rust 变体。每项实验用新进程，避免跨模块拼接不兼容的枚举或缓存。失败版、上限、窄合同和后续修正都留存，以发布表和对应源码哈希判读。

轻量包可单独复算主表统计。完整复核还需要同级资产及原父版本。生成命令写入时检查原始截止时间、剩余空间、路径和文件身份。封存后只用 [复算说明](../../docs/combat-optimal-5/REPRODUCE.md) 里的只读命令。
