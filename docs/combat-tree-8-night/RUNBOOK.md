# TREE-8 NIGHT 复现与交接

从 [五项结论](REPORT.md) 进入。[开发选择](SELECTION.md)、[候选版](CANDIDATE.md)、[证据角色](AUDIT.md)、[冻结记录](BINDINGS.json) 和 [封存记录](SEAL.json) 分别描述开发过程、策略、独立核验、运行时绑定和最终文件摘要。

## 最短读回路径

在 sts2-rep 根目录打开 PowerShell。此处及下文的 u 是源码目录，d 是轻量报告，home8 是本机私有交付目录。Python 3.10 以上，保持断言开启。实测环境为 Windows、Python 3.10.11、orjson 3.11.9、NumPy 2.2.6。

```powershell
$u = 'experiments/combat-tree-8-night'
$d = 'docs/combat-tree-8-night'
$home8 = '../sts2-assets/experiment-logs/combat-tree-8-night'
$run8 = "$home8/run01"
$bundle = "$home8/COMBAT-TREE-8-NIGHT-HANDOFF.zip"
Get-FileHash -LiteralPath $bundle -Algorithm SHA256
Get-Content -LiteralPath "$home8/COMBAT-TREE-8-NIGHT-HANDOFF.sha256"
python -B -X utf8 "$u/lightcheck8.py" $bundle
python -B -X utf8 "$u/lightcheck8.py"
```

lightcheck8 只需 Python 标准库。指定 ZIP 时不解压，逐文件核对 SHA256SUMS，并从逐场表重算分母、差值、胜负翻转、共同存活成本、自然局与第二轮未决。无参数时读取源码旁边的轻表。它能验证表间自洽性，不能替代原生动作证明。仅有 ZIP 的读者也可以将两个目录解压到同一空目录，在该目录运行无参数命令。

本机可继续检查历史输入、完整封存和两条通关。全部命令只读。

```powershell
python -B -X utf8 "$u/sourcecheck8.py"
python -B -X utf8 "$u/seal8night.py" check --full
python -B -X utf8 "$u/playback8.py" T 0
python -B -X utf8 "$u/playback8.py" K 4 --actions
```

* sourcecheck8 从 H2、NNUE-5 和当前十个 Rust 源文件在内存重建构建输入。核对 103 个基础文件、964 个规则文件、15 个新增文件、两个构建回执、E58 及局外权重。118 个展开文件按相对路径排序后的摘要表哈希为 c56444c51f4849c3334fd0cfb3ad989c24eba04f64c7793e4bf0979909db80ee。失败的初版 collect.rs 单独保留。修订后的实际输入哈希为 177e87212e10689315537e374fed3bad2e2c75470a725356186c4fa33dc84b03。
* seal8night 的 check 核对轻文件、凭据、原版锁定清单和关键私有件。加 --full 后逐文件流式核验整个 run01。封存清单自身由 SEAL.json 记录摘要，不递归地将自己的哈希写入自身。ZIP 仅交付两个轻量目录和校验表。它不含私有世界、隐藏材料、逐步大日志、模型或二进制。
* playback8 仅接受 [T 0](REPLAY_T.csv) 和 [K 4](REPLAY_K.csv)。默认逐动作核对本地轨迹、入口、实际结算、实付、物品和通关回执。--actions 可打印公开动作。若接电、可用磁盘超过 100 GB 且可用内存至少 4 GB，可另加 --g3，使用原 G3 逐战对已记录的前缀和动作做原生重放。它不调用决策器、不发放新世界、不写入封存。收尾期实测默认读回和动作输出。受磁盘保护限制，新增 --g3 入口未在本次收尾运行。

## 版本和原始构建

源码入口在 experiments/combat-tree-8-night 下。两幕桥接用 relay2，原生战斗树用 dune1。P2 的局外配置为 configs/rep-outer-official.json。固定战 P 使用 W-safe 192，自然对照 P2 使用 ALL96-26121911。对照与研究版始终分离。严禁把短测试脚本的默认参数当成冻结参数。完整开关取 BINDINGS.json 的 freeze.cells 和 freeze.natural_config。

|组成|原始依赖及入口|
|---|---|
|两幕宿主|combat-kernel-2/run01/build/h2/source，make8.relay 给隔离副本的 collect.rs 增加战斗回调，编译 rep22_act2_1|
|原生转移|combat-por-2/run01/build/guarded/simulation，tree8.rs 进行可信步进和盲化，plans8.rs 处理候选和确定前缀|
|未来计算|future8.rs、hands8.rs、tactics8.rs、belt8.rs、sand8.rs、threat8.rs 负责抽样、选择性加深和续价|
|神经预筛|combat-nnue-5/run01/weights/a51/model.bin，leaf8.rs 调用保留的特征计算与报价，运行时以 T8_HORIZON_MODEL 指定|
|数学路径|math8.py、mathserver8.py、relaymath8.py 调用 TREE-2 NIGHT 的 v30 和 G₁、SOLVE-8 的 end8 和 Life|
|真实验证|verifyfight8.py、carrier8.py 和原生证据服务，G3 为 combat-optimal-5/run01/build/g3/lab.exe|

表内历史任务名路径均相对于 sts2-assets/experiment-logs。原有 Windows GNU 稳定工具链及本地依赖源由 H2 的 meta.json 和私有 native 下的 build.json 固定。make8.py 以单独的 Cargo 输出和缓存构建。第一次失败的启动器以及各开发版本保存在同一私有命名空间，不参与版本拼接。

