"""Post-seal report from second-reader aggregates. All denominators are explicit."""
from foundation import *
def csvrows(k):
 return list(csv.DictReader((X/'tables'/f'{k}.csv').open(encoding='utf-8-sig')))
def pct(x):return f'{float(x)*100:.2f}%'
def scheduling(prod):
 receipts=next((X/'tmp').glob('core-split-*.jsonl'))
 logs=[orjson.loads(x)for x in receipts.read_bytes().splitlines()]
 assert len(logs)==7 and all(x['Affinity']==255 and x['Applied']==x['TargetCount']==42 for x in logs)
 put(X/'scheduling.json',dict(log=fh(receipts),renewals=[{k:x[k]for k in ('Time','Qualified','Affinity','Applied')}for x in logs],
  start4='18:22:34',start6='18:26:27',localDate='2026-12-23',policy='temporary 4 then 6 of 10 DATA Python producers and their direct native workers on logical CPUs 0–7; other producers unrestricted'))
 def group(first,end):
  rows=prod[first-1:end]
  return sum(int(x['accepted'])for x in rows)/sum(float(x['seconds'])for x in rows)
 return f"""### 生产速率和临时调度

XL 在 18:17:50 收到手动暂停，当时已处于等待下一档的状态。暂停后第 107 个新增块仍为 {group(107,107):.2f} 局/秒。18:22:34 对 10 个 DATA 生产单元中的 4 个及其原生子进程临时指定性能核，此后第 108–109 块合计 {group(108,109):.2f} 局/秒。18:26:27 扩至 6 个，第 111–112 块合计 {group(111,112):.2f} 局/秒。第 111 块至末块合计 {group(111,len(prod)):.2f} 局/秒。分母取相应生产块的工作墙钟之和，分子为合格世界。

在 7 次更换工作池时重新应用同一临时设置。[记录](scheduling.json)列出重绑时点。未修改系统全局设置、战斗预算、样本或证明。达到停点后生产进程和调度助手均正常退出。区段间未随机分配，仍会受不同世界难度、后台负荷和功耗影响，不能将全部提速归因于单一因素。"""
def run():
 closed=read(U/'closed.json');assert closed['audit']==fh(X/'audit.json')
 z=read(X/'summary.json');audit=read(X/'audit.json')
 out={d['group']:d for d in z['outcomes']};c={(v['group'],v['scope']):v for v in z['coverage']}
 train=out['combined'];new=out['training'];old=out['legacy'];dev=out['development']
 assert old['complete']+new['complete']==32768==train['complete']
 history=read(U/'historical.json');st=read(U/'streams.json');p=read(U/'engineering/pilot.json')
 f=load(p['formal']);assert len(f)==8 and len(p['negative'])==18 and all(p['negative'].values())
 cold=csvrows('cold');assert len(cold)==15
 assigned=csvrows('admission');prod=[r for r in assigned if r['role']=='training'];seconds=sum(float(x['seconds'])for x in prod)
 speed_note=scheduling(prod)
 meters=csvrows('resources');core=sum(float(x['core_s']or 0)for x in meters);disk=min(int(x['free_min'])for x in meters if x['free_min'])
 lo=min(int(x['available_ram_min'])for x in meters if x['available_ram_min']);commit=max(int(x['job_commit_peak'])for x in meters if x['job_commit_peak'])
 def row(k):
  q=out[k]
  return f"| {k} | {q['assigned']:,} | {q['complete']:,} | {q['caps']} | {q['native']} | {q['n000']:,} | {q['n100']:,} | {q['n110']:,} | {q['n111']:,} | {pct(q['clear2_complete'])} | {pct(q['clear2_min'])} – {pct(q['clear2_max'])} |"
 body='\n'.join(row(k)for k in ['legacy','training','combined','development','pilot'])
 def coverage(k):
  u=c[k,'qualified']
  return f"| {k} | {u['menus']:,} | {u['supported']:,} | {pct(u['support_rate'])} | {u['projected_options']:,} | {u['masked_options']:,} | {u['zero_menu']} | {u['zero_projected']} | {pct(u['skip_rate'])} | {u['starts']:,} |"
 cov='\n'.join(coverage(k)for k in ['legacy','training','combined','development','pilot'])
 d=c['combined','qualified'];fresh=c['training','qualified'];legacy=c['legacy','qualified']
 begins=c.get(('training','unresolved'),{}).get('starts',0)
 views=d['view_bytes'];fn=sum(v['battles']for v in f);cf=sum(int(v['rooms'])for v in cold)
 def empty_gap(j):
  return ' | '.join(str(d.get(f'legacy_empty_{j}_{k}',0))for k in ('pre','post','candidate'))
 sums='\n'.join(f"| {name} | {r['worlds']:,} | {r.get('legacy','')} | {r.get('fresh','')} | `{r['hash'][:16]}` |"for name,r in sorted(audit['snapshots'].items(),key=lambda q:q[1]['worlds']))
 resources=dict(wallHours=(datetime.fromisoformat(closed['stop']).timestamp()-datetime.fromisoformat(START).timestamp())/3600,production=seconds,core_s=core,
    new_worlds=new['complete'],pilot_starts=p['pilotTotals']['battles'],pilot_fresh_repeat=fn,cold_repeated=cf,fresh_qualified=fresh['starts'],fresh_unresolved_observed=begins,
    archive_bytes=closed['bytes'],stats_only='supervised workers, see resources CSV',diskMinimum=disk,ramLow=lo,peakCommit=commit)
 put(X/'cost.json',resources)
 put(X/'source-lock.json',dict(history=history['group'],exposure=history['exclude'],version=read(U/'identity.json')['official'],identity=fh(U/'identity.json'),
   release=fh(U/'release.json'),baseline=HEAD,counts=st['counts'],blindCommitment=st['blindXL1'],aliasBefore=st['before'],aliasAfter=st['after']))
 put(X/'receipts.json',dict(evidence=z['evidence'],pilot=p,formal=f,snapshots=audit['snapshots'],verification=closed['inventory']))
 put(X/'REPORT.md',f"""# OUTER-DATA-1 正式策略两幕自然经验库

## 交付结论

按冻结口径收齐 **{train['complete']:,} 个独立训练世界**。其中复用历史 {old['complete']:,} 个，本轮新增 {new['complete']:,} 个。实际分配 {train['assigned']:,} 个，技术未决 {train['unresolved']} 个。单独留出历史开发 {dev['complete']:,} 个和工程 64 个。经验库不训练或晋级模型。另行授权的 XL 使用只读快照，其资源和实验结论另报。

正式基点 `{HEAD}`，v0.113.0，Ironclad A10 NoSL 两幕。P2 β=1 处理路线与普通营火，B-XL@32000 沿用原菜单覆盖，其余走 REP-5。战斗保持 B2-NBC，仅第二幕精英及 Boss 经正式规则分派 ALL96-26121911。每局保留 2,500 步上限与 FULL 验证。生产身份和发布清单摘要见 [身份单](source-lock.json)。

## 来源与分母

重新核查 BV8 11,776 个训练身份。前 3,584 个保留既有开发用途。余下 8,192 个按后续用途排除了 {history['group']['rejected']:,} 个，再对 {old['assigned']:,} 个逐一回读，其中 {old['caps']} 个达到步限。各排除理由可重叠，不能求和。BV9 P 策略、旧确认流、分支和单战不转为训练。以已占用别名链和低 32 位核对分区。原有 {st['before']:,} 个占用键，登记后 {st['after']:,} 个，预占而未用的尾段仍保留。独立确认只登记承诺，未生成轨迹。见 [历史批次](tables/history.csv) 与 [资产清点](tables/sources.csv)。

每个合格世界在四种结局中只计一次。三位依次代表击破第一幕、进入第二幕 Boss、击破第二幕。完整比例按完整局计算。全分配界只对该目标未知的身份取两个极端。

| 来源 | 分配 | 完整 | 步限 | 原生故障 | 000 | 100 | 110 | 111 | 两幕完整比例 | 两幕全分配界 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
{body}

历史与新增两幕比例差为 {(new['clear2_complete']-old['clear2_complete'])*100:+.2f} 个百分点。两者来源、用途筛选和起始流不同，不能据此归因策略变化。完整分母、三头极值和技术未决见 [结局](tables/outcomes.csv) 与 [未决](tables/unresolved.csv)。所有新增分配按原序入账，未决不重玩。为补足合格缺口顺序向后多用 {new['assigned']-new['complete']} 个新身份。

## 覆盖与特征

| 来源 | 卡奖菜单 | 已验证选牌 | 覆盖 | 候选投影 | 未选屏蔽 | 零菜单世界 | 零可投影世界 | 菜单跳过率 | 战斗入口 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
{cov}

合格训练局合计 {d['decisions']:,} 次局外决策，{d['rows']:,} 行可索引状态与投影。三头有效数分别为 {d['mask1']:,}、{d['mask2']:,}、{d['mask3']:,}。只向真实经历状态或实际执行的合法投影发放监督。特殊屏幕保留原菜单、选择和回退原因。按幕、Boss、房型和触发机制分别见 [Boss](tables/boss.csv)、[房型](tables/room.csv)、[决策](tables/reasons.csv)、[覆盖](tables/coverage.csv)。

已公开但原字段为空的行，按训练世界中实际出现的次数统计。候选列含所有合法投影，不能当作独立开局。原模型复核始终读旧字段。新输入按当时原生揭晓事件决定公开 Boss。

| 幕 | 操作前 | 操作后 | 候选 |
|---|---:|---:|---:|
| 1 | {empty_gap(1)} |
| 2 | {empty_gap(2)} |

## 实验与复核

- 先导 64 个工程世界，{p['pilotTotals']['battles']:,} 场战斗。另从正式入口反序复跑 8 个世界、{fn} 场战斗，逐项核对完整动作与签名。18 项负测通过。抽查并发追加期间旧索引与批次摘要不变。
- 每个合格局均通过 FULL、独立原生回读和第二读者。合格训练集逐操作交叉核对 {d['p2_verified']:,} 次 P2 决策和 {d['bxl_verified']:,} 次 B-XL 选牌。B/C 通过数分别为 {d['b_passed']:,}、{d['c_passed']:,}。另对开发、历史、新源各 5 局冷启动复演，共 {cf} 场战斗、{sum(int(q['actions'])for q in cold):,} 步，包含手牌和搜索回执。[冷载记录](tables/cold.csv) 和 [完整性审计](audit.json) 提供证据。
- 放量前后出现同名模块导入和工作目录解析冲突。使用隔离分派入口恢复，同一发布身份和策略参数不变。原始尝试见外置 events 和 meter。排查不改变世界处置结果。
- 历史训练复用 {legacy['starts']:,} 个战斗入口，本轮合格新训练局实际发生 {fresh['starts']:,} 场战斗，另有 {begins} 个可读未决入口。无可读原生轨迹的故障仅计票据。工程先导和上述复演分列。读带验真、同根引用与条件样本不计为新增自然局。

## 时间、空间和使用

开始 {START}，重资产封存 {closed['stop']}，相距 {resources['wallHours']:.2f} 小时。新增生产块处理合计 {seconds/3600:.2f} 小时，按合格世界计 {new['complete']/seconds:.3f} 局/秒。受监控作业树合计 {core/3600:.2f} 核时，峰值作业承诺内存 {commit/1e9:.2f} GB，系统最低可用内存 {lo/1e9:.2f} GB，最低可用磁盘 {disk/1e9:.2f} GB。XL 独立计量。未纳入作业树的准备、额外清点及打包脚本不计入核时。重资产文件内容 {closed['bytes']/1e9:.3f} GB，训练视图 {views/1e9:.3f} GB，历史轨迹按哈希引用。[分块](tables/admission.csv) · [速度](tables/windows.csv) · [计量](tables/resources.csv)。

{speed_note}

| 索引 | 世界 | 旧 | 新 | SHA-256 前缀 |
|---|---:|---:|---:|---|
{sums}

[数据字典与读取示例](DATA.md) · [状态与恢复](OPS.md) · [验真凭据](receipts.json) · [原始任务书](handoff/OUTER-DATA-1.md)。本轮已关账，所有身份与历史资产保留。原始证据与模型监督接口分离。独立确认仍关闭。
""")
 put(X/'README.md',"""# OUTER-DATA-1

[报告](../../docs/outer-data-1/REPORT.md) · [数据字典及实际加载范例](../../docs/outer-data-1/DATA.md) · [断点协议](../../docs/outer-data-1/OPS.md)

在此目录执行 `python -B -X utf8 reader.py n2048 96`，以固定快照抽取 96 行。执行 `python -B -X utf8 od1_seal.py test` 校验轻量文件及外部父依赖。重资产位于 STS2_ASSET_ROOT 下 experiment-logs/outer-data-1/run01。只读，生产入口已关账。""")
 print('report',train['complete'],len(assigned),resources)
if __name__=='__main__':run()
