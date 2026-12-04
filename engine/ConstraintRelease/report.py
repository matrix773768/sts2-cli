"""Verify REP-12E artifacts and publish the bounded research result."""

import time

from contract import ASSET, BASE, END, EXE, HERE, OUT, PREV, REPO, REPRODUCTION, START, freeze, read, sha, write


def get(name):
    path=OUT/(name+'.json')
    return read(path) if path.is_file() else None


def link(file,label):
    return f"[{label}](../experiments/{OUT.name}/{file})"


def matrix(headers,rows):
    row=lambda items:'| '+' | '.join(map(str,items))+' |'
    return '\n'.join([row(headers),row(['---']*len(headers)),*(row(r) for r in rows)])


def interval(r,digits=3):
    def fmt(v):return f'{v:+.{digits}f}'
    return f"{fmt(r['mean'])} [{fmt(r['ci95'][0])}, {fmt(r['ci95'][1])}]"


def paired(panel,left,right):
    key=right+'-'+left
    if key in panel['pairs']:
        return panel['pairs'][key]['all']
    entry=panel['pairs'][left+'-'+right]['all']
    def inv(value):return dict(value,mean=-value['mean'],ci95=[-x for x in reversed(value['ci95'])])
    return dict(hp=inv(entry['hp']),win=inv(entry['win']),rescues=entry['new_deaths'],new_deaths=entry['rescues'])


def verify_record(record):
    p=ASSET/record['path']
    assert p.stat().st_size==record.get('bytes',record.get('size')) and sha(p)==record['sha256'],p
    return p


def verify(gate,build,panels,menus):
    contract=freeze()
    assert time.time()<END and sha(PREV/'diagnostic-pause-index.json.gz')==contract['previous_pause']
    assert sha(PREV/'formal-seal.json')==contract['previous_seal']
    exe=verify_record(build['executable'])
    assert exe==EXE
    assert all(sha(HERE/'native'/file)==digest for file,digest in build['sources'].items())
    receipts=[read(path) for path in sorted(OUT.glob('job-*.json'))]
    assert receipts and all(r['drained'] and r['end']<=END for r in receipts)
    if gate:
        assert gate['native_exe']==build['executable']
        verify_record(gate['raw'])
    for ledger in panels:
        assert ledger['all_native']
        for entry in ledger['arms'].values():
            arm=read(verify_record(entry['artifact']))
            assert arm['all_native'] and arm['rows']==ledger['battles']
            for block in arm['blocks']:verify_record(block)
    for m in menus:
        assert m['all_native']
        verify_record(m['artifact'])
    return receipts


def engineering(gate):
    if not gate:return ['工程验收未完成，能力结果保持空缺。','']
    evidence=read(ASSET/gate['raw']['path'])
    witness=evidence['witnesses'].get('recursive_different_route')
    lines=[f"J 与 R 在 {gate['shared_reference_roots']} 个预算×公开根的配对中得到完全相同的参考路线及退出原因。每个配对分别扰动隐藏牌序和 RNG，比较公开输入、菜单、路径及实际首动作。{gate['certified_routes']:,} 条去重物理路线通过独立强制重放及 C 或终局一致性检查。","",
      matrix(['臂','物理上限','根','随机屏障根','参考失败仍有候选','物理转移','逻辑展开','缓存命中','新增/删除','跨维闭合','深分支独有路线'],[
        [p['arm'],p['cap'],s['roots'],s.get('rng_barrier',0),s.get('ref_failed_but_candidates',0),s['steps'],s['logic_nodes'],s['cache_hits'],
         f"{s.get('dynamic_add',0)}/{s.get('dynamic_delete',0)}",s.get('cross_dimension_closed',0),s.get('deep_unique_routes',0)]
        for p in gate['panels'] for s in [p['stats']]]),"",
      "深分支独有路线要求实际原生闭合、继承至少两类约束，并且在同根本轮深度零或一的已闭合路线里没有出现。这个判据检验算法实际运行到了多维递归，覆盖范围由本轮预算限定。",
      "", "物理重放独立绑定代表路线的卡牌与敌人实例，并复核显式使用、排除、目标和顺序。中途新建实例的约束保留引入该实例的精确物理前缀。子分支退回更早处时必须经过此前缀，冲突明确记账。 "+link('engineering.json','工程证据和完整公开见证索引'),""]
    if not gate['passed']:lines.extend([f"未通过的见证项为 {', '.join(gate['missing'])}。",''])
    depth=sorted(x['stats'].get('max_depth',0) for x in evidence['checks'] if x['arm']=='R' and x['cap']==40)
    if depth:
        lines.extend([f"R40 的各根最大递归深度中位数为 {depth[len(depth)//2]}，90% 分位为 {depth[int(.90*(len(depth)-1))]}，观测最大值为 {depth[-1]}。度量单位为一条假设祖先链上连续施加的显式变更。",''])
    if witness:
        q=witness['q']
        t=witness['trace']
        lines.extend([f"世界 {q['seed']} 的 {q['enc']} 提供了完整祖先链。先解除用牌限制，再重用长度为 {len(t['anchor'])} 的物理前缀更换目标，最终闭合为 C。独立原生重放核对了两个决定和同一 C。",''])
    return lines


