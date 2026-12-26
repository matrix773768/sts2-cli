"""Static vs attempted vs verified. All rows persist, including refusals and failures."""
from cert_b import *
from gate1 import inspect_opening
import numpy as np
def numset(rows):
    return [len(rows),len({x['world_key']for x in rows})]
def collect(part):
    table=planned('dev0',part)
    rr=read(M/f'read/{part}.gz')
    assert rr['lock']==hashfile(M/'freeze.json')
    by={x['entry']:x for x in rr['rows']}
    original={x['meta']['entry']:x for x in results('dev0',part,'main')}
    assert set(by)==set(original)==set(read(M/'samples.json')[part])
    quarantined=set();byid={r['entry']:r for r in table}
    for pt in frames(part):
        k=pt['r']['entry_key']
        if byid[k]['new']['admit']and not inspect_opening(pt['f'])['admit']:quarantined.add(k)
    assert all(k in quarantined for k,r in by.items()if 'new'in r['fail'])
    def group(o,n):return [r for r in table if (r['old']['admit'],r['new']['admit'])==(o,n)]
    def admitted(v):return [r for r in table if r[v]['admit']]
    def donors(v):return {r['world_key']for r in admitted(v)}
    stats=dict(all=numset(table),quarantine=len(quarantined),old=numset(admitted('old')),new=numset(admitted('new')),
        gained=numset(group(0,1)),lost=numset(group(1,0)),both=numset(group(1,1)),neither=numset(group(0,0)),
        fresh_donors=len(donors('new')-donors('old')),lost_donors=len(donors('old')-donors('new')),
        missing=Counter(v for r in table for v in r['new']['missing']).most_common(25),
        unknown=Counter(v for r in table for v in r['new']['missing']if v.startswith(('binding.','mapping.'))).most_common(),
        attempts=len(by),p=rr['counts']['P'],paired=Counter(str(byid[k]['old']['admit'])+str(byid[k]['new']['admit']) for k in by),
        outcome=Counter(str(int('old'in x['ok']))+str(int('new'in x['ok']))for x in by.values()),
        components={},offers={},scores={})
    bundle={'opening':{'relic.'+r for r in OBTAIN},'lantern':{'resources','relic.Lantern'},'sown':{'binding.Bash','enchantment.Bash'},'effects':{'joint.cards'}}
    bundle['all']=set().union(*bundle.values())
    for key,S in bundle.items():
        possible=[r for r in table if r['old']['missing'] and set(r['old']['missing'])<=S]
        actual=[r for r in possible if r['new']['admit']]
        stats['offers'][key]=[numset(possible),numset(actual)]
    for key in sorted({v for r in table for v in r['components']}):
        sub=[r for r in table if key in r['components']]
        if any(x['new']['admit']for x in sub):
            stats['components'][key]=[len(sub),sum(x['old']['admit']for x in sub),sum(x['new']['admit']for x in sub),
                sum(x['new']['admit']and not x['old']['admit']for x in sub),sum('new'in by.get(x['entry'],{}).get('ok',{})for x in sub)]
    for name,arm in [('old','old'),('new','new'),('added','new'),('common','new')]:
        samples=[(k,u['ok'][arm],u['P']) for k,u in by.items() if arm in u['ok']and
            (name!='added'or not byid[k]['old']['admit'])and(name!='common'or 'old'in u['ok'])]
        visits=sum(x['visits_completed']for _,x,_ in samples)
        main=sum(x['cpu']for _,x,_ in samples);base=sum(p['cpu']for _,_,p in samples)
        ratios=[x['cpu']/p['cpu']for _,x,p in samples if p['cpu']]
        stops=Counter()
        for _,x,p in samples:stops.update(x['stops'])
        stats['scores'][name]=dict(n=len(samples),steps=sum(x['steps']for _,x,_ in samples),
            segments=sum(x['segments']for _,x,_ in samples),visits=visits,quotes=sum(x['calls']for _,x,_ in samples),stops=stops,
            loss=sum(x['loss']for _,x,_ in samples),dead=sum(x['dead']for _,x,_ in samples),p_loss=sum(p['loss']for _,_,p in samples),
            p_dead=sum(p['dead']for _,_,p in samples),cpu_ms=main/1e6,p_ms=base/1e6,ratio=main/base,undefined=len(samples)-len(ratios),
            at_most_5=sum(v<=5 for v in ratios),at_least_10=sum(v>=10 for v in ratios),
            median=float(np.median(ratios)),p95=float(np.quantile(ratios,.95)),max=max(ratios))
    lines=[];costs=[]
    for x in table:
        k=x['entry'];q=by.get(k);pr=q.get('P')if q else None
        for arm in ['old','new']:
            m=x[arm];result=q['ok'].get(arm)if q else None;tried=bool(q and m['admit'])
            why='unselected'if not q else 'refused'if not tried else 'passed'if result else 'failed'
            cost='NA'
            if result:cost=result['cpu']/1e6
            elif tried:
                if arm in original[k].get('aborted',{}):
                    b,e=original[k]['aborted'][arm];cost=(sum(e[1:4])-sum(b[1:4]))/1e6
                    stats['failed_cpu_ms']=cost
            lines.append(dict(entry=k,world_key=x['world_key'],part=part,room=x['room'],encounter=x['enc'],contract=m['agent'],
             component_set='|'.join(x['components']),version=arm,missing='|'.join(m['missing']),admitted=m['admit'],attempted=int(tried),
             step_checked=result['steps']if result else 'NA',completed=int(bool(result))if tried else 'NA',fallback=0 if result else 'NA',
             loss=result['loss']if result else 'NA',dead=result['dead']if result else 'NA',cpu_ms=cost,reference_cpu_ms=pr['cpu']/1e6 if pr else 'NA',
             exact_status='NA',reason=why,evidence=result['physical']if result else 'NA',quarantine=int(k in quarantined and arm=='new'),
             enemy=m['enemy'],deck=m['deck'],other=m['other'],selected=int(bool(q))))
            if result and arm=='new':
                data=original[k]['ok'][arm]['row']['states']
                costs.append(dict(part=part,rank=x['rank'],enc=x['enc'],gain=1-x['old']['admit'],steps=result['steps'],
                    cpu_ms=cost,p_ms=pr['cpu']/1e6,ratio=cost*1e6/pr['cpu'] if pr['cpu']else 'NA',
                    loss=result['loss'],p_loss=pr['loss'],visits=result['visits_completed'],stops=sum(result['stops'].values()),
                    labels=sorted({v['label'].split(':')[0]for v in data}),components=x['components']))
    return stats,lines,costs
