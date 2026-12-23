"""Chinese acceptance front page, computed only after the evidentiary closure."""
from pfbase import *
def rows(n):return list(csv.DictReader((X/'tables'/n).read_text('utf-8-sig').splitlines()))
def report():
 z=read(X/'audit.json');rates=read(X/'selection.json');roll=read(X/'closed.json');disk=read(X/'capacity.json')
 a=rows('aggregates.csv');f=rows('capacity.csv');timers=rows('timers.csv')
 t={r['group']:r for r in a};x=z['steady'];n=z['numerator'];stats=z['validation']['stats']
 group={'U':'筛选 U 默认','P':'筛选 P 绑 6','H':'筛选 H 绑 8','Hq':'筛选 Hq 绑 8、证明 3','B':'配对 B 原 P','C':'配对 C 绑 8、证明 3、双块','steady':'持续 P 绑 6'}
 table1=[]
 for g,tag in group.items():
  j=t[g]
  table1.append(f"| {tag} | {j['qualified']}/{j['issued']} | {j['unresolved']} | {float(j['rate']):.3f} | {float(j['job_rate']):.3f} | {float(j['cost']):.2f} | {float(j['tail_rate']):.3f} | {float(j['max_job_commit'])/1e9:.2f} |".replace(' 0.000 |',' — |')if j['tail_rate'] else
   f"| {tag} | {j['qualified']}/{j['issued']} | {j['unresolved']} | {float(j['rate']):.3f} | {float(j['job_rate']):.3f} | {float(j['cost']):.2f} | — | {float(j['max_job_commit'])/1e9:.2f} |")
 acc=[]
 for s in rates['report']['by_pair']:
  acc.append(f"| {s['pair']} | {s['order']} | {s['qualified_per_arm']} | {s['B_seconds']:.2f} | {s['C_seconds']:.2f} | {s['speedup_pct']:+.2f}% |")
 cap=[]
 for r in f:
  label={'sustained':'17 块','last4':'末 4 块','slowest4':'最慢连续 4 块'}[r['panel']]
  plan={'pure10':'纯 10 小时','nine':'9 小时生产','measured':'10 小时含实测收尾'}[r['scenario']]
  cap.append(f"| {label} | {plan} | {float(r['rate']):.3f} | {float(r['production_seconds']):,.0f} | {float(r['reserve_seconds']):,.0f} | {int(r['clock_capacity']):,} | {int(r['new_qualified']):,} | {int(r['cumulative']):,} |")
 def timer(k,t='steady'):
  v=next(i for i in timers if i['group']==t and i['timer']==k)
  return '/'.join(f"{float(v[s]):.3f}" for s in ['mean','p50','p95'])
 def lines(x):return '\n'.join(x)
 head=f"""# OUTER-PERF-1 两幕正式生产加速验收

**建议在这台机器上保留 P。** 已把临时调度固化为按生成槽位绑定、子进程读回、换池重绑的可复用实现。默认 U 与 P 同名单筛选为 0.506 和 1.214 局/秒，倍率 2.40。对已经使用 P 的流程，独立候选 C 从 1.298 提到 1.372 局/秒，提升 **5.71%**。四对方向一致，但没超过同配置重测的 6.14% 波动，暂不建议替换 P。1,024 对逐世界决策、资源、原生证明及学习字段差异为零。P 连续 17 块实际交付 **{x['rate']:.3f} 局/秒**。正式入口和模型权重保持冻结，训练库仍为 32,768，本轮新增训练世界为 0。

| 配置 | 合格/分配 | 未决 | 发布局/秒 | 冷作业局/秒 | 核秒/合格局 | 后段局/秒 | 作业峰值 GB |
|---|---:|---:|---:|---:|---:|---:|---:|
{lines(table1)}

发布速度取首次发放到最后有序快照读回。冷作业含启动、收尾复查、排空及进程退出。发布路径每局均有 r 生成、q 独立证明、v 公开视图和 z 第二读者。另行第三方复算、历史全库核验与归档用时在产能表计入。后段对配对取每臂第二块，对持续取末四块，单块不填。分块重叠只按相邻读回边界计一次。慢局、换池和主机等待均保留。[配置全文](OPS.md) · [逐臂](tables/arms.csv) · [全部分块](tables/blocks.csv) · [汇总](tables/aggregates.csv)

## 从调度到发布

基点 `{HEAD}`，正式 L 来自 DATA-1 的 `{od.HEAD}`。保持 v0.113.0 Ironclad A10 NoSL、P2 β=1、B-XL@32000 和 REP-5 回退、B2-NBC、原 O96 及仅第二幕精英和 Boss 的 ALL96-26121911 分派。原生证明、FULL、2,500 步限制及选择顺序未变。309 项旧固定依赖仅仓库交接页文字变化。原封存源和实际运行副本逐文件核对，运行中额外追踪的 retracer 和 proof 也与原始清单相符。[身份](identity.json) · [依赖](tables/dependencies.csv) · [原生加载](tables/native.json)

- 4 个性能核有 8 个逻辑线程，另有 8 个能效核。筛选 U 时性能核逻辑线程合计平均忙 0.67 个，能效核 7.84 个。P 将 10 个生成槽中前 6 个及各自 6 个原生服务限定在逻辑 0–7，其他槽保持默认。对应负载变为 5.77 与 7.38。数据是整机计量，含后台活动。历史 1.63 仅计生产块，不用于本次增益的分母。
- 增至 8 个绑定槽后单块变慢。再把证明池从 2 改为 3，筛选为 1.285。固定 Hq，仅调预取，另 256 个世界用时 194.29→186.26 秒，+4.31%。双块通过两条独立哈希链分离占用与发布。候选把两项调度改动和双块组合，不能把各次增益相乘。
- P 持续纯物化 {float(t['steady']['materialization_rate']):.3f} 局/秒，交付战斗 {float(t['steady']['battles_per_s']):.2f} 场/秒。单局服务均值、中位数、P95 依次为 r {timer('r.service')} 秒，q {timer('q.service')} 秒，v {timer('v.service')} 秒，z {timer('z.service')} 秒。生成及其长尾是主要限制。原生搜索分支生成 {timer('world.search')} 秒，局外回调 {timer('world.outer')} 秒，含原生工作与排队的管道读 {timer('host.pipe_read_and_native')} 秒，原带序列化写盘 {timer('world.save')} 秒，附加完整回执 {timer('world.receipts')} 秒。各计量口径有交叠。每块发布与读回 {timer('block.publish')} 秒。[计时](tables/timers.csv) · [分幕和房型](tables/rooms.csv) · [池与实际绑定](tables/bindings.csv)
- 本次没有启用低预算、换引擎、索引抽查代替全查，未使用预先生成的胜负或动作带计速。每臂原始搜索选项和全部 B/C 回执单独留存，成本高于仅保留 DATA-1 常规输出。

## 独立验收

| 对 | 顺序 | 每臂合格 | B 秒 | C 秒 | C 吞吐改善 |
|---:|---|---:|---:|---:|---:|
{lines(acc)}

每对两个不重叠计分窗口，每臂为 2×128 同名单。BC 汇总 +6.91%，CB +4.50%。B、C 最慢分别为第 1、4 对。冷作业速度提升 {rates['full_gain']:.2f}%。两臂各 12,902 场、328,809 步、108,599 个搜索根、6,448,123 次搜索转移，44,176 个 B 与 202,120 个 C 样本通过。判据在独立运行前冻结。4 对是时间比较单位，同配置仅复测一次，噪声线是工程门槛。没有证明 C 的优势能在更长时间或不同主机上重现。[锁定顺序](design.json) · [配对计分](tables/measured.csv) · [复算](selection.json)

- 独立冷载从候选第一组锁定名单取前 8 个，反序新建正式会话。覆盖两幕、普通、精英及 Boss，{stats['fights']} 场、{stats['steps']} 步、{stats['hands']} 个手牌帧、{stats['potions']} 次用药、{stats['actor_fallback']} 次 Actor 回退。出现 {stats['bag_refills']} 处抽牌袋从空到补入并伴弃牌减少的线索，不将它当作精确洗牌计数。另有先导两局冷载。[冷载清单](tables/cold.json)
- 第 3 块工程世界 1154433564 的第二幕 Infested Prisms 精英战进入第 1 回合后触及步限。独立读带按实际手牌槽确认 Particle Wall 共执行 2,181 次，最长连续 2,179 次。这张零费牌回手。相关搜索每次预算 96，三选项时也仅试到第一个根动作，未形成可执行计划。仅这些根共耗时 145.37 秒。保留 FULL-prefix 与 [1, 未知, 未知]，未计合格、未当作失败、不替补。重复动作不能证明完整状态或下一次选择等价。策略层循环保障需要另行授权。
- 第 14 块出现约 42 秒的共同停顿。监控器的日历时间采在一条记录开头，单调时钟在末尾。跨两条记录后两种时间吻合。10 个生成槽同时受影响，原因未定位。第 16 块后实际重建工作池并交付第 17 块，重新读取的全部绑定符合预期。全程按原时间计入。[滚动窗口](tables/steady.csv)
"""
 return head,lines(cap)
