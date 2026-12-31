# FRONTIER-3 复算入口

轻件在 sts2-rep 的 experiments/combat-frontier-3 与 docs/combat-frontier-3。以基点 7502a03e5ac67e576ba70d1cdd11bcf1063d6726 和本次新增两目录为准。原始输入与本项目的旧原件、合法实验环境均需在位。重件目录相对于仓库的父目录。W 为 combat-frontier-3，HOST 为 sts2-assets/experiment-logs/combat-frontier-3/run01。压缩包在 CombatLab25，含完整源码与轻表。原任务包及开发供体不能随轻件重新公开。

## 原件只读验证

从仓库根目录运行下列 PowerShell 命令。Python 使用现有 3.10 环境的 orjson 和 numpy。父级历史模块的工作目录由 lab3 设置。先加载当前目录脚本，旧项目有同名模块。只在命令所在进程设环境变量。

```powershell
Set-Location -LiteralPath experiments/combat-frontier-3
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
python -B archive3.py check
python -B independent3.py dual pin prices raw
```

check 逐件核对原始与轻件锁，重读两个外置库。independent3 读已有复核结果并比对。预算无日历截止，75 GB 才启动重作业，低于 72 GB 暂停，硬底线 70 GB，要求接电和 4 GB 以上可用内存。已封存目录禁止继续写入。大表为 JSON 加 gzip，文件名为单纯的 .gz 后缀。大多数 JSON 使用原字段名，时间除表头有秒或毫秒标记外均为纳秒。日志中 j 是各组内零基序号，不能跨组连表。迁移编号与 donor、cell、id 的对应见 MIGRATION。实际动作下标为原生菜单序号，屏蔽项在执行前翻译。

## 重新生产时的依赖顺序

原始路径包含独占写和拒绝覆盖保护。下列顺序用于在另一个完整本地副本、干净输出目录重建，不在已封存目录重跑。历史资产只读。平台为原 Windows 主机。编译器及离线参数从旧 H2、TREE-9 和受控 lab 读取，输入摘要在各 build 子目录、W 的 pin.json 及锁中。原生每版按当时源码集构建，有些后加入的 .rs 不在早期输入清单中，复刻时按相应 input.json 取文件。版本切换只更新本轮构建暂存区，旧版源码、可执行文件和输入清单分版保留。

1. lab3.py 复查前轮基点、摘要与供体，建立 INTAKE。build3.py pre 和 probe3.py 检查 12 个真实入口。dual3.py build、small、full 用共享分配递归替换双敌选择，legacy3.py 再读历史封存 Q 表。dual 数据按角色存到 W/duo。
2. 编译置顶题的入口为 `from dual3 import rust,prefix,X`，随后 `rust('pin',prefix()+(X/'top3.rs').read_text('utf8'))`。pinbatch.py lock 后分别传 0 2 和 1 3。W/m 保留每个状态的报价、到达质量、上下界、原始轨迹。exact3.Table 独立展开观察并核对。fixed3.py 在共同访问分布重算策略，W/fixedB 为生效分片，fixed 是发现列名遮蔽错误的旧诊断，未计入。
3. assemble3.py one、second3.py risk 与 align、third3.py 生成 bridge。journey3.first 运行各 12 场先导，具体参数见 W 各目录的 cfg。screen3.py、pilot3.py、follow3.py 对应 SCREEN 与 METHOD 的试法，旧计分组只使用已有 DEV。冷复演入口 replay3、screen3 和 receipt3。fault3 检查两个历史失败。newprice3.py lock 冻结片段，再以 lane 0 到 2、总数 3、16 列复价，分片位置为 W/recheck/j-k-u-m.gz。首个条件试读留在全集。learn3.py prices 读取并重算价差，learn3.py dev 汇总开发。
4. cohort3.py lock 与 TRANSFER.md 共同确定迁移方案。cohort3.py trial 0 72 0 完成首遍后，cohort3.py trial 0 72 1 反序。轮换明细在 MIGRATION-LOCK。W/trial/遍次-j-臂.gz 内含样本、计时和动作，F、U、A 有完整 state、rank、work、time。主版本 work 依次为试探边、重算叶、内部菜单含根、候选项、命中、换手、内部删项、延长节点。time 为决策总量、真实规则试探、下手供给与跨手报价、菜单。其余包含状态键、再抽样初始化和递归。离线校验另计。主持进程的独立 P 计时使用旧原始计时器，CPU 不包含子进程外的复核时间。
5. receipt3.py trial 核对配对路径及 FULL 复演，凭据在 HOST/proof。score3.py、groups3.py 给出主计分和探索分组。isolation3.py hidden 或 binding 用新进程核对隐藏重排与原生条件列。witness3.py build 后传入独立的日志名重算，强制分支仅在离线检查使用，W/witness 中 cached 与 expanded 是含缓存和逐条重建的报价。examples3.py examples supply extreme 生成读得出的轨迹。independent3.py 使用独立的原始分数、供体汇总和抽样代码。archive3.py seal、check、pack、index 分别对应封存、回读、轻件打包和暂存核对。

6. risks3.py 读取长尾和阶段哨兵值，重抽 F 相对 U 的区间。post3.py 在已结束计分后的两个公开分歧点重新定价，只做单步诊断。SETUP 的 I 删除库存差异，V 删除转化差异。STAGE 记录任意报价超过百万或出现超大敌血的决策，SLOW 记录至少一遍超出 20 倍的入口。

## 表的含义

DUAL 与 PIN 是无限生命累计实付，值越小越好。PIN-FIXED 的误差列是按到达质量加权累计的差值绝对误差。PAIRS 为旧同底牌构筑，D 为签名偏差。RUNS 记录全部先导配置的进入与复演，开发原先导复用于 screen 时标明对应臂，不将重复材料增加样本量。CONDITIONS 中 u=0 是 T 首选，f 和 t 为原 T 菜单下标，SWITCH 的 f 则为这三项中的局部下标。PAIRED 与 PAIR-GAP 按同一条件的生命差计。REVEALS 中 > 后面为目标零基序号。TRACES 的下一手列为各手最优组合的预测剩余代价，路径用每次揭晓第一个分支展开，完整分叉在原件。MIGRATION 从真实终局生命计算，FT、FU、FA 均为 F 减对手。WEIGHTED 的 base 是各对手，win 为比例差。ACTIVITY、SUBGROUPS、DIVERGE、EXTREMES 和 PARTS 仅作分析，不能替代预设主效果。
