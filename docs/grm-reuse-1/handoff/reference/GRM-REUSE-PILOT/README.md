# GRM-REUSE-PILOT ｜ 从数字观测中学习值得复用的计算片段

这是一个独立的合成开发试验，用来判断是否值得将神经排序与符号搜索结合。未导入任何游戏资产、游戏规则表、BS 模型、GRM-5 考题或外部教师。可运行代码见 experiment.py，原始实验设定见 protocol.md，两轮逐题结果分别见 first 与 second。读取 REPORT.md 查看结论。

## 复算步骤

实测 Python 3.12.16、NumPy 2.3.5、scikit-learn 1.8.0。使用独立 Python 环境。在解压目录运行。不要把新目录命名为 first 或 second，避免覆盖原记录。核验时不要用 -O。
 
```sh
python -B audit.py first
python -B audit.py second
python -B experiment.py replay1
python -B experiment.py replay2 --rotate
python -B audit.py replay1
python -B audit.py replay2
python -B -c "from pathlib import Path as P; print([(P(a)/'runs.csv').read_bytes()==(P(b)/'runs.csv').read_bytes() for a,b in [('first','replay1'),('second','replay2')]])"
```

不同平台的浮点库可能改变网络近似并列时的排序。env.json 含计时，不要求逐字节相同。audit.py 用另一种实现重建教学数据、复核片段支持数和已提交候选的观察及新输入答案，并按环境配对重抽 10,000 次。它不独立重算每一个网络排名，排名由重放核对。区间描述给定合成生成规则下的环境变异，未校正多重比较。

## 指标口径

- 每道迁移题先给定 24 行观察。按排名取第一个符合全部观察的公式，不用测试标签重选。一次提交必须在额外 128 行独立输入上全部正确。只对这 128 行负责，不代表数学恒等。
- 为一次计算多档预算，代码批量检查前 512 个候选，按首个匹配的排名回算 K8、32、128、512。排序阶段仍对 140 个片段做特征计算，并对全部 26,250 种组合排序。这测量需要尝试多少个完整程序，不是总体耗时比较。
- runs.csv 每行的 env 是合成环境编号。known 是出题时两个子式中熟悉的个数，评测后按此分层，不进入预测。case 是层内题号。gold 和 selected 是按代码中 quad 排列的候选序号，selected=-1 表示前 512 条均无匹配。rank_or_0 为首个匹配的 1 起算名次，0 表示没找到。all128 为额外 128 行全对标志。计算 K 档时同时要求 0 < rank_or_0 ≤ K 和 all128 = 1。
- 每个环境训练独立的 24、12 两隐藏层 MLP，输入为 15 个手工数值统计特征，输出为片段的排序分。训练正例来自 56 行上可唯一确定片段的教学题，每个正例配 12 个负例。没有公式名、列编号或真值程序的输入。两侧得分相加。固定 35 轮，未依据测试选模型。
- fixed 为环境内固定的随机顺序。random10 和 library 按命中随机库或学习库的片段数优先，内部沿用固定顺序。corr 和 net 分别只按绝对相关系数和 MLP 分数排序。library_corr 和 library_net 先按命中数，后按分数。rotate 系列分别对命中 2、1、0 个库内片段的候选队列轮流取一个，队列内按分数。它不需要知道正确答案命中几个片段。
