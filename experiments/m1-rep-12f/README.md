# REP-12F 实验合同与复现入口

起点为 `research/m1-rep-9d2a@d317003`。`protocol.json` 固定原生引擎、旧 C 评价器、U5313、B-XL@32000、局外 REP-5、12C、P10 和 R64 的资产身份与种子区间。REP-12D 剩余 3,072 世界保持封存。账本里的资产路径相对于仓库同级的 `sts2-assets`，每份可引用资产包含 SHA-256 和大小。

## 策略合同

| 臂 | 搜索器 | 完整 C 的评分 |
| --- | --- | --- |
| A | 冻结 12A.1，32 转移 | 原大规模评价器 |
| B | 冻结 12A.1，32 转移 | 原评价器加读取完整原始公开状态的残差 |
| C | 同一 12A.1 搜索逻辑，32 转移 | 原评价器加读取完整原始公开状态和选择性机制包的残差 |
| O48/O64/O96 | 同一开放搜索，分别 48/64/96 转移 | 原大规模评价器 |
| 12C/P10 | 各自冻结版，32 次常规搜索转移 | 各自冻结的 α=0.1 预演插值 |

A/B/C 用同一个参考 C 要求、随机屏障、真实终局分值、实际执行和候选平局规则。C 的机制包在候选生成结束后独立计算。推理阶段保留不可部署的评分诊断，实际路线由既有原生部署约束决定。

## 预演合同

每个非终局 C 从自己的一份经公开化处理的副本开始，在原生回合开始的抽牌前插桩处获取请求抽牌数。保留牌及到达的已知置顶、置底优先确定。未知中间牌堆和可能洗回的弃牌堆各按无放回抽样计算卡牌至少可得一张的概率。预算最多四种公开牌形与八个目标分支。保留和确定取得、可得概率与公开机制幅度共同决定资源优先级。

原生零抽牌回合开始尾部用于获得共享准备状态。将条件下的一张牌放入手牌，按原生合法菜单选目标，实打一张牌并停在单牌结算处。玩家和逐敌人的机制变化相对于共享准备状态。牌区变化扣除条件置入动作。复杂抽牌、随机效果、待选、启动中止、产生新实体及未试打目标均带独立记录或掩码。所用概率基于一次基础抽牌请求与原生公开牌区，插入近似省略同抽其他牌和抽牌触发。它会影响费用、可执行性及效果的估计范围。

## 重放与学习

- REP-12A 原训练、开发和独立自然 C 分区互斥。源文件逐分片校验。历史动作带、已决战斗结算 HP/胜负及所有纳入训练的公开 C 经原生核验。
- 原档案有可追溯的早期公开投影差异时，使用同一状态的旧投影核验档案后，将原生现行投影同时交给 A/B/C。任何其他差异中止该分片。
- B/C 采用同一 102,529 参数结构、同一初始权重、同一损失、抽样序列、数据和步数。B 的附加槽位为真实原始卡牌和玩家/敌人机制特征。C 的对应槽位来自未来卡形、条件试打和每个受影响敌人。两臂都接收原始完整公开实体和牌区编码。
- 用实际 U5313 结算 HP 学习有符号残差，两个末层初始为零。开发集最小 RMSE 选各自检查点。4,096 场仅作冒烟。用两个残差臂开发最佳 RMSE 的均值选择双方共用的主规模。
- 同菜单评测每条路线均强制执行物理前缀，再用冻结 U5313 真实续战。单次续战目标用于诊断，受随机方差和续策限制。实际战斗面板核验被部署路线的动作和完整 C，以及整场战斗结算与药水记录。
- 整幕门槛在模型选择时封存。C 相对 B 的实际配对结算 HP 至少 +0.20，95% 区间下界至少 −0.05。C 相对 A 的 HP 区间下界至少 −0.10、胜率点估计至多降低 1 个百分点。共同可部署候选中 C 相对 B 的真实续战 HP 点估计至少为零，且距离归档预留阶段至少还有 20 分钟。门槛全部满足后使用 1,024 个此前未打开的共同世界。

## 可复现命令

在仓库根目录使用 Windows PowerShell、已安装的 Python/Torch 与 Rust 工具链。每次复现实验用新标识和当前带时区的起始时间，保护本轮正式制品。

```powershell
$env:REP12F_REPRO_ID = 'recheck'
$env:REP12F_REPRO_START = (Get-Date -Format o)
python -X utf8 engine/FutureValue/host.py build
python -X utf8 engine/FutureValue/host.py produce gate
python -X utf8 engine/FutureValue/host.py produce train 4096
python -X utf8 engine/FutureValue/host.py produce dev
python -X utf8 engine/FutureValue/host.py produce confirm
python -X utf8 engine/FutureValue/host.py fit 4096
python -X utf8 engine/FutureValue/host.py produce train 16384
python -X utf8 engine/FutureValue/host.py fit 16384
python -X utf8 engine/FutureValue/host.py produce train 65536
python -X utf8 engine/FutureValue/host.py fit 65536
python -X utf8 engine/FutureValue/host.py evaluate gate
python -X utf8 engine/FutureValue/host.py evaluate witness
python -X utf8 engine/FutureValue/host.py evaluate encoder
python -X utf8 engine/FutureValue/host.py evaluate select
python -X utf8 engine/FutureValue/host.py evaluate natural
python -X utf8 engine/FutureValue/host.py evaluate ranks
python -X utf8 engine/FutureValue/host.py evaluate history
python -X utf8 engine/FutureValue/host.py evaluate cost
python -X utf8 engine/FutureValue/host.py evaluate battle
python -X utf8 engine/FutureValue/host.py evaluate legacy
python -X utf8 engine/FutureValue/host.py evaluate merge
python -X utf8 engine/FutureValue/host.py evaluate act
python -X utf8 engine/FutureValue/report.py
```

大规模出牌包按原始分片保存。训练恢复时使用原路径与原合同，包括优化器、随机采样器、已呈现名单和模型。正式成本面板从空目录运行。监督器用 Windows Job 统计并回收全部子进程，保留开发截止和最后 30 分钟核验窗口。未达开发信号门槛时，整幕入口只产生封存决定。

学习曲线的数值源为 `train-*.json`。使用安装 ReportLab 的 Python 执行 `python -X utf8 engine/FutureValue/figures.py` 可复现 SVG。