def history_report():
    history=results('dev0','build','history');recheck=results('dev0','build','recheck')
    fixed={r['meta']['entry']:r for r in recheck}
    assert len(history)==66 and set(fixed)=={r['meta']['entry']for r in history if r['fail']}
    good=[fixed.get(r['meta']['entry'],r)['ok']['history']for r in history]
    assert all(r['passed']for r in good)
    return dict(n=len(good),agents=Counter(r['old']for r in good),initial_failures=len(fixed),unresolved=0)
def main():
    table=[];co=[];stats=dict(history=history_report());rows=[]
    for part in ('build','probe'):
        s,r,c=collect(part);stats[part]=s;table+=r;co+=c
        print(part,{k:v for k,v in s.items()if k not in ('components','missing','unknown','scores')})
        print(s['scores']['new'])
        for k,v in s['components'].items():rows.append(dict(part=part,component=k,seen=v[0],old=v[1],new=v[2],gained=v[3],new_completed=v[4]))
    csv1('coverage.csv',table);put1('costs.gz',co);put1('transfer.json',stats)
    csv1(MD/'COMPONENTS.csv',rows)
    csv1(MD/'SCORES.csv',[dict(part=p,scope=n,**{k:v for k,v in s.items()if k!='stops'},stops=sum(s['stops'].values()))for p in ['build','probe']for n,s in stats[p]['scores'].items()])
    csv1(MD/'COSTS.csv',[dict(sample=j+1,**{k:'|'.join(v)if isinstance(v,list)else v for k,v in x.items()if k!='rank'})for j,x in enumerate(sorted(co,key=lambda x:x['cpu_ms'],reverse=True))])
if __name__=='__main__':main()