下面为**独立重建**示例。只读使用封存后的展开源码。在未来获准的隔离目录指定一个尚不存在的绝对路径 TREE8_REBUILD，使用本机原工具链及已有本地依赖。命令不会取新世界。当前机器上依赖路径写在原 Cargo.toml 和 local.toml，换机需要还原这些本地路径。二进制按封存哈希识别，重新编译品须另行核验，不覆盖原件。

```powershell
$dest = $env:TREE8_REBUILD
if (-not $dest -or -not [System.IO.Path]::IsPathRooted($dest) -or (Test-Path -LiteralPath $dest)) { throw 'Need a new absolute build path' }
$work = (New-Item -ItemType Directory -Path $dest -ErrorAction Stop).FullName
$build = Get-Content -Raw -Encoding UTF8 -LiteralPath "$run8/native/dune1/build.json" | ConvertFrom-Json
$cargo = $build.args[0]
$tool = Split-Path -Parent $cargo
$env:PATH = $tool + [System.IO.Path]::PathSeparator + $env:PATH
$env:CARGO_HOME = Join-Path $work 'cargo-home'
$env:CARGO_TARGET_DIR = Join-Path $work 'target'
$env:CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER = (Get-ChildItem -LiteralPath (Split-Path -Parent $tool) -Filter '*gcc.exe' -Recurse -File | Select-Object -First 1).FullName
Copy-Item -LiteralPath "$run8/native/source" -Destination "$work/source" -Recurse -ErrorAction Stop
foreach ($bin in 'rep22_act2_1','tree8') {
    & $cargo --config $build.args[2] build --offline --locked --release -j 4 --features rep3-probe --bin $bin --manifest-path "$work/source/Cargo.toml"
    if ($LASTEXITCODE -ne 0) { throw "Compile failed for $bin" }
}
```

**执行与重建分离。** 冻结入口通过 carrier8.attach 连接正式局外控制器副本，relaymath8.Mixed 在首次战斗观测上按公开条件分流，run8.fresh 对每一步核对公开键。T 取 natural_config.T，K 取 natural_config.K。固定战独立调用 blind8.Engines，比较 K 与 R 时两边只改 event 的 3 和 4。U 统一三回合。重新开展开发必须使用独立输出命名空间、按新任务登记和计时。当前 run01 有封存保护，不能把演示或复测写回它。

## 本次生产顺序

下表是既有回执的对应关系，供复核程序与输入。它不构成再次发放这些试验的许可。原单次生产由 python -B -X utf8 -u experiments/combat-tree-8-night/job8.py 后接下列参数调用，非盲开发的完整参数和退出状态见 [JOBS.csv](JOBS.csv)。早期的 build8 和 proof8 后来分别整理为 make8 和 verifyfight8。

|环节|实际入口和参数|
|---|---|
|登记及来源|night8.py、register8、plan8、p2batch8 fixed 0 512 5|
|最终构建|build8 relay2、make8 dune1|
|开发穿行|candidate8 dune1 dress1 dilemma1 3 16、config8 propose dune1 candidate1 dress1 E|
|红队与自然预演|preflight8 bench dune1 red1 candidate1、preflight8 hidden dune1 red1 candidate1 16、config8 rollout candidate1 rehearsal 16 64|
|冻结|config8 freeze candidate1 red1 rehearsal core 128|
|原板校验和分配|panelcheck8 check、blind8 allocate、panelcheck8 bindings|
|正式实走|blind8 run 0 100000 7400、natural8 run 0 128 4750。上界 100000 仅对已锁定清单切片，实际 2,304 个入口|
|首段复价|counter8night primary U K 4 64 5 3880 锁定，pricepool8 primary U K 4 64 5 3880 完成同一计划。targetcheck8 创建第二轮 R 与 K 的计划并在磁盘保护时中断|
|计分与复核|只读原始证据的 postjob8 运行 book8、journey8、expose8、freport8、statread8、diverge8、decisions8、summary8、conclusion8、report8、tracecheck8、priorityaudit8 和 reversals8|
|封存|全部写入者退出后，seal8night.py close 一次，随后核对全部文件与 ZIP，再作本地轻量提交|

### 私有件索引

* start.json、registry.json、plan.json、freeze.json、allocation.json 对应基点、身份、协议、冻结与正式分配。reserved.json 和 jobs 位于 run01 的上一级。
* fixed 下按臂和入口保存物理回执，issued 下登记发放。ledger 只供计分。eb 保存原板的 FULL 表和合同计分。natural 下按臂和四位序号保存自然世界。文件属于评测证据，不作新训练标签。
* reprices 下 primary 和 targeted 各有单独的 plan.json。每个案例 fNNN 下每 8 个条件一个 bNNN.gz。TARGETED_STATUS.csv 包含未完成分母，compact.gz 只含完整案例。
* 私有 review 目录是磁盘读回与反例检查。work 的 paths2.gz 是分歧字段修正后的证据。开发失败和更新中断见 incidents，磁盘中断见 post/stop.json。
* 代码、原始证据和轻表的 SHA-256 由 closed.json 逐项登记。Git 提交只含本轮源码与轻表。封存必须在提交之前完成，SEAL.json 中 base 指提交前研究基点，实际交付提交可查本地 Git 记录。
