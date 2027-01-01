# 复核与重建

## 已封存实例的只读复核

路径从仓库的 `experiments/combat-frontier-10` 开始。Windows PowerShell，沿用本地 Python、PyTorch、NumPy、orjson、已锁的编译工具链和上游运行资产。主机设置不加载缓存字节码，BLAS 与 OpenMP 各用一个线程。

```powershell
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
python -B archive10.py check
python -B archive10.py light
python -B ../../../combat-frontier-10/brief/f9_label_audit.py ../..
python -B ../../../combat-frontier-10/brief/f10_pair_check.py --self-test
python -B ../../../combat-frontier-10/brief/f10_pair_check.py ../../docs/combat-frontier-10 --arms N2,N1,N0,Half,NQ,Plan,Fast,Joint --seeds 0,1,2 --worlds 16 --repeat 10000
```

外置工作数据在仓库同级 `combat-frontier-10`，模型和运行日志在同级 `sts2-assets/experiment-logs/combat-frontier-10/first`。各有逐文件 `evidence.sha256` 和关闭标记。轻量包位于同级 `CombatLab25/COMBAT-FRONTIER-10-LIGHT.zip`，只含版本化文本及散列。包可核算固定根表，运行模型或做原生复演需要外置资产。不能把轻量包当作独立可执行程序。

## 权重和证据

- 权重 `models/{arm}_{seed}_{n}.npz`，同名 JSON 保存训练曲线和校验信息。`models1024.json` 是满量目录，`models512.json` 提供 Half。特征版本、目标名、散列任一不符即拒绝载入。部署只载入 seed 0。离线验证可从 `vectors10.load('fixed')` 取得矩阵，使用 `net_f10.Model(record['key'], record)` 按候选打分。
- `index.json` 保留入口索引。`collect`、`features`、`tensor` 依次保留 Plan 轨迹、可见特征和分区矩阵。`jobs` 与 `labels` 分开，按分区和根查找。正式承诺、条件流、余下真实动作串及支付记录由请求摘要绑定。`choices.gz` 保存全部冻结网络分值。
- `forward` 和 `backward` 保存两次完整日志。`review` 保存每入口去重后的原生 FULL 见证和逐臂绑定，`matches` 有交错次序和时钟。`rechecked` 为第二读者的标签支付复核，`sample0.gz` 含固定组第 0 列逐动作见证。`high`、`cross` 和 `mixed` 仅为补充诊断。`.gz` 为 gzip JSON。
- `FROZEN.json` 覆盖本轮源码、预锁和技术表。`CLOSED.json` 指向两份重件收据，正文及关闭证明由轻量包清单覆盖，避免自引用。旧的 F9 封存与 F5 依赖清单仍为上游约束。

## 重新生产

以下为顺序等价的生产命令，需在独立的同构目录中使用 F9 基点及本轮源码。保留原始 zip 于 Downloads，按原路径挂接可信上游依赖。不要在封存实例上执行。写入器拒绝覆盖有差异的数据。冻结依赖含时间和机器路径，重新生产应核对选择、轨迹、票据和统计量，不能要求时间字节相同。训练与开发标签实际分流并发，分档训练只按就绪数量触发。下列串行调度可重算，墙钟会变化。

```powershell
python -B lab10.py
python -B build10.py
python -B bridge_f10.py demo
python -B flow10.py
python -B tickets_f10.py demo
python -B lock10.py
python -B group10.py offers bridge_f10.py,train,0,3 bridge_f10.py,train,1,3 bridge_f10.py,train,2,3 bridge_f10.py,dev
python -B menus_f10.py train
python -B menus_f10.py dev
python -B vectors10.py dev short train
python -B learn_f10.py lock
python -B group10.py learnDev tickets_f10.py,dev tickets_f10.py,noise
python -B group10.py learnT tickets_f10.py,train,0,5 tickets_f10.py,train,1,5 tickets_f10.py,train,2,5 tickets_f10.py,train,3,5 tickets_f10.py,train,4,5
python -B fit_stages.py
python -B study_f10.py
python -B bridge_f10.py fixed
python -B menus_f10.py fixed
python -B vectors10.py fixed
python -B freeze_f10.py
python -B group10.py fixed tickets_f10.py,fixed,0,5 tickets_f10.py,fixed,1,5 tickets_f10.py,fixed,2,5 tickets_f10.py,fixed,3,5 tickets_f10.py,fixed,4,5 tickets_f10.py,plan
python -B tickets_audit10.py
python -B tickets_audit10.py train dev noise
python -B tickets_audit10.py plan fixed
python -B compare10.py
python -B explain10.py
python -B inventory10.py
python -B arena_f10.py preload
python -B arena_f10.py pilot10 pilot 0
python -B cold_f10.py firstcheck pilot10 -
python -B permute10.py
python -B decide_f10.py
python -B arena_f10.py forward confirm 0
python -B arena_f10.py backward confirm 1
python -B group10.py cold cold_f10.py,review,forward,backward,0,5 cold_f10.py,review,forward,backward,1,5 cold_f10.py,review,forward,backward,2,5 cold_f10.py,review,forward,backward,3,5 cold_f10.py,review,forward,backward,4,5
python -B finish10.py
python -B battlecheck10.py
python -B fork10.py
python -B cross10.py prepare
python -B certainty10.py prepare
python -B independent10.py
python -B group10.py confidence tickets_f10.py,diagnose,0,5 tickets_f10.py,diagnose,1,5 tickets_f10.py,diagnose,2,5 tickets_f10.py,diagnose,3,5 tickets_f10.py,diagnose,4,5 high10.py,0,1
python -B export10.py
python -B high10.py stats
python -B cross10.py jobs
python -B group10.py swap cross10.py,play,0,5 cross10.py,play,1,5 cross10.py,play,2,5 cross10.py,play,3,5 cross10.py,play,4,5
python -B group10.py mix cross10.py,audit,0,5 cross10.py,audit,1,5 cross10.py,audit,2,5 cross10.py,audit,3,5 cross10.py,audit,4,5
python -B cross10.py summary
python -B second10.py
python -B closing10.py
```

实测时互换与补票的独立锁在第一轮整战期间生成，实际作业留至正式计时后。整战普通对照由先导工时自动确定，复核本次选择时以 `FINAL.json` 的 Add10 为准。先导计时若变化到触发另一档，应标记为新实验。复核结束在新实例执行 `python -B archive10.py`，按 `lint`、`freeze`、`seal`、`check`、`pack`、`light` 依次传入子命令。`staged` 在 Git 暂存本轮两个目录后验证索引字节。
