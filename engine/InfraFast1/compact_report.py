"""Report the extension only for measured, certified configurations."""
from evidence import acceptance, read, summarize, sensors, resources
from fast1_paths import ARMS,OUT,save
from plot_curves import graph


def section(link,table):
    if not all((OUT/f'accept-compact-{a}-8-compact-0-32.json').exists() for a in ARMS):
        return [],None
    checks=acceptance('compact')
    L=['## 追加实验中的公开卡牌压缩','',
       '每个菜单有一张仅在该菜单内有效的卡牌事实表。相等性使用完整 CardFact 的原生等值比较，'
       '牌堆槽位、手牌顺序、重复数、已知牌序和未知多重集分开保留。其余公开字段保留原表示。'
       '物理状态去重仍核对完整 CombatState。Python 在旧 C 调用前展开原候选，并仅在当前消息内复用同一事实对象的编码。'
       '原生实际部署另外展开所选终点以核对物理结算。常驻核验进程独立从种子重放动作带。','',
       '同一构建还在搜索队列唯一拥有 Driver 时转移所有权，无兄弟入队时直接保留返回的 Frame。'
       '动作合法性和物理键逐次经过原生 step 核查。ρ=0 的战斗分支省去未进入 logits 的原始行汇总及一次未使用的局部记忆输出。'
       '同次前向中，相同实体槽承担相同来源或目标角色时只做一次对应投影。'
       '逐分支探针仍与完整冻结 U5313 的每一个 logit 核对浮点位。','']
    rows=[]
    for arm in ARMS:
        rs=read(OUT/f'accept-compact-{arm}-8-compact-0-32.json')['batches'][0]['rows']
        old=read(OUT/f'accept-{arm}-8-optimized-0-32.json')['batches'][0]['rows']
        val=lambda group,k:sum(r['clock'].get(k,0) for r in group)
        rows.append([arm,checks[arm]['counts']['worlds'],val(rs,'compact_board_checks'),val(rs,'open_logits_checked'),
           f"{val(rs,'board_original_json_ns')/1e6:.1f} → {val(rs,'board_compact_json_ns')/1e6:.1f}",
           f"{val(old,'request_bytes')/2**20:.1f} → {val(rs,'request_bytes')/2**20:.1f}",
           f"{val(rs,'expand_cards_ns')/1e6:.1f}"])
    L+=table(['预算','全世界对照','构造时逐项还原的边界','逐位 logits','边界 JSON 累计毫秒 原→紧凑',
              '公开请求 MiB 前版→紧凑','Python 展开累计毫秒'],rows)
    L+=['构造微测逐次反转先后次序，包含边界事实表构造，独立核对每个展开后的公开字段。请求字节包含局外消息。'
       '输入、完整候选、评分、排序、平局、实际带、转移及核验的规范字节再次与原版一致。','']
    summary={}
    paired=[]
    samples=sorted(sensors(),key=lambda s:s['epoch'])
    for n in (1,8,16):
        for arm in ARMS:
            group={}
            for mode in ('original','compact'):
                files=[OUT/f'compact-{arm}-{n}-{mode}-{r}.json' for r in (0,1)]
                if not all(p.exists() for p in files):
                    continue
                ds=[read(p) for p in files]
                warm=[b for d in ds for b in d['batches'][1:]]
                cold=[d['batches'][0] for d in ds]
                group[mode]=dict(cold=summarize(cold),warm=summarize(warm),
                                 resources=dict(cold=resources(cold,samples),warm=resources(warm,samples)),
                                 compared=sum(d['compared_experiences'] for d in ds),
                                 warm_by_rep=[32*(len(d['batches'])-1)/sum(b['wall'] for b in d['batches'][1:]) for d in ds])
            if len(group)!=2:
                continue
            summary[f'{arm}/{n}']=group
            a,b=group['original'],group['compact']
            x,y=a['warm'],b['warm']
            paired.append([arm,n,f"{a['cold']['worlds_s']:.2f} → {b['cold']['worlds_s']:.2f}",
                        f"{x['worlds_s']:.2f} → {y['worlds_s']:.2f}",f"{y['worlds_s']/x['worlds_s']:.2f}×",
                        ' / '.join(f'{v/u:.2f}×' for u,v in zip(a['warm_by_rep'],b['warm_by_rep'])),
                        f"{x['cpu_fight']:.3f} → {y['cpu_fight']:.3f}",f"{y['fights_s']:.1f}",
                        f"{y['p50']:.2f}/{y['p95']:.2f}"])
    L+=['独立矩阵重新运行原版和紧凑版，每格按原→优、优→原重复，16 通道每次冷启动后连续三遍暖态，1/8 通道各一遍。'
        '各遍均压缩落盘并与同世界原版逐份核对。下面只汇总两个方向均已完成的格子。','']
    L+=table(['预算','通道','冷态 幕/秒 原→优','暖态 幕/秒 原→优','合并倍数','正/反序倍数','CPU 秒/战 原→优',
              '优 战/秒','优 P50/P95 秒'],paired)
    if paired:
        perf=[]
        for key,group in summary.items():
            a,b=(group[m]['warm'] for m in ('original','compact'))
            perf.append([key,f"{a['wall']:.1f} → {b['wall']:.1f}",f"{a['job_cpu_pct']:.1f} → {b['job_cpu_pct']:.1f}",
                         f"{a['fights_s']:.2f} → {b['fights_s']:.2f}",f"{a['clears_s']:.2f} → {b['clears_s']:.2f}"])
        L+=table(['预算/通道','暖态总墙钟秒 原→优','作业 CPU % 原→优','战斗/秒 原→优','Boss 通关/秒 原→优'],perf)
        packets=sum(x['compared'] for g in summary.values() for x in g.values())
        L += [f'上述正反两次均完成的配置共逐份核对 {packets:,} 条完整落盘经验。每种配置的冷暖态逐世界延迟、整机 CPU/GPU 利用率、显存及可用内存采样见曲线账本。','']
    if all(f'{a}/16' in summary for a in ARMS):
        base=summary['A32/16']['original']['warm']['worlds_s']
        L+=['16 通道以本组原版 A32 的 '+f'{base:.2f} 幕/秒为基准，'+
            '，'.join(f"{a} 紧凑版为 {summary[f'{a}/16']['compact']['warm']['worlds_s']/base:.3f}×"
                      +('，达到该吞吐' if summary[f'{a}/16']['compact']['warm']['worlds_s']>=base else '，低于该吞吐')
                      for a in ('O64','O96'))+'。','']
        headline='追加实验在同面板通过完整一致性验收。16 通道计入独立核验和经验写盘，'+ '、'.join(
            f"{a} 紧凑版 {summary[f'{a}/16']['compact']['warm']['worlds_s']:.2f} 幕/秒（同组原版的 "
            f"{summary[f'{a}/16']['compact']['warm']['worlds_s']/summary[f'{a}/16']['original']['warm']['worlds_s']:.2f}×）" for a in ARMS)+'。'
        consistent=[]
        for a in ARMS:
            pair=summary[f'{a}/16']
            if all(y/x>=1.5 for x,y in zip(pair['original']['warm_by_rep'],pair['compact']['warm_by_rep'])):
                consistent.append(a)
        L+=[('两次配对均达到 1.5× 的预算为 '+ '、'.join(consistent)+'。') if consistent else
            '三个预算均有至少一次配对低于 1.5×。','']
        times=[]
        for a in ARMS:
            hot=summary[f'{a}/16']['compact']['warm']
            c=hot['clock']
            times.append([a,*[f'{c[k]/hot["worlds"]/1e6:.1f}' for k in
                        ('native_collect_wall_ns','search_generation_ns','c_forward_ns','c_encode_pack_other_ns','audit_ns','archive_ns')]])
        L+=['紧凑版暖态单通道累计处理一幕的平均毫秒数如下，搜索生成与 C 均包含在收集总计内。','']
        L+=table(['预算','收集总计','搜索生成','C 前向','C 编码等','独立核验','写盘'],times)
        o96=summary['O96/16']['compact']['warm']['clock']
        L += [f"O96 的搜索生成占紧凑版原生收集区间 {100*o96['search_generation_ns']/o96['native_collect_wall_ns']:.1f}%，"
              f"旧 C 前向占 {100*o96['c_forward_ns']/o96['native_collect_wall_ns']:.1f}%。"
              '以这些实测区间衡量，剩余最大开销位于搜索分支生成。','']
    else:
        headline=None
    schedule=OUT/'compact-schedule.json'
    deferred=read(schedule)['deferred'] if schedule.exists() else []
    if deferred:
        L += [f'追加矩阵在绝对截止前留下归档时间，未执行的配置共有 {len(deferred)} 次。 [调度记录]({link}/compact-schedule.json)','']
        partial=[]
        for n in (1,8,16):
            for arm in ARMS:
                if f'{arm}/{n}' in summary:
                    continue
                for r in (0,1):
                    files=[OUT/f'compact-{arm}-{n}-{m}-{r}.json' for m in ('original','compact')]
                    if all(p.is_file() for p in files):
                        values=[summarize(read(p)['batches'][1:])['worlds_s'] for p in files]
                        partial.append([arm,n,'反序' if r else '正序',f'{values[0]:.2f}',f'{values[1]:.2f}',f'{values[1]/values[0]:.2f}×'])
        if partial:
            L += ['仅完成一个方向的配对另列，保留其实际吞吐及重复次数。','']
            L+=table(['预算','通道','已完成方向','原幕/秒','紧凑幕/秒','倍数'],partial)
    save(OUT/'compact-curves.json',dict(paired=summary,accepted=checks,deferred=deferred))
    lanes=[n for n in (1,8,16) if all(f'{a}/{n}' in summary for a in ARMS)]
    if len(lanes)>=2:
        flat={f'{key}/{mode}':v for key,group in summary.items() for mode,v in group.items()}
        graph(flat,'compact','compact-scaling.png',lanes)
        L+=[f'![追加矩阵的持续吞吐和每场 CPU 成本]({link}/compact-scaling.png)','']
    L += [f'[追加实验的冷暖分项、反序重复与一致性计数]({link}/compact-curves.json)','']
    return L,headline
