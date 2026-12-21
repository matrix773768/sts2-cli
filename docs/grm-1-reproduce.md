# GRM-1 复算与恢复

## 先区分三份材料

- 项目仓库 `sts2-rep/docs` 保存中文研究报告、曲线与本文。研究基点为 `900e8fcb866fe8257db5fc7a5505486d49b3adc3`。不改策略及历史实验。
- 同级 `GRM-1` 是工作与轻量封存目录。`GRM-1-light.zip` 位于工作目录旁，内含原始任务书与纪要、先导、预登记、输入字典、校验记录、代码、结果表、曲线和独立复算记录。解压后可离线打开 `REPORT.html`。校验清单只覆盖本次研究输出，包本身另有 SHA-256 回执。
- 同级 `sts2-assets/experiment-logs/grm-1/main` 是重资产目录。完整原生树、逐题预测、课表、模型、随机流和优化器均留在这里。每个根的原生与合成身份、牌实例、问题和所有前缀按同一块的行序关联。轻量包没有模型和逐题预测。

BV9 保留开工时的停靠现场。`parent.json` 记录只读证据，`start.json` 保存最近已确认的冻结点与实际状态。该项目不提供或调用 BV9 的恢复指令。

## 只读复验

以下指令以原始 `GRM-1` 为当前目录，使用 Windows PowerShell。任何目录解压轻量包后都可以运行第一行，全量验真需要原始目录结构。需要 Python 3.10 或兼容版本，不能关闭断言。

```powershell
python -B -X utf8 verify.py
python -B -X utf8 verify.py --full
python -B -X utf8 original/CHECK_QUERIES.py
python -B -X utf8 -c "from questions import checks; print(checks())"
python -B -X utf8 -c "import replicate; replicate.audit()"
```

后两行需要外置目录、NumPy 和 orjson。`replicate.audit` 从原始节点按终点剩余生命与净格挡重建主分母，再在查询列表中定位无前缀、未禁牌、格挡门槛 8 的活动态记录。直接读取五组 Small 输出，不导入主统计脚本，重算两端 MAE、差值和两套区间。已有同名回执只比较内容。`verify.py` 只读且不依赖项目代码。

## 文件如何关联

|路径|用途|
|---|---|
|`original/`、`parent.json`、`engine/`|交接原文及包内校验，父封存与原生版本，规则投影及版本证据|
|`pilot/`、`prelock.json`、`trainlock.json`|先导实测和选档，预登记的分区、预算、控制器及判据，训练实现与设备|
|`fields.json`、`panels.py`、`public.py`|机制词表、数值与关系、手牌模板分区和公开张量。`g` 依次用 S/F/A/E/D/R 表示力量、消耗格挡、消耗伤害、消耗抽牌、敏捷、自伤|
|外置 `index/NNNN.gz`、`data/NNNN/rows.gz`|同序根。每行依次为 uid、面板、虚拟位、族、来源、来源升级、层数、额外监听、角色、己方 HP、格挡、能量、敌 HP、敌格挡、手牌。手牌按 [牌名,升级位] 存，实例从 1 编号|
|`trees.gz`、`inputs.npy`|每根四棵树与四张公开视图。依次是来源关闭、活动、活动且能量加一、活动且焦点牌翻转升级。首节点起点，十进制路线由实例位组成，0 是空前缀。敌死自动终止，非终止节点可显式交棒|
|`tasks.npy`|窄面板按 [根,12 种练习,两次问答,22] 排列。前 10 列是查询，后 12 列是标签。重复两次的单题均分权重|
|`bank.gz`|宽面板每根有 query、answer、route、traces、optimal、witness。查询为视图、算子、格挡下限、伤害下限、禁用实例和五位补零前缀。算子 1 至 4 为执行、最大伤害、最大格挡、联合存在。实例 5 是交棒|
|`lessons/EE.npy`、同名 JSON|训练区按块号拼接的 0 基行号、0 基练习编号、预算覆盖位。附控制器历史指纹及分族决策。`coverage.py` 复演全表|
|`runs/臂-种子/EE.pt`、同名 JSON|00 为初值，01 至 40 为完整轮。内含 weights、optimizer、rng、cursor。JSON 记录文件 SHA、课表摘要、步数、损失、耗时与状态。`frozen.json` 关联全部回执|
|`predictions/臂-种子/NNNN.npy`|按深度、块内逐根顺序拼接的 query、12 个输出排列。Fixed 深度为 1/2/4，余为 1/2/4/8/16/32。Init 仅在 seen 区有记录。用同块各根 query 长度做前缀和可反查|
|`tables/`、`cases.json`|逐种子主表和区间、课程与剂量、诊断曲线、逐题与复盘、时延、恢复、冷载与负例。cases 保存两例牌面、见证和每步各合法分支的多深度读出|
|`runs.jsonl`、`audit.json`、`replicated.json`、`SEAL.json`|任务耗时与异常、全量倒序复核、主表复算、封存指纹|

