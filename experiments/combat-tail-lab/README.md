# 战损允差与廉价续策实验

[研究报告](../../docs/combat-tail-lab/README.md) · [数学说明](../../docs/combat-tail-lab/METHOD.md)

开发研究基点为 3020494ef73272f0a92622a038e923388bf17331。原规则库、SOLVE-8 的封存、固定开发面板授权以及同机离线编译链不变。原约束中的 10 小时已随上一任务结束。本实验使用自己的进程树、监测记录和输出目录。全程只读旧输入，不运行上次限时调度器。无网络依赖。

## 复算

从 sts2-rep 根在 Windows 上用 Python 3.10 执行。保留证据时只使用新的输出标签。下例复核已封存档时，读取本地资产库 `experiment-logs/combat-tail-lab`。重建时若 public.gz 已存在，必须完全相同。构建文件位于本实验自己的 target 目录。运行下一项前等待上一个命令成功退出。

```powershell
$lab = 'experiments/combat-tail-lab/supervise.py'
python -B $lab panel
python -B $lab build test
python -B $lab study sampleNew 2,48,63 3 18000 42000 80 2 compact
python -B $lab settle check sample sampleNew=3
python -B $lab inspect_lab sampleCold sampleNew 2,48 3
```

* panel 通过 load_dev、require_dev、final_admit8 和冻结的 end8 服务重新生成 240 个适用根。使用封存 256 根的全部合格入口，保留 16 个有限生命入口的排除记录。study 在每次运行核对权限与 public.gz 指纹，传给 Rust 的只有公开整数表、当前状态、公开首段和预算参数。
* study 的参数顺序为新标签、分组或 j 列表、级别列表、显式决策点上限、下界状态额度、最多修补次数、提议器样式和审计模式。样式默认 2，模式默认 both。上界用每根独立的新进程。原 r 首段已在 panel 重算，表中耗时不计该步骤或进程启动。修补调用 r 的额外时间计入。看不到完整上界时不启动下界搜索。单个揭示物理票数在可识别时最多 180000，具体后继最多 4096 个，累计具体后继受决策额度的 32 倍约束。构造失败保留已完成工作量。
* 0 为普通逐分支计价，1 只允许免费斩杀，2 可先付血再修复，3 在 2 的基础上使用全局 0.5 HP 收尾预留。四种模式的根证书都要求 2 HP。both 复算分组与物理子集，compact 对有收尾脚本的节点只做组合复核。两种模式下，显式下界都要逐合法动作验证。
* 单个 .gz 为一个根的一次运行。plan、lower、repair、verify 分别记录初价、下界、修补和复核。金额字段的整数单位为 10⁻⁹ HP，精确期望用分数，耗时单位为纳秒。具体列由 [settle.py](settle.py) 和 [ledger.py](ledger.py) 解码。N 行包含局面指纹、显式出牌、付款、概率分母和子边，R 行包含按意图与牌类数量选择的收尾脚本。指纹只用来定位，求解器和物理审计逐一使用完整状态，子样本冷读拒绝指纹歧义。
* build.rs 只从上轮驱动读出原有协议、提议逻辑和经过全动作检查的下界模块，在 Cargo 的私有输出目录拼装。未改动上轮 Rust 项目。最终编译版增加组合核验，旧档的 witness 逐行对比，不要求纳秒耗时相同。

## 主对照与复核命令

```powershell
python -B $lab study exFull known,hard 0,1 18000 42000 0
python -B $lab study exPost known,hard 2 18000 42000 80
python -B $lab study exBank known,hard 3 18000 42000 80
python -B $lab study exRest extra 3 18000 42000 80
python -B $lab settle check sample exFull=01 exPost=2 exBank=3 exRest=3
python -B $lab settle compact exSymbols exBank exRest
```

既有档名依次为 compareC、seriesC、bankD、extraD。再次核对已存记录只需 `python -B $lab settle check sample compareC=01 seriesC=2 bankD=3 extraD=3`。费用和脚本需要同版规则与相同初态。独立的保留集、真实战斗重打、模型、正式策略、BV9 与 XL 不在实验范围内。

## 同预算对照和追加诊断

主对照各组最多 80 次修补。上界未构造成功或初次就过线的入口，修补循环必然运行零次，故复用 compareC 中这两类记录。对其余根重跑。重新实验可直接指定 all，下面首行完整覆盖逐分支和零伤版，可免去分批复用。其余行给出定向深算和交叉验证的示例，含最后一行的双核验。

```powershell
python -B $lab study exControl all 0,1 18000 42000 80
python -B $lab study exDepth 17,199,244,10,11,31,54,46,8,15 3 54000 180000 144
python -B $lab study exChallenge 46 0,1 54000 180000 144
python -B $lab settle lower exFloor exBank exRest exDepth
python -B $lab settle compact exAgain exBank exRest exDepth
python -B $lab inspect_lab exCold exBank 2,5,9,26,30,48,51,94,105,119,186,244 3
python -B $lab study exCheck 2,5,17,36,41,48,63,108,171,244 3 18000 42000 80
```

下列命令使用本机已保存的原始批次。check 只读原始结果，重算有理数账本。replay 对七个指定根重新请求冻结服务的原下界参数。publish 只读原始已汇总表和原始凭据，复建公开的逐入口结果、配对与摘要，已有文件必须逐字节相同。seal 检查封存时的原始存档和提交文件，不检查以后新增的试验批次。

```powershell
python -B $lab settle check sample extraD=3 depthD=3 fairE=1 checkE=3
python -B $lab settle check sample addE=01 challengeE=01 restE=1
python -B $lab settle check sample replayE=1 fullE=0
python -B $lab settle replay exFloorAgain
python -B experiments/combat-tail-lab/publish.py
python -B experiments/combat-tail-lab/seal.py
```

归档输入中，fairE 记录原比较组零伤版初价超线的 11 个入口，addE 为 extraD 通过的 13 个入口，restE 为其余 139 个。replayE 将 restE 新过线的两个入口改为双核验，完整脚本逐行相同。fullE 覆盖原比较组逐分支初价超线的 11 个入口和 restE 的 139 个入口。depthD、challengeE、checkE 为定向诊断。proto、auditA、tryB 为早期开发记录，未计入正式对照表。不同归档构建的原始二进制指纹见 RECEIPT.json。
