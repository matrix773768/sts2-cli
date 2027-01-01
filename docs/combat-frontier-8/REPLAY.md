# 复核和重建

仅使用本地历史 DEV 授权范围。仓库为 `sts2-rep`，外置根为同级 `combat-frontier-8` 和 `sts2-assets/experiment-logs/combat-frontier-8/first`。下文 W、H 对应这两个根。轻包在同级 `CombatLab25/COMBAT-FRONTIER-8-LIGHT.zip`，旁有整包 SHA-256。轻包包含代码、表、锁、说明、内部校验清单，省去可执行文件、逐条件政策、轨迹和模型。

## 在封存现场只读核对

从仓库进入实验目录。使用与原机相同的 Windows、Python 3.10、NumPy、orjson、PyTorch、本地固定 Rust 工具链和已有 F2 至 F7 依赖。下列三行不需要跑游戏。

```powershell
Set-Location -LiteralPath experiments/combat-frontier-8
$env:PYTHONUTF8='1'
$env:PYTHONDONTWRITEBYTECODE='1'
$env:OMP_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
python -B archive8.py check
python -B archive8.py light
python -B ../../../combat-frontier-8/brief/f8_score.py ../../docs/combat-frontier-2b/SEAPUNK-PROOF.csv ../../docs/combat-frontier-8/LONG.csv --method D21
```

最后一个命令核对 M1 数值，须看 numeric_gate_only 和 stretch_numeric_only。新表的 method 为 D21，指本轮两手库存加一手主动过牌的配置。验证实现来源还需读 M_LOCK、EXTEND 和外置二进制摘要。不得把离线脚本导入决策进程。

## 重建执行顺序

只在独立副本按上述环境执行。以 F7 基点为 HEAD，加入轻包的实验源码。沿用原布局的只读历史依赖、下载目录中的原任务包。本轮两个输出根和 docs 下本轮机器表应尚不存在，两个新源码及文档目录内的 .gitattributes 保留。所有证据都用排他创建，禁止在已封存路径复跑。步骤说明列出研究成功路径，失败版和计时不是重建目标。每条命令确认退出码为零再进行下一条。

```powershell
python -B lab8.py
python -B build8.py proto
python -B native8.py prepare
python -B native8.py cal1
python -B price8.py pilot p1
python -B baseline8.py
python -B lock8.py
python -B windows8.py pinPilot
python -B windows8.py pins
python -B windows8.py window
python -B reach8.py lock
python -B reach8.py full long proto 4
python -B reach8.py compare ablate proto 4
python -B independent8.py 2
python -B costs8.py
python -B exchange8.py lock
python -B exchange8.py run
python -B native8.py labObs lab
python -B native8.py checkHead case
python -B teacher8.py test0
python -B roots8.py lock
python -B select8.py lab
python -B native8.py measure reserve
python -B select8.py reserve
python -B rank8.py pilotG lab 2 4 40000
python -B tickets8.py lock
python -B rank8.py fixed reserve 2 4 40000
python -B tickets8.py freeze
python -B tickets8.py T 0 2
python -B tickets8.py T 1 2
python -B tickets8.py T48
python -B tickets8.py F
python -B observe8.py T
python -B observe8.py T48
python -B observe8.py F
python -B local8.py
python -B bridge8.py
python -B twice8.py generate
python -B twice8.py proof
python -B deadline8.py exact
python -B join8.py testJoin
python -B round8.py lock
python -B round8.py pre small 0
python -B cold8.py precheck pre -
python -B round8.py forward confirm 0
python -B round8.py backward confirm 1
```

`select8.py` 在冻结的根选择规则上区分入口摘要和已执行前缀，避免同名字段相撞。`reach8.py` 直接使用延长后的全表规则，未要求重演已知失败。W 下 long 和 ablate 的分片分别带 .ok 记录，含请求哈希、结果哈希、精确期望和成本。W 下 fixed 为逐候选投影，paired 为独立配对结果，observed 为条件重放，generated 和 physical-head 为双头槌。forward 和 backward 按模式和入口保存原始收据。H 下 matches 存交错时钟和全部启动明细。后续冷核价命令见复核记录。机器上的时间、路径和锁定时间戳会随重建环境而改变。

## 冷复核与补充诊断

完成两个方向计时后再运行。两个冷复核分片可分进程同时执行。新时域对照、首手容量及个案诊断都不会回写决策。

```powershell
python -B cold8.py review forward backward 0 2
python -B cold8.py review forward backward 1 2
python -B casebook8.py
python -B mechanism8.py
python -B deadline8.py rare
python -B capacity8.py build
python -B capacity8.py run
python -B inventory8.py
python -B entity8.py
python -B isolation8.py math
python -B isolation8.py physical
python -B transplant8.py lock
python -B transplant8.py build
python -B transplant8.py run
python -B factor8.py
python -B aligned8.py
python -B settle8.py
python -B attribution8.py
python -B cross8.py
python -B archive8.py inputs
python -B archive8.py lint
```

W/review 保存每场的共享物理证明和每臂的独立收据。W/witness 另存 500 个承诺的见证及改选后的跟踪。W/return、factors、aligned 保存历史菜单的三轮报价。新增诊断可执行程序都从已核对的 Rust 源码拼入读取接口单独编译。旧 bring.exe 与原归档的逐项比对不一致时立即报错。

本轮归档使用 archive8.py 的 freeze、seal、check、pack、light、staged。前两步在独立复核完成后锁轻表、逐文件哈希重件并写入结束标记。随后禁止追加试验。包名固定且排他创建。在独立重建机上只读核对原包即可，没有必要重新向原包路径写入。

## 保护范围

没有使用未授权的 fixed、natural、reserve 或正式世界。代码中 reserve 是对 F7 已授权开发组的内部哈希留出，fixed 是本轮固定候选报价文件夹。历史研究材料仅作为依赖，历史原件不清理、不改写。不训练、不启动局外跑局、不替换正式策略，不推送、不晋级。BV9 保持停靠，XL 保持暂停。
