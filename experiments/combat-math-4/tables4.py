"""One row per root and solver, all references joined after measurement."""
from trial4 import *
from statistics import mean
def context(r):
    g=tuple(r['st'][0]);arr=[]
    for j in range(3):
        v=[]
        for k in (0,1):
            x,y=rules4.attack(g,k);v.append(x*y if g[k+1]else 0)
        arr.append(v)
        _,[g]=rules4.end(g,0)
    return arr
def path4(n,k):
    tag='fast' if n.startswith('P')or k in ('U','C1')else ('local'if k in ('B2','C')else 'one')
    return f'runs/{tag}/{n}-{k}.gz'
def allrows():
    out=[];summaries=[];matches=[]
    for r in read(Z4/'roots.gz'):
        n=r['name'];cohort='ordinary' if n.startswith('P')else 'fixed'
        sequence=context(r);root=dict(id=n,group=cohort,enemy=r['i'],mask=r['mask'],hp=r['hp'],inside=r.get('inside',0),public=r['public'],
             core=' '.join(map(str,r['st'][0])),hand=' '.join(map(str,r['st'][1])),bag=' '.join(map(str,r['st'][2])),
             energy=r['st'][3],block=r['st'][4],threats=' / '.join('+'.join(map(str,x))for x in sequence))
        arms=['D2','B2','C','C1','U']if cohort=='ordinary'else ['D2','D3','D5','A','B','B2','C','C1','U']
        summary=dict(id=n,group=cohort,enemy=r['i'],deck='R'if r['mask']==4 else'RB')
        for arm in arms:
            path=path4(n,arm);v=read(Z4/path);p=v['pilot'];c=v['clock'];reps=v['n'];q=v['score']
            assert v['public']==root['public']and p['path']and p['v']>=0
            if arm in ('D2','D3','D5') and cohort=='fixed':
                original=read(Z3/f'effects/{n}.gz')['out']['cold-2-'+arm[-1]]
                old=original['path'];new=show(p['path']).split()
                state=roots3.state(r['st'])
                assert abs(p['v']-original['v'])<1e-8 and roots3.same(state,old)==roots3.same(state,new)
                matches.append(dict(id=n,arm=arm,q1=' '.join(old),X=' '.join(new),value=p['v'],boundary_same=True))
            reason='fixed'if arm.startswith('D')else 'uniform budget'if arm=='U'else 'third hit possible'if p['trigger']else 'direct lethal'if r['st'][0][1]==6 else 'outside optimistic damage'
            raw_cpu=c['after'][2]-c['before'][2]
            regret=float(F(q['regret']))if q['regret']else None
            s=dict(**root,arm=arm,first=show(p['path'][:1]),segment=show(p['path']),eligible=p['trigger']if arm not in ('U','D2','D3','D5')else '',
                reason=reason,fallback=p['fallback'],outcome='D2 fallback'if p['fallback']else 'complete',
                estimate=p['v'],Vstar=q['V'],Qstar=q['Q'],regret=q['regret'],regret_hp=regret,
                visits=p['nodes'],edges=p['edges'],pre_misses=p['states'],pre_hits=p['hits'],menu_misses=p['menus'],leaf_misses=p['leaves'],
                events=p['windows'],extend_nodes=p['extra_nodes'],extend_edges=p['extra_edges'],reveal_edges=p['draw_edges'],
                race_hands=p['fast'],race_miss=p['miss_cache'],race_hit=p['hit_cache'],skip=p['skips'],reps=reps,
                cpu_ns=c['cpu']/reps,worker_cpu_ns=raw_cpu/reps,wall_ns=c['wall']/reps,search_ns=v['median'][0],gate_ns=v['median'][1],prepass_ns=v['median'][2],ref=path)
            out.append(s);summary[arm]=s['segment'];summary[arm+'_regret']=regret
        summaries.append(summary)
    table(D4/'ROOTS.csv',summaries);table(D4/'QUOTES.csv',out);table(D4/'Q1.csv',matches)
    return out
def summarize(rows):
    stats=[]
    for group in ['fixed','ordinary','RB']:
        keep=[s for s in rows if (s['group']==group and s['mask']==4 or group=='RB'and s['mask']==12)]
        for arm in dict.fromkeys(s['arm']for s in keep):
            vv=[s for s in keep if s['arm']==arm];loss=[s['regret_hp']for s in vv if s['regret_hp']is not None]
            tot=lambda k:sum(s[k]for s in vv)
            slow=max(vv,key=lambda s:s['cpu_ns'])
            item=dict(group=group,arm=arm,n=len(vv),hits=sum(v==0 for v in loss)if loss else '',regret=sum(loss)if loss else '',
                cpu_ms=tot('cpu_ns')/1e6,worker_ms=tot('worker_cpu_ns')/1e6,kernel_ms=tot('search_ns')/1e6,
                wall_ms=tot('wall_ns')/1e6,gate_us=tot('gate_ns')/1000,slow=slow['id'],max_cpu_ms=slow['cpu_ns']/1e6,
                visits=tot('visits'),miss=tot('pre_misses'),fallback=tot('fallback'))
            if arm=='D2':base=item
            item.update(cpu_ratio=item['cpu_ms']/base['cpu_ms'],kernel_ratio=item['kernel_ms']/base['kernel_ms'])
            print(group,arm,*[round(item[k],4)if type(item[k])==float else item[k] for k in ('hits','regret','cpu_ms','worker_ms','kernel_ms','cpu_ratio','kernel_ratio','gate_us','slow','fallback')])
            stats.append(item)
    table(D4/'COSTS.csv',stats)
    f={r['arm']:r for r in stats if r['group']=='fixed'}
    blends=[]
    for k in ('B2','C1'):
        for deep in ('D3','D5'):
            share=(f[k]['cpu_ms']-f['D2']['cpu_ms'])/(f[deep]['cpu_ms']-f['D2']['cpu_ms'])
            assert 0<=share<=1
            blends.append(dict(matched=k,arm=deep,fraction=share,expected_regret=share*f[deep]['regret']+(1-share)*f['D2']['regret']))
    print(blends);table(D4/'MIX.csv',blends)
def chances():
    rows=[]
    for path in sorted((Z4/'chance').glob('*.gz')):
        for v in read(path):
            rows.append(dict(root=path.stem,mode=v['mode'],cost=v['value'],plan=' '.join(v['path']),wall_ns=v['wall'],cpu_ns=v['cpu'],certificates=len(v['cuts']),
                **{k:v['stats'].get(k,0)for k in 'calls visited hits expand actions lb_eval cut skipped chance_cut chance_skipped threshold passed_cut'.split()}))
    table(D4/'CHANCE.csv',rows)
if __name__=='__main__':summarize(allrows());chances()