def diagnosis(general,divergence,cases):
    lines=[]
    for title,m,f in [('一般共根',general,'menus-general'),('首次分歧',divergence,'menus-divergence')]:
        if not m:
            lines.extend([f'{title}面板未完成。',''])
            continue
        lines.extend([f"{title}面板使用 {m['roots']} 个公开根，合计 {m['routes']:,} 条原生核验路线。候选排序和选择误差来自同一实际分支遇到的一次冻结 U5313 续行。",
        '',matrix(['臂','完整路线','不同公开 C','原生部署根','A 精确路线覆盖','K 精确路线覆盖','可评分但无参考的根','部署后短缺 HP'],[
          [a,s['full_routes'],s['native_C'],s['deployed'],f"{s['A_same_physical_route']}/{s['A_deploy_roots']}",f"{s['K_same_physical_route']}/{s['K_deploy_roots']}",
           s['unavailable_with_candidates'],'—' if v['deployed_shortfall'] is None else f"{v['deployed_shortfall']:.3f}"]
           for a,v in m['arms'].items() for s in [v['counts']]]),''])
        ceiling=m['menu_ceiling'].get('R-J')
        if ceiling:lines.extend([f"两臂都产生完整菜单的根上，R 相对 J 的菜单内最佳实际续行差为 {interval(ceiling)} HP。统计上限使用已知结果，保留给离线归因。",''])
        support=m['prior_support']
        lines.extend([matrix(['实际部署来源','根','Actor 贪心补全集合相同','J 提议/尝试同集合','J/R 闭合原路线','条件目标命中','与学习顺序强冲突'],[
          [a,s['roots'],s['exact_set'],f"{s['static_subset_proposed']}/{s['static_subset_tried']}",f"{s['static_exact_closed']}/{s['recursive_exact_closed']}",
           f"{s['target_is_actor_top']}/{s['selected_target_slots']}",f"{s['soft_conflicting_orders']}/{s['selected_order_pairs']}"]
           for a,s in support.items()]),'',
           matrix(['臂','生成/尝试/满足约束闭合','排序正确率','评分最高选项短缺 HP','未部署时最高分路线相对实际动作 HP'],[
             [a,f"{s.get('hypotheses_generated',0)}/{s.get('hypotheses_attempted',0)}/{s.get('hypotheses_closed',0)}" if a in 'JR' else '—',
              f"{s.get('order_correct',0)/s['ordered_pairs']:.1%}" if s.get('ordered_pairs') else '—',
              f"{v['score_argmax_shortfall']:.3f}" if v['score_argmax_shortfall'] is not None else '—',
              f"{v['blocked_prediction_advantage']:+.3f}" if v['blocked_prediction_advantage'] is not None else '—']
             for a,v in m['arms'].items() for s in [v['counts']]]),'',link(f+'.json',title+'候选、先验及部署账本'),''])
    if cases:
        value=paired(cases,'J40','R40')
        ledgers=cases['arms']
        lines.extend([f"18 场按 REP-12D 的退化结果挑出的历史病例均重新执行 A/K/J/R。J40 和 R40 的现场平均结算 HP 为 {ledgers['J40']['groups']['all']['hp']:.2f} 和 {ledgers['R40']['groups']['all']['hp']:.2f}，差 {interval(value['hp'])}。报告保留完整公开观测、候选、分数和原生实际路线。病例用于诊断。 "+link('failure-cases.json','18 场代表病例账本')+' · '+link('case-differences.json','各病例实际首处分歧'), ''])
    return lines


