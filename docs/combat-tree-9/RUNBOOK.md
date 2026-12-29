# 本机构建和复核

使用 Windows 主工作区中的 sts2-rep，PowerShell，系统 Python 3.10.11、orjson、numpy、已有 rustc 1.100.1 x86_64-pc-windows-gnu 和离线缓存。必须启用断言。输入包括同级 sts2-assets 的已封存仿真、TREE-8 run01、PANEL-1 及其依赖、NNUE-5 a51 和正式控制器。ZIP 不含私有牌序、世界号、权重或可执行文件。

## 已封存版的只读核算

```powershell
$W = "experiments/combat-tree-9"
$D = "docs/combat-tree-9"
$A = "../sts2-assets/experiment-logs/combat-tree-9"
$env:PYTHONDONTWRITEBYTECODE = "1"
python -B -X utf8 "$W/light9.py" verify
python -B -X utf8 "$A/run01/kit/check_coverage.py" --plan "$D/PLAN.csv" --rows "$D/RECEIPTS.csv" --manifest-sha256 1158c4a2f0b6199cd4b2f36ca4b815ee7ab271a0698088b2cf60e61aebfd3d6d --freeze-sha256 d9af15404e3e3fbe1588169d7eb4efa222b68bdae76da9b0db0c2db6936145ce --details
```

轻量读回核对交付与本机清单。任务包程序仅负责计数、绑定及阈值。封存后保持只读。不能用新建实验的散列替代原回执。

## 重建顺序

下列命令记录本次主线的重建依赖。在基点的独立副本中恢复本轮源码和只读依赖，使用全新的研究输出位置和有权使用的输入。保留原相对层级。当前主工作区已有封存，不在其中重新发放入口。新数据角色须与已登记世界互斥，若重复原固定板只能作为有权的复测。不得把复测称为新的独立样本。此前开发中间版留在私有 build 子目录，省略它们不影响从 a4 源码重建。

```powershell
$W = "experiments/combat-tree-9"
$env:PYTHONDONTWRITEBYTECODE = "1"
python -B -X utf8 "$W/job9.py" local9
python -B -X utf8 "$W/job9.py" roots9
python -B -X utf8 "$W/job9.py" take9 fixed 576 4
python -B -X utf8 "$W/job9.py" build9 a4
python -B -X utf8 "$W/job9.py" lab9 a4 finaldev 16 58000 1
python -B -X utf8 "$W/job9.py" arena9 a4 proof 1
python -B -X utf8 "$W/job9.py" preflight9 a4 finaldev
python -B -X utf8 "$W/job9.py" panel9 lock a4
python -B -X utf8 "$W/job9.py" panel9 allocate a4
python -B -X utf8 "$W/job9.py" panel9 fixed a4
python -B -X utf8 "$W/job9.py" panel9 natural a4
```

每条成功后才运行下一条。本次 take9 在开发中分离采集，只让正式 P2 接触固定世界，开封和按规则分配在控制器冻结之后。第一次分配前登记的顺延组未启用。编译器命令、原生仿真文件逐个散列、生成源码、实际链接程序与权重登记在本机 run01/build/a4/inputs.json、pin.json 与 run01/a4/freeze.json。重建会产生新的时间戳、工作目录和登记，核验原版请使用原始签名文件。若做新任务须在复核程序中明确登记新的外部摘要，不自动接受待测文件自己给出的散列。

## 受控复核顺序

```powershell
python -B -X utf8 "$W/job9.py" review9 check a4
python -B -X utf8 "$W/job9.py" develop9 a4
python -B -X utf8 "$W/job9.py" cost9 a4
python -B -X utf8 "$W/job9.py" trace9 a4
python -B -X utf8 "$W/job9.py" nature9 a4
python -B -X utf8 "$W/job9.py" coverage9 a4
python -B -X utf8 "$W/job9.py" tables9 a4
python -B -X utf8 "$W/job9.py" cases9 a4
python -B -X utf8 "$W/job9.py" drift9 a4
python -B -X utf8 "$W/job9.py" head9 a4
```

主作业和计量进程都放在有内存上限、随属主退出的 Windows Job 中。验收期间每入口按登记的顺序轮换，不与复核计时重叠。程序错误、非零退出和中断留在本机 jobs、incidents、issued 或 failures。原发放回执永不替换。复核桩单独链接相同 rlib，不能出现在正式运行路径。底层依赖和研究结果不进入 Git。详见 [预登记](PROTOCOL.md) 和 [复核](AUDIT.md)。

在三份已有散列绑定的研究文件中保留运行时原始行尾。Git 默认空白检查会提示 job9.py、review9.py 中的 CRLF 和 job9.py、lattice9.rs 的末尾空行。提交前逐文件比对暂存内容、实际运行文件和交付包，避免自动转换破坏冻结或读回摘要。解压轻量包后可直接使用 tools 里的独立计数器，计划和回执取 docs/combat-tree-9 下的两张同名 CSV。

## 固定依赖 SHA-256

|对象|摘要|
|---|---|
|任务包|b7e1be6e92b0a08aaedb4ceef6a943249e0fca05c21919a16e87b1e932cac698|
|正式配置|e8b4e3c0b1b59d6de5752d8023362ee3a224a04944279825499ed0dabc933bee|
|a4 搜索程序|7f72ca441c3fbfd94eba43d57c9d08aa2c3f74d9a7b3c8f441295a4fb8232a32|
|a4 构建输入清单|4835a858ad6f9ea725d69bd82e0e012a0e3144eb2786273f66861235239a254e|
|NNUE-5 a51|dcb4ee1df66ff52036f5da38dc612e3c143b183394d76f27003e7e2cc1a40806|
|v30 树|2a7d7b8e778bbc42f1d5da2df11aa84fc41e026b796206e9d55efe7dd541cbe7|
|旧 G₁|26789c8c33c773bc6efec44121276874e3de6fe8dcb3dc970ca0428e8f5a22bc|
|原生 U|df8f81ad941218bea4c678ffa91f6c13feaee224b8e5b5295371388d89634a35|
|自然局 relay2|737b552b79edbae52c4437628cc44017488ef02e8bbbcc88a1d7791f968b5b99|
