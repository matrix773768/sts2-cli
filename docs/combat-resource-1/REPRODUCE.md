# 本地复核与重建

主仓库使用 research/m1-rep-9d2a，研究基点为 9eaf7f5f12faba1ed791b201bebec1b69821964a。任务包 SHA-256 为 3a8fc9ce81780af35734221b4e3c489915059f5f77afdc1642d9d41d75866696。轻量交接包保留代码、登记、报告和表格。原始回执、实验二进制、离线依赖和历史模型保留在本机，轻量包不能单独运行游戏。

在仓库根以 PowerShell 校验已封存资产。这个入口只读清单和本地轻量包，使用原作业锁。

```powershell
python -B -X utf8 experiments/combat-resource-1/sealres.py verify
```

本地重件位于同级 sts2-assets 下的 experiment-logs/combat-resource-1/run01。closed.json 记录重件清单和交接包摘要。inventory.gz 逐文件核验。交接包 COMBAT-RESOURCE-1-HANDOFF.zip 与 run01 同级。Git 仅纳入本轮两个轻量目录。

## 重建顺序

需要相同的 Windows Python 环境、离线 Rust 工具链、当时的工作树和本地只读历史资产。不要在已封存目录重复运行。重建时使用隔离副本，保留原目录名及相对布局，在副本的基点上放入本轮代码和 LOCK.md，使用空的新输出区。按实际环境核对启动时的依赖摘要。运行命令为下列前缀加各行参数。

```powershell
python -B -u -X utf8 experiments/combat-resource-1/job.py resourceenv
```

后续将上行末尾的 resourceenv 换成以下参数，逐行运行。不同主机的计时、进程信息、路径及含时间的摘要会不同。

```text
compileplan plain
compileplan r1
devresource pilot r1 12 2
calres
devresource small r1 2
compileplan r2
panelres mechanism r2
panelres lock r2
panelres study r2
summres
compileplan r3
panelres mechanism r3
panelres lock r3
panelres study r3
summres r3
contest pace 3
contest table pace
regresource 8 48
scoregrid register
scoregrid lock
scoregrid score
contest full 3
coldres sets
coldres b score
coldres b native
tabres rootdetail b
tabres readfull b
faultres build fault1
faultres test fault1
auditres
faultres accepted fault1
differences
```

重建完毕后用 sealres.py 的 prepare、seal、verify 三个入口依次整理作业清单、封存与回读，均直接运行，不经过 job.py。prepare 前应已放入报告。校验不依赖网络。首次失败及参数修正见 [审计](AUDIT.md)，运行顺序以 [作业表](JOBS.csv) 为准。

## 查证路径

- resourceenv.py 读取权限、依赖和 DEV 分组。注入程序 inject.py 与 resource.rs 将增量实现限定在独立构建目录。observe.rs 只服务开发期，faults.rs 只服务绑定检查。
- devresource.py、panelres.py 与 summres.py 负责先导、对照和廉价续战。regresource.py 登记方法和供体，scoregrid.py 在评分前封存每根 A、B、使用条件及是否采纳。查单根可沿 registered/入口号.gz 与 score/入口号-列号.gz 定位。
- contest.py 的原生整战位于 native/full/main 与 inverse。resport.py 连接封存宿主和单独的配对观察器。coldres.py、faultres.py 与 auditres.py 将独立复演及检查结果交给 tabres.py 与 differences.py 的表格互核。保留失败的 a 批，最终冷读使用 b 批。
- 报告中的 X 为加 8 对，x24 为加 24 对，Z 为加 48 对。one 仅根提案，whole 在覆盖允许时持续提案。逐列的 00、10、01、11 定义见 [方法](METHOD.md)。