def index_cases(panel):
    if not panel:return
    arms={}
    for label,index in panel['arms'].items():
        blocks=read(ASSET/index['artifact']['path'])['blocks']
        arms[label]=[r for f in blocks for r in read(ASSET/f['path'])['rows']]
    records=[]
    for a,k,j,r in zip(*(arms[s] for s in ('A32','K','J40','R40')),strict=True):
        assert len({(x['world'],x['offset']) for x in (a,k,j,r)})==1
        delta=next((i for i,(u,v) in enumerate(zip(j['actions'],r['actions'])) if u!=v),None)
        def at(row):
            if delta is None:return None
            x=row['states'][delta]
            idx=x['native']
            label=next((name for slot,name in zip(x['physical'],x['menu']) if slot[2]==idx),str(idx))
            plans=[m for m in row['full_search'] if m['step']==delta or 'chosen' in m and m['step']<=delta<m['step']+len(m['options'][m['chosen']]['actions'])]
            menu=plans[-1] if plans else None
            return dict(action=label,native=idx,query=menu['step'] if menu else None,cut=menu.get('reference_exit') if menu else None,
                        deployed=bool(menu and 'chosen' in menu),candidate_count=len(menu['options']) if menu else None)
        records.append(dict(world=r['world'],entry_offset=r['offset'],room=r['room'],encounter=r['enc'],
            HP=dict(A=a['hp'],K=k['hp'],J=j['hp'],R=r['hp']),first_JR_divergence=delta,J=at(j),R=at(r)))
    write(OUT/'case-differences.json',dict(cases=records,same_source=True,all_native=True))


def capacity(panel,title,file):
    if not panel:return [f'{title}未完成。','']
    arms=panel['arms']
    lines=[f"{title}覆盖 {panel['worlds']} 个来源世界、{panel['battles']} 场共同战斗。全程核对实际物理动作、原生 C、结算 HP、胜负及资源。每百次转移的 C 按回合内不同非终局公开边界计数，可部署率按完整物理路线计数。逐臂计时从共同模型预载后开始，包含原生工作器启动及独立核验。执行与核验秒数分列于账本。","",
        matrix(['臂','结算 HP','死亡','物理转移/战','C/百转移','可部署完整路线/百转移','逻辑展开/战','缓存命中/战','Actor 前向/战','CPU 秒/战','面板墙钟秒'],[
          [name,f"{m['hp']:.3f}",m['death'],f"{v['transitions_per_battle']:.1f}",f"{v['C_per_100']:.2f}",f"{v['deployable_routes_per_100']:.2f}",
           f"{w.get('logic_nodes',0)/n:.1f}" if name[0] in 'JR' else '—',f"{w.get('cache_hits',0)/n:.1f}" if name[0] in 'KJR' else '—',
           f"{cost['workload'].get('actor_calls',0)/n:.2f}",f"{cost['cpu']/n:.3f}" if not cost['prior_shards'] else '—',f"{cost['wall']:.1f}"]
          for name,v in arms.items() for m,cost,w in [(v['groups']['all'],v['costs'],v['workload'])] for n in [panel['battles']]]),"",
        matrix(['比较','平均结算 HP 差［世界配对 95% 区间］','救回/新增死亡'],[
          [right+'−'+left,interval(s['hp']),f"{s['rescues']}/{s['new_deaths']}"]
          for left,right in [('J24','R24'),('J40','R40'),('J64','R64'),('A32','J40'),('A32','R40'),('K','R40'),('A32','R64'),
                              ('O48','R24'),('O64','R40'),('O96','R64')]
          if left in arms and right in arms for s in [paired(panel,left,right)]]),"",
          link(file,title+'完整成本账本及分层区间'),'']
    return lines


