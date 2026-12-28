# 本地复现和版本定位

所有路径相对于 sts2-rep。离线任务在 Windows 上进行，使用 Python 3 与 rustc。运行 Python 时开启断言、禁止写入 pyc。原任务书在外部证据 kit 目录。研究的起点和结束上限分别为本机 2026 年 12 月 28 日 00:11:28.686 和 10:11:28.686，UTC+8。重启和调试计入同一窗口。

## 不调用游戏或模型

随交接包解压的三个顶层目录中，docs 和 experiments 沿用仓库相对路径，public 只装与身份分存的诊断节点。下列命令的前两条 Python 调用也可直接在仓库运行。仅需标准库，建议 Python 3.11 或更高版本。

```powershell
$p = 'experiments/combat-tree-2-night'
$doc = 'docs/combat-tree-2-night'
python -B -X utf8 "$p/light2.py" $doc
python -B -X utf8 "$p/nodeview.py" "$doc/NODES.jsonl"
python -B -X utf8 "$p/nodeview.py" public/TREE2.public.jsonl.gz
```

逐项配对可查 [数学](TRANSFER-PAIRS.csv)、[原生](PHYSICAL-DETAIL.csv)、[北组](NORTH-DETAIL.csv)、[南组](SOUTH-DETAIL.csv)。[节点说明](NODES.md)描述 265 个节点的输入和标签分界。交接包没有训练数据授权，不含二进制、模型、原生身份表或历史资产。

## 原工作区的只读复跑

需要同级 sts2-assets 保留完整来源关系。新开 PowerShell，保持 TREE2_RUN 未设置。下列命令从本地历史读取，分别检查 7 条普通战策略、指定条件、两次完整原生轨迹的逐次公开决策、独立树和节点、最终字节清单。只重放公开决策时不重新抽取原生入口。

```powershell
$p = 'experiments/combat-tree-2-night'
$d = '../sts2-assets/experiment-logs/combat-tree-2-night/run01'
$m = '../sts2-assets/experiment-logs/combat-nnue-2/run01/enhancedNet/PC.bin'
python -B -X utf8 "$p/replay2.py" run 4
python -B -X utf8 "$p/replay2.py" run 21458 E58,Rotate 3 rc30
python -B -X utf8 "$p/replay2.py" boss north 46_8 Tree
python -B -X utf8 "$p/replay2.py" boss south 59_7 Press
$tree = Get-ChildItem -LiteralPath "$d/cold/raw" -Filter '*.gz' | Select-Object -First 1
python -B -X utf8 "$p/puretree.py" $tree.FullName
python -B -X utf8 "$p/nodeview.py" "$d/taste/public.jsonl.gz" --engine "$d/v32/full.exe" --model $m --iterations first
python -B -X utf8 "$p/matron_report.py" verify mat-pass/Leaf,mat-pass/Press,mat-pass/Rotate
python -B -X utf8 "$p/matron_bound.py" verify
python -B -X utf8 "$p/matron_late.py" result verify
python -B -X utf8 "$p/matron_integrity.py" verify
python -B -X utf8 "$p/matron_sight.py" verify
python -B -X utf8 "$p/matron_swap.py" solve mat-swap verify
python -B -X utf8 "$p/seal2.py" verify
git log -1 --format=%H -- docs/combat-tree-2-night/RECEIPT.json
```

run 的参数依次为固定面板 rank、英文逗号分隔的策略、执行条件编号 0 至 31、编译标签。缺省 G1,W0,D1,E24,E58,E100,Rotate，条件 0，v30。G1 和 W0 各自有原来的菜单语义。r 使用 SOLVE-8 的服务，由 anchorbatch2.py 做补充核价。P 是独立的原生 W-safe 192。两者没有作为数学树内部的估价开关。boss 可用的 key 取自各组成功的完整轨迹，显式拒绝隔离项。末尾 Git 命令用此版新增回执定位本地提交。

## 重新编译

