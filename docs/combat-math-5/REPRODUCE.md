# 复核与复现

## 原地只读

在 sts2-rep 根目录执行。Python 3.10+，完整工作区含历史 DEV 资产。轻包本身包含结果 CSV、源码、锁、校验和，不含原生二进制与外置轨迹。

~~~powershell
$h = 'experiments/combat-math-5'
$kit = '../CombatLab25/kit/COMBAT-MATH-5'
python -B -X utf8 "$kit/check5.py" docs/combat-math-4
python -B -X utf8 "$h/sealed5m.py"
python -B -X utf8 tools/research_assets.py "$h/manifest.json"
python -B -X utf8 -c "import sys; sys.path.insert(0,'experiments/combat-math-5'); import review5m as v; assert v.check()==v.read(v.D/'REVIEW.json')"
~~~

任务包 SHA256 为 89dd8b162f8c4d4797db3eda6e97e22328b82b5d55af5a3ed1d2a892038d1c63。check5 与历史一致，D2 在 14 个 R 根命中 10，后悔 29.591555，C1 命中 14。旧 8 对双敌 R、双敌 RB、Cubex R 的 C1 相对 D2 节省依次为 12、−4、3 HP。仅用作回归。

## 运行次序

下列为原始研发顺序。仅在独立空白复现副本中运行，保持 Windows 目录结构及父版 HEAD，复制本轮实验源码、历史源码及获准父资产，保留 Python 环境的 orjson 和父构建指定的 Rust 工具链。只复制本轮两个目录的源码及 .gitattributes，输出及封存目标必须全新。不得覆盖原 run01。隔离副本保留原有资产引用，资源控制器需要常规 Windows 作业对象权限。每个重步骤串行等待退出码 0。

~~~powershell
$h = 'experiments/combat-math-5'
function Invoke-MathStudy {
    python -B -X utf8 -u "$h/run5.py" @args
    if ($LASTEXITCODE -ne 0) { throw 'study stopped' }
}
Invoke-MathStudy open5
Invoke-MathStudy bound5m 976065-6 961382-5 954464-7
Invoke-MathStudy bound5m 976065-12 954464-12 P10-12 961382-10
Invoke-MathStudy bound5m 976065-16 961382-16 P08-12 P07-10 P06-9
Invoke-MathStudy forge5m
Invoke-MathStudy timed5m
Invoke-MathStudy bound5m --saturate P06-12 P07-12 P08-16
Invoke-MathStudy transfer5m pilot
Invoke-MathStudy transfer5m lock
Invoke-MathStudy transfer5m dev
Invoke-MathStudy transfer5m open
Invoke-MathStudy transfer5m new
Invoke-MathStudy bound5m --saturate N00-14 N01-14 N02-14 N05-16 N03-12 N04-12
Invoke-MathStudy rk5m N06 N07
Invoke-MathStudy pairs5m lock
Invoke-MathStudy pairs5m play
Invoke-MathStudy fork5m
Invoke-MathStudy oracle5m
Invoke-MathStudy native5m
Invoke-MathStudy isolate5m
Invoke-MathStudy cross5m
Invoke-MathStudy cold5m
Invoke-MathStudy reuse5m
Invoke-MathStudy report5m
Invoke-MathStudy units5m
Invoke-MathStudy review5m
python -B -X utf8 "$h/resource5m.py"
~~~

OPEN 在候选实现前固定 16 个 master。以 cm5/fresh/ 加十进制编号的 SHA256 升序选择，排除保护清单及 M2、M3 全部相关别名，每个 master 检查 27 个身份。前八个按公开前缀推进到指定回合，优先右重击、左重击、右打、左打、耸肩、防御、结束。后八个独立用于有条件提名。LOCK 冻结局部算法后才打开 N，NOMINATE 冻结 K1 后才运行整战。没有碰验收面板、do_not_open 内容或历史资产写接口。旧 17、旧分歧 3、预留 8、整战首次分歧 4，共 32 根。额外规则单元没有参与报价比较。

cold5m 串流重建前缀、验证物理菜单和逐边概率，重算冷报价，通过 MATH-3 读者检查完整轨迹。review5m 独立用标准库检查证据、组合枚举、结果表和时钟。原始开发中一次脚本撞名在导入处停止，改名为 bound5m 后恢复，另一次构造弃牌槽错误见设计说明。监控共记录 28 次调度，包含这两次失败。时钟、路径和工作阶段源码清单影响哈希，复现应逐项比较决策、区间、概率和结算。

父控制器沿用 STORAGE-5，预扣磁盘 1.1 GB，单作业 3 GB，约 0.9 秒采样。入场至少 75 GB、可用物理内存至少 6 GB、提交率低于 80%，运行中磁盘 ≤72 GB、物理 ≤4 GB 或提交率 ≥85% 停，70 GB 为硬底线。实测最低磁盘 81.090 GB、物理 19.776 GB、最大提交率 50.40%、作业峰值 419,930,112 字节，未越线。封存脚本 archive5m 仅在监控日志全部关闭且文档就绪后使用一次，sealed5m 重新流式核对外置文件、轻件、ZIP 及 SHA256。

## 成本列

COSTS 的 cold_ns、warm_ns 为服务内部中位数。全部冷报价先预探后重复 3 至 320 次，热报价 128 次，CPU 为控制进程加策略进程时钟差除以次数，wall_ns 包含请求应答。个别短批 CPU 量化为零。pilot 与 screen 是同六根的两组独立实测，不能混用基线。TIMING 的 study 合并 screen 和余下 22 根，active 只计其中单敌且触发者。REUSE 另编插桩版本，排除每次精确命中后以非生命字段、存活集合、牌组与精确袋分组。每根每版独立，五次冷报价中位耗时计入唯一窗口计算及写入，不含精确命中时间。没有用插桩时间替换主测试。
