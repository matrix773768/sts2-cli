# 第一幕精英与 Boss 固定战使用说明

## 用途与位置

固定面板只用于冻结版本的评测。开发从 [TREE-2 回归索引](REGRESSION.csv) 开始。旧索引只给已公开的历史键、房型、遭遇、组别和用途，私有映射在本机 `regression.json`。沿用 TREE-2 原权限，44_6 禁用。该供体文件中的其余 3 个旧键仅核了历史公开表、原始文件摘要与绑定关系，未反序列化该档案。旧 189 项未重跑，不能当作新验收。

在 Windows 主工作区 `sts2-rep` 根目录运行。保留平级任务包目录 `COMBAT-A1-EB-PANEL-1` 和原生资产库 `sts2-assets`。本轮使用系统 Python 3.10.11、orjson 和项目已有依赖，启用断言。发布包不含私有战斗、原生可执行文件和模型。任务包 SHA-256 与各个程序和数据摘要见 [面板回执](PANEL.json) 和 [封存回执](SEAL.json)。

~~~powershell
$Panel = 'experiments/combat-a1-eb-panel-1'
$Docs = 'docs/combat-a1-eb-panel-1'
$Kit = (Resolve-Path '../COMBAT-A1-EB-PANEL-1').Path
$Vault = (Resolve-Path '../sts2-assets/experiment-logs/combat-a1-eb-panel-1/run01').Path
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
python -B -X utf8 "$Panel/verify1.py"
python -B -X utf8 "$Panel/restore1.py" B201-001
~~~

第一条 Python 命令只读核对封存目录、源码、摘要和私有记录。第二条仅恢复首帧，输出匹配标志及分项毫秒。它使用本机 G3 的新进程，不运行 P，不读基准战果。任一命令非零退出均须先排查，中途不可换槽。若从归档恢复源码，保持字节、换行和同级目录布局。命令不要求将 Git 回拨到研究基点。

## 可信恢复端与决策端

1. 先冻结策略、软件、权重、限额、回退办法及使用的档位。在新的本机私有目录记录版本和逐场证据。不要向本面板目录追加文件。
2. 可信宿主从已校验的 `PANEL.json` 取得清单摘要，调用 `restore1.load_locked(expected)` 一次，随后对每个槽调用 `restore1.trusted_entry(bundle, slot)`。内部通过 `eb_native.restore` 校验 `donor_files[index]`，按 `index,k` 唯一定位记录，再查首帧、主身份和前缀摘要。只做恢复验证时可以调用 `restore1.request(bundle[-1], record)`。本机 Windows G3 文件摘要已固定。
3. 真正决策须在原生宿主中按记录的 `prefix` 恢复战斗，像 TREE-2 的 `poentry.battle` 一样从第一次玩家决策开始。对当前公开状态和合法动作建立白名单。整条记录、种子、供体、槽号、前缀、隐藏顺序、未来意图、实际战果、证明、时钟均留在可信端。原生程序按各臂实际动作消费随机流，分歧后不得强制同步抽牌。若使用额外随机键，先在物理入口内聚合，不扩充供体数。
4. 每条轨迹独立恢复，做完整原生验证，保留参考证据并从磁盘独立读回。只有本臂完全接管且通过 FULL 的行能标为纯策略 FULL。单列不支持、回退、超限、未决和崩溃。若另评混合策略，冻结独立臂名和回退条件，同时报告回退次数。禁止跨版本补行或将基准轨迹用作训练标签。
5. 使用 `TIERS.csv` 的 8、16、32、64 档时，每类取登记排名的前 q 个。小档均嵌套。若在前缀上调参，标记所有同源供体已暴露，包含其余槽位。此后不能把整板宣称为全新盲验。

## 配对计分

CSV 使用 UTF-8，下列列名与顺序固定。

~~~text
panel,slot,public,arm,status,won,settled,paid,drink,discard,whole_ns,receipt
~~~

`panel` 为原始清单 SHA-256，`public` 为完整公开首帧 SHA-256，`receipt` 为该臂私有证据文件 SHA-256。胜负填 1 或 0，死亡结算 HP 为 0。逐动作累计原生实付，包含自损，治疗不能回减既付损伤。饮用和弃药分开。整战在线时间含决策及交互，不含独立复核。非 FULL 保留身份和原因，数值可空。计分检查字段及关联，证据真实性仍须运行方另验。

只读复算 P 汇总可用下列命令，可附加 `--quota 8` 等指定前缀。原包 ebscore.py 的命令行在检查 P 臂时把字典键当作行读取，会触发 TypeError。本轮的 score1.py 和 pair1.py 直接调用原包的计分函数，前者检查实际行值，后者另核对覆盖范围。请使用下面的入口。

~~~powershell
python -B -X utf8 "$Panel/score1.py" "$Vault/manifest.json" "$Vault/P.csv"
~~~

以后在新任务中，把 `$Run` 设为该任务独立的私有结果目录，放入同机交错重测的 P 和新臂 CSV。只作历史对照可改用 `$Vault/P.csv`，历史耗时只供排期。结果文件应为新路径。

~~~powershell
python -B -X utf8 "$Panel/pair1.py" "$Vault/manifest.json" "$Run/P.csv" "$Run/new.csv" --out "$Run/pairs.json"
python -B -X utf8 "$Panel/pair1.py" "$Vault/manifest.json" "$Run/P.csv" "$Run/new.csv" --quota 8 --out "$Run/pairs-q8.json"
~~~

包装器核对固定清单，支持全量表或指定档位的表。覆盖不齐时返回 `rankable=false` 和按房型与遭遇的状态计数，暂停排名。完整配对调用原包 `ebscore.pair`，补充共同生还的用药、弃药差以及超过 20 倍的全部槽号。用药和弃药差、结算 HP 差、胜率百分点差均为新臂减 P，实付节省为 P 减新臂，仅限共同生还。按 master 整簇重抽 2,000 次，种子 271828，每次重算各遭遇均值再等权，报告精英、Boss 与全体的 95% 分位区间。重抽缺类的次数单列，有效抽样少于 95% 时不报区间。救回、丢胜、共同生还和共同死亡须同时查看。退化区间不能证明等效。

## 复现边界

生产过程有严格的单次登记与封存保护。请勿重跑 register、collect、freeze、reference 或 audit 覆盖原件。包内原生命令没有本轮补充来源、时间函数绑定和扩展登记结构，使用上述只读入口。原包的恢复函数和计分库保持原样。开发者可以独立运行两组离线测试。

~~~powershell
python -B -X utf8 "$Kit/test_ebpanel.py" -v
python -B -X utf8 "$Panel/test_panel1.py"
~~~