[RECIPES](RECIPES.csv)给出实际冻结的 22 套选项。源码在本机研究目录外逐版生成，按源文件校验。可执行文件带生成环境信息，保留原程序的摘要供核对。以下例子创建另一个未使用的编译目录，运行后恢复环境变量。不要在原运行目录重建。需保留原素材、先前研究代码、Rust 及链接工具链，盘余大于 100 GB。

```powershell
$p = 'experiments/combat-tree-2-night'
$env:TREE2_RUN = 'rebuild' + [guid]::NewGuid().ToString('N')
try {
    python -B -X utf8 "$p/replay2.py" rebuild v30 check30
} finally {
    Remove-Item -LiteralPath Env:TREE2_RUN
}
```

本轮实际重建标签 rc30。v30 原搜索、规则和观察端源码与重建一致，58 项测试通过，并用迁移条件 21458 的两条线验证。W/H 专版的布局与旧测试兼容性另见 [AUDIT](AUDIT.md)，不能根据局部重建通过宣称所有版本通过。

## 实验记录的读取顺序

1. tnenv、baseline、checkpor 等先查历史来源和菜单，acquire 与 registry 检查角色。旧开发根上的小域、逐层、重开与预算试验见 [PILOT](PILOT.md)、[ORACLE](ORACLE.md)、[FULL](FULL.md)、[SELECTION](SELECTION.md)、[LADDER](LADDER.md)。PANEL-ACCESS-1 v2 的 Weak 和 Normal 可用角色以 [DOMAIN](DOMAIN.md) 为准。精英和首领另由 [REACH](REACH.md) 说明。
2. 普通战先导后先锁 autumn/selection.json，再以 transfer2 lock 固定 transfer.json。play solo、solo、play live、play batch、combined 分开运行。passage2 stage 1 与 ordinary 读出深度。后续交换首段、核对 r、索引修复及降费专项不改原组。详见 [TRANSFER](TRANSFER.md)。
3. north2 和 south2 的 lock 在各自供体采集前完成。其 database、原生控制与 report 使用各自的 lock.json。原失败不由后门接打，后续另开目录。补测见 [INVENTORY](INVENTORY.md)，其中含具体版本选择和入口汇总顺序。
4. 59_7 使用 ml5 的 22 档，oracle 和 both 分开，mat2a、mat2p 交叉验证。matron_eval 完整策略按回合保留有序请求哈希和报价，可续接。ml6 测界时，Press、Rotate 复用前七回合，Leaf 复用已有全程。Long 用 mat-long，再以 mat-late 沿用前七回合收紧。ml8 诊断失去胜率的具体动作，ml9 补齐 Leaf 的第四回合。matron_four 检查同一手牌上的各预算，matron_shift、matron_swap 复用两条全程策略，按完全相同的公开状态汇总。matron_cash 的 mat-cash 与 mat-perfect 各自重查只换第七回合并交还 Press 的条件策略，前者有界，后者不省略可胜分支。matron_sight 检查第七回合正反例。见 [MATRON](MATRON.md)。
5. 运行时每次 job.py 后接脚本主名和实参。外部 jobs 目录按时间保留当次参数、历时、限额、退出码、资源。可用下列命令查看实际顺序。它含失败尝试和早期脚本版本，不能在已封存目录直接重跑整份清单。全量试验需要重新指定独立研究身份、预算、输出位置与预锁定文件。封存后的阅读和逐根复现无此要求。

```powershell
Get-ChildItem -LiteralPath "$d/jobs" -Filter '*.json' |
    Sort-Object Name |
    ForEach-Object { Get-Content -Raw -LiteralPath $_.FullName | ConvertFrom-Json } |
    Select-Object at,elapsed,result,@{Name='command';Expression={$_.args -join ' '}}
```

[回执](RECEIPT.json)记录输入、脚本、轻量文档和外部重件的文件数量与清单哈希。独立读者的统计见 [AUDIT](AUDIT.md)。