def deliver():
 head,cap=report()
 z=read(X/'audit.json');d=read(X/'capacity.json');seal=read(X/'closed.json');j=z['jobs'];r=read(X/'history.json');c=z['diagnostics']
 standard=next(x for x in rows('capacity.csv')if x['scenario']=='measured'and x['panel']=='sustained')
 h=f"""
## 数据验真、故障和回退

- B/C 证明按实际提交数验收。持续段 92,890 / 429,080 条提交全部通过。旧 REP [拒绝条件规则](../../experiments/outer-replay-4/rp_check4.py)另有一个分支。三个世界 1608772131、1767516579、992657107 共 8 个 B 和 72 个 C 条件样本因公开 top 不匹配被拒绝。初版离线读者假定所有报价条目均已提交而中止。新读者单独检查拒绝原因、零物理步、无动作、无搜索、无应用、B 无报价、C 无估值且仍选 Actor，另加 10 个负测。保留旧读者和旧散列。整段重审通过，再按反序通过独立正式入口复跑这 3 局的 42 场战斗。它们只用于诊断。没有删局、补局或更改原计时。
- 19 项边界与负测通过。第一版菜单换序负测只调用第二读者的派生重建，不能独立验证原生菜单。后改在原有完整验证链的原生回放环节注入并确认拒绝。复原时锁定同一份占用单，18 局原始轨迹保持不动，续跑 14 局。32 局与原工程库逐项一致。强制结束本树中一个空闲的独立原生观察进程并重新建连，绑定仍为 255，重新获取的手牌帧相同。重启夹具退出时临时目录回收出现 WinError 267 警告。保留现场，Job Object 已实际排空。未验证强杀执行中的主采集器后自动续跑。详见 [复核回执](tables/checks.json) 与 [进程记录](tables/jobs.csv)。
- 只读历史核验 {r['seconds']:.1f} 秒，核对 {r['files']:,} 个旧文件共 {r['bytes']:,} 字节。五个嵌套正式快照哈希与前缀完全保留，末档 1917b3e3c005db77…。仅在内存中用工程索引验证假设的尾部追加顺序。没有生成生产身份或混入临时快照。匿名占用表与 XL 占用合为 7,062,200 个键，另锁定 PERF 专用 3,584 个新工程世界，连同原 64 个工程身份永久隔离。XL 仍为 66/140，BV9 仍停靠。[历史核查](history.json) · [分区](roster.gz) · [清单](panels.json.gz)

## 搜索缓存和动作换序

**专项只完成回执级诊断，未通过加速验收。** 当前 BV8 采集源码 `collect.rs` 的 open_scores 仍逐次调用 open_logits，使用现有模型内部槽位复用和快速头。未发现 THROUGHPUT-6 的 BattleMemo。执行时有 queued 动作队列，后续动作仍走实际 Actor 前向。相同公开端点后还要检查物理状态才会约简，顺序、预算、动作绑定和条件随机键均保持冻结。

隔离编译的探针在观察阶段没有收到预期的逐根计数文件，日志和原始输出单列。按用户后续优先级停止该支线，没有用探针输出作正式吞吐或缓存收益。以下仅来自 8 个事先确定的工程世界用原始程序从头求解的 [正式回执分析](tables/shadow.csv)。

- 共 849 个根、1,742 个实际战斗动作、893 个非根动作、330 个无选项根，51,596 次物理搜索转移。未见非法转移。根据原 open_plan 中一次尝试的首步由既有顺序给出，其余每步从 open_scores 获得，转移数减 23,124 次尝试得到约 28,472 次分支前向。直接 Actor 的 profile 计数另有 2,668 次，含局外路径。非根动作不自动归为可安全省去的前向。
- 已有精确端点去重 705 次，公开重合但未证实物理相同而保留 4,047 次。对 9,975 个带弃牌字段的公开端点，同根重复 2,148 次，同战斗同回合跨根新增 210 次。只为诊断而忽略弃牌顺序，另增 2,832 次重合。两种端点键离线构造与查询合计 {sum(x['keying_s']for x in c):.3f} 秒。物理转移、Packed/Graph 全位命中率以及合法 AB/BA 实例交换率未测得。公开重合不等于可以复用后继。
- 样本分支搜索共 9.29 秒，整个生成 32.61 秒，原带保存 0.196 秒，压缩包含在其中约 0.072 秒。即便省去整个分支生成，也至多占这批单进程墙钟 28.5%。缓存净节省和重插桩增量开销无法认定，计入推荐配置的算法收益为零。未证明洗牌、回收、触发、实例重绑定和 RNG 相同，有限预算中的首访与并列也会受换序影响。没有将弃牌重排、睡眠集、动作删枝或整树继承放入正式路径。

## 下一次独立 10 小时的产能参考

以持续样本和实测收尾估算，新增约 **{int(standard['new_qualified']):,}**，累计约 **{int(standard['cumulative']):,}**。只作情景计算，后续时间分配须另定。实测收尾口径按可用时间解出生产秒数，包含原库只读审计、作业头尾和额外 900 秒准备与轻量交付预留。每合格局另计独立复算与两遍归档共 {d['close_s_per_quali']:.4f} 秒，由本次 {d['review_wall']:.1f} 秒持续段复算与 {d['seal_wall']:.1f} 秒全任务归档按文件数或字节占比的较大者折算。历史核验与部分复算实际并发，预测按串行预留。运行内的等待、尾耗时与换池不再扣除，纯 10 小时和固定 9 小时行仅为情景。

每千合格局内容 {d['actual_per_k']/1e9:.3f} GB，按每文件 4 KiB 向上取整再多计一簇约 {d['allocated_per_k']/1e9:.3f} GB。使用实测全臂文件，含附加完整回执。封存后约 {d['available']/1e9:.2f} GB 可用，保留 110 GB 停发线、另留 6 GB 给其他变化、在途及临时占用，每局估算再加 25% 日志、封存和波动余量。按此得到磁盘上界 {d['disk_limit']:,} 局。按 128 向下取整，实际未决有随机性。[公式](../../experiments/outer-perf-1/pfcapacity.py) · [明细](tables/capacity.csv)

| 速度样本 | 假设 | 发布局/秒 | 有效秒 | 预留秒 | 时间上界 | 含磁盘新增 | 累计 |
|---|---|---:|---:|---:|---:|---:|---:|
{cap}

## 封存

{j['jobs']} 个受监控作业共 {j['cpuHours']:.2f} 核时。另有构建、只读旧库扫描和打包，不计入该数。作业峰值承诺内存 {j['high']/1e9:.2f} GB，最低可用内存 {j['ram']/1e9:.2f} GB，最低可用盘 {j['free']/1e9:.2f} GB。3 次非零退出均已单列，分别为离线读者、反例和影子计数，实验树剩余进程 0。封存 {seal['files']:,} 文件、{seal['bytes']/1e9:.3f} GB。见 [独立复算](audit.json)、[重资产清单承诺](closed.json)、[复现说明](../../experiments/outer-perf-1/README.md) 和 [恢复手册](OPS.md)。本地交付提交号由 `git log -1 --format=%H -- docs/outer-perf-1/REPORT.md` 查询，随交付消息报告。无推送、无晋级，未留下生产触发器。
"""
 put(X/'REPORT.md',head+h)
if __name__=='__main__':deliver()