`fields.json` 列明原生节点字段。标签和解码输出的 12 项依次为可行性或存在性、条件值、敌失血、格挡增量、命中、消耗、抽牌、能量变化、自身失血、力量变化、有效次数、触发。执行题只取事件通道。联合存在题只取概率。数值标签为 −1 代表没有可评真值，真实可行时即便模型误判不可行也计入 MAE。其余不适用头不作解释。末两次读出可能在训练范围外。

## 恢复边界和顺序

下列是中断时的操作说明。封存完成后不在原封存上运行有写入的任务。外置原生程序只在本轮固定环境使用，按 `parent.json` 与 `verify.py --full` 验真。原生文件有两套构建，复制自已验证父资产，未修改父目录。CPU 使用系统 Python，GPU 使用 `../rep3e-build/venv/Scripts/python.exe`。Torch、CUDA、设备身份见 `trainlock.json`。先确认独立目录、时间与硬件预算、脚本 SHA 和曾用数据都相符。

1. 生成阶段由 `register.py` 锁定根索引后运行 `produce.py`。按块检查 `ok.json`，读取 `paid.json` 的块清单。已完成块逐文件校验，指纹冲突须保留现场，不越过错误块。`replay_check.py` 由新进程独立读取整套标签，反向发起全部原生请求，重算虚拟边收支并检查留出。`catalog.py` 输出覆盖与预算表。
2. 在仍有效且获准的 GRM-1 运行窗口内，`fit.py` 从最后连续完整的轮末回执恢复。首个 Small 用既有历史重算课表，其他臂按相同摘要复播。轮内中断重做该轮，绝不以散落的 .part 升格。仅当已有孤立权重与复算权重、步数均相同才接纳。`recover_check.py` 在每臂第一组上对比图执行和常规执行的前三步，再与原下一完整轮的权重及优化器精确比对。
3. 附加对照首次复播在尾批后出现旧梯度。`remedy.py` 在相同初值、课表、批次和步长下改用常规执行，从零重跑 Direct。原 `Direct-7739` 仅用于故障证据，唯一有效对照为 `Direct-eager-7739`。`amend.json` 追加冻结。`effective.py` 重新冷载并核验所有主模型结果和停止选择，`deployment_lock.json` 仅为本次离线评分锁。有效诊断表为 `valid_diag_curves.csv`、`valid_diag_families.csv`，无此前缀的表中 Direct 已作废。主模型不含尾批。
4. `diagnostic.py` 冷载全部快照后选定开发停止门槛，`infer.py` 统一冻结预测，另一进程 `infer.py --cold` 逆序读回各块再算全部输出。`negative.py` 检查非法实例、未来扰动与重排。`timing.py` 只在独立时段测完整首动成本。两次复算保持相同块内顺序和批形。
5. `primary.py`、`replicate.py`、`scores.py`、`review.py` 分别负责主表、独立复算、问答和复盘。`plot.py` 从冻结 CSV 重建曲线。各脚本职责和输入指纹可在轻量包内查阅。请勿在已封存原件执行上述写入步骤。
6. 超出原四小时或机器重启后，本轮时钟锁失效。新的获授权重做应使用独立副本、新输出根和新时钟记录，保留 `prelock.json`、原脚本及资产的原始指纹。变动 GPU、TF32、库版本和批形时单列数值差异。本次没有后台续跑任务。

## 表格口径

`primary.csv` 中 main 为主域，feasible 为所有真可行根，SFA 为剔除敏捷投影的敏感性。`intervals.csv` 提供配对手牌与整对重抽。`feasibility.csv` 用主表层次权重。其他表若无另注均为面板根等权，逐动作题按合法动作计，跨种子只取均值。`changes.csv` 中 repair 和 breaks 是相对前一记录深度、占所有根的比例。`review.csv` 中 restore 是已正确定位失效且给出替代时的挽回率，end_to_end 是在全部真实首次失效轨迹上同时定位和挽回的比例。空格为无适用分母。`time_decision.csv` 保留重复计时，`latency.csv` 取中位数。