def main():
    build=get('build')
    gate=get('engineering')
    general=get('menus-general')
    divergence=get('menus-divergence')
    dev_expanded=get('developer-expanded')
    supp_expanded=get('supplement-expanded')
    open_contract=get('open-curve-contract')
    dev=dev_expanded or get('developer')
    supp=supp_expanded or get('supplement')
    cases=get('failure-cases')
    receipts=verify(gate,build,[p for p in (dev,supp,cases) if p],[p for p in (general,divergence) if p])
    if open_contract:
        verify_record(open_contract['raw_open'])
        verify_record(open_contract['frozen_A'])
    index_cases(cases)
    headings=['# REP-12E　组合约束解除搜索','']
    for title,p in [('原开发复测',dev),('新开发来源',supp)]:
        if p and 'J40' in p['arms'] and 'R40' in p['arms']:
            hp=paired(p,'J40','R40')['hp']
            headings.append(f"{title}中，R40 相对 J40 的结算 HP 差为 **{interval(hp)}**，覆盖 {p['battles']} 场同根战斗。")
    if dev and supp and all('R64' in p['arms'] and 'J64' in p['arms'] for p in (dev,supp)):
        high=[paired(p,'J64','R64')['hp'] for p in (dev,supp)]
        headings.append(f"64 转移档的 R−J 差在两个面板分别为 **{interval(high[0])}** 和 **{interval(high[1])}** HP。")
    headings+=['','## 合同与实现','',
        '以 `'+BASE[:7]+'` 为基点。J/R 冻结 REP-12D Actor、旧大规模 C 评价器、U5313、B-XL@32000 与 REP-5。两个新臂各查询只用一次原样 Actor 前向，同一原生盲化模拟器、参考预算和部署条件。参考路线未闭合时保留已闭合菜单并回退 U5313。真正未知的抽牌与 RNG 截断相应分支。实际揭晓后从新的公开状态搜索。冻结 K1 仍使用历史主动揭晓合同，A32 维持旧开放搜索预算及策略身份。', '',
        'J 在根部从槽位条件用牌得到束搜索子集，并增加单牌与空组。每个保留子集均可生成自己的目标和顺序变体。候选以固定静态计划原生执行，目标失效时尝试该计划的备选目标。', '',
        'R 用精确物理路径保留模拟前缀，用另一个身份保存约束假设。根部以软组合开始。出牌前按槽位顺序临时补全集合，再用已发生的目标绑定和当前原生可行性解析本步。资源、牌区及实际可行性变化可使剩余组合增加或删除卡牌。非致死 HP 或 Power 变化若未改变可行性，主要仍由根部预测表达。四个头分开使用。候选价值在搜索结束后参与部署。', '',
        'R 的统一队列轮换用牌、目标、顺序和其他原生操作。子假设继承显式约束，并可派生含不同维度改动的下一代假设。用牌和顺序影响较早的补全时回退至根或实例首次见到的前缀。目标选择延迟到出牌点。限制物理转移、逻辑展开、生成及尝试次数。J/R 共享物理预算，精确重复物理路线合并，公开投影相同的不同物理路线均保留。原生已闭合而显式约束未满足的路线保留给共同评价器，约束失败独立记账。', '',
        matrix(['系统','实际搜索组织','中间状态与部署'],[
            ['12A.1 开放','扩展原生完整回合路线，依赖 U5313 和冻结 C','有可比参考时部署，原主动揭晓合同不启用'],
            ['K1','三头组合 Actor，根部提出用牌集合、目标和偏序，物理前缀缓存','重绑目标并释放弱顺序，保留历史主动揭晓'],
            ['12D','四头 Actor，主要在根部预生成单维变体，分维度扣预算','选择性重评分能增牌，已选剩余牌以并集保留，允许无参考承诺'],
            ['J','同一四头 Actor，根部为每个子集生成目标和顺序变体，共享预算','静态目标排序可重绑原生合法目标，统一参考和冻结回退'],
            ['R','同一四头 Actor，物理前缀与剩余假设分离，多维子分支可再派生','局部补全可增可删，显式约束随子分支继承，统一参考和冻结回退']]),'',
        link('protocol.json','冻结合同和权重身份')+' · '+link('build.json','独立原生构建')+' · [CRS 原生执行源码](../engine/ConstraintRelease/native/mod.rs) · [静态与递归调度](../engine/ConstraintRelease/native/scheduling.rs)', '',
        '## 工程验收','', *engineering(gate), '## 同公开前缀归因','', *diagnosis(general,divergence,cases),
        '## 战斗能力与成本曲线','']
    if open_contract:
        headings+= [f"O48、O64、O96 使用冻结 12C 二进制的纯开放搜索入口，关闭预演。在 {open_contract['parity_roots']} 个共根上，O32 与 A32 的完整候选、分数、参考和实际首动作相同。较高预算仅作计算成本对照。 "+link('open-curve-contract.json','附加开放搜索同预算核验'),'']
    headings += [*capacity(dev,'279 场原开发对照','developer-expanded.json' if dev_expanded else 'developer.json'),
                 *capacity(supp,'全新独立开发来源','supplement-expanded.json' if supp_expanded else 'supplement.json')]
    if (OUT/'search-cost.svg').exists():
        headings += [link('search-cost.svg','能力—成本曲线，分别使用物理转移和 CPU 时间'),'']
    if supp and 'R40' in supp['arms']:
        v=paired(supp,'J40','R40')['hp']
        p=paired(supp,'A32','R40')['hp']
        j40=supp['arms']['J40']
        r40=supp['arms']['R40']
        n=supp['battles']
        jc=j40['workload']
        rc=r40['workload']
        flips=paired(supp,'J40','R40')
        lines=[f"新开发来源的主要预算档位 R40 对 J40 为 {interval(v)} HP，救回 {flips['rescues']} 场，新增死亡 {flips['new_deaths']} 场。R40 对 A32 为 {interval(p)} HP。"]
        if v['ci95'][0]<=0<=v['ci95'][1]:lines+=['该档位区间跨零。用高低预算时仍要同时查看实际计算成本和死亡翻转。']
        if 'R64' in supp['arms'] and 'J64' in supp['arms']:
            h=paired(supp,'J64','R64')
            b=paired(supp,'A32','R64')
            r_cpu,j_cpu=(supp['arms'][k]['costs']['cpu']/n for k in ('R64','J64'))
            lines+=['',f"新开发来源中，R64 相对 J64 的 HP 收益为 {interval(h['hp'])}，救回 {h['rescues']} 场，新增死亡 {h['new_deaths']} 场。CPU 为 {r_cpu:.3f} 对 {j_cpu:.3f} 秒/场。R64 对 A32 的 HP 差为 {interval(b['hp'])}。高预算下的平均结算优势支持保留 R64 作研究挑战者，正式基线继续采用 A32。"]
        lines+=['',f"J40 与 R40 实际分别消耗 {j40['transitions_per_battle']:.1f} 和 {r40['transitions_per_battle']:.1f} 次物理转移/场，CPU 为 {j40['costs']['cpu']/n:.3f} 和 {r40['costs']['cpu']/n:.3f} 秒/场。R40 生成 {rc['hypotheses_generated']:,} 个约束假设，其中 {rc['hypotheses_closed']:,} 个满足自身约束并闭合。另有 {rc.get('physical_closed_with_constraint_failure',0):,} 次检查到合法结算但当前约束未满足，物理路线仍可进入统一菜单。J40 的对应数字为 {jc['hypotheses_generated']:,}、{jc['hypotheses_closed']:,} 与 {jc.get('physical_closed_with_constraint_failure',0):,}。较低的物理转移量仍需与搜索组织开销一并衡量。"]
        if supp_expanded:
            extras={k:v for k,v in supp['arms'].items() if k.startswith('O') and not v['costs']['prior_shards']}
            if extras:
                nearest=min(extras,key=lambda k:abs(extras[k]['costs']['cpu']-r40['costs']['cpu']))
                near=paired(supp,nearest,'R40')['hp']
                lines+=['',f"按实测 CPU 选择最接近 R40 的额外开放对照为 {nearest}，每场 {extras[nearest]['costs']['cpu']/n:.3f} 秒。R40 相对该臂的配对 HP 差为 {interval(near)}。这项诊断按成本选点，并列保留所有预算点。"]
                if 'R64' in supp['arms'] and 'O96' in extras:
                    higher=paired(supp,'R64','O96')['hp']
                    lines+=[f"O96 相对 R64 的结算 HP 差为 {interval(higher)}，CPU 分别为 {extras['O96']['costs']['cpu']/n:.3f} 和 {supp['arms']['R64']['costs']['cpu']/n:.3f} 秒/场。O96 的物理转移更多，CPU 工时更少。"]
        headings+=['## 结论与范围','',*lines,'']
    headings+=['本轮只使用已公开的 REP-12D 病例、原开发根及 REP-12E 新开发来源。REP-12D 的剩余 3,072 个世界继续封存。整幕正式确认、评价器训练和新的 Actor 训练均未启动。', '',
               '## 复现及归档','',
               '复现时设置 `REP12E_REPRO_ID` 为新的小写标识，`REP12E_REPRO_START` 为带时区的 ISO 时间。它们把构建和证据写入独立目录，并固定两小时截止。在仓库根目录运行 `python -X utf8 engine/ConstraintRelease/host.py build`，再用同一入口依次运行 `evaluate gate`、`evaluate diagnosis`、`evaluate developer`、`evaluate supplement`、可选的 `evaluate open-curve` 与 `report`。曲线可用带 ReportLab 的 Python 执行 `engine/ConstraintRelease/curve.py` 生成。原始分片的 `artifact.path` 以相邻 `sts2-assets` 为基点。', '',
               f"归档前受监督作业 {len(receipts)} 个，累计 CPU {sum(r['cpu'] for r in receipts):.1f} 秒。所有作业的子进程树已回收。 "+link('delivery.json','源码、权重与核验索引')]
    doc=REPO/'docs'/f"{OUT.name}-results.md"
    doc.write_bytes(('\n'.join(headings)+'\n').encode('utf-8'))
    import re
    assert all((doc.parent/path).is_file() for path in re.findall(r'\]\(([^)]+)\)', doc.read_text(encoding='utf-8')) if not path.endswith('/delivery.json'))
    write(OUT/'delivery.json',dict(base=BASE, start=START, archived=time.time(), deadline=END, report=sha(doc),
          assets={s:sha(OUT/s) for s in ('protocol.json','build.json','engineering.json','menus-general.json','menus-divergence.json',
                                        'failure-cases.json','case-differences.json','developer.json','supplement.json',
                                        'open-curve-contract.json','developer-expanded.json','supplement-expanded.json','search-cost.svg') if (OUT/s).exists()},
          sources={p.relative_to(HERE).as_posix():sha(p) for p in sorted([*HERE.glob('*.py'),*(HERE/'native').glob('*.rs')])},
          stopped=True, jobs=receipts, untouched_12d_confirm=True))


if __name__=='__main__':
    main()
