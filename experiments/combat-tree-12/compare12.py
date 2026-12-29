"""Apply the original accounting to b6, then quantify the effect of the fixes."""
import report12 as previous
from report12 import *
import types
import numpy as np
BASE=OUT/'repair'
PREFIX='B6_'
def second(k):
    return read((OUT if k.startswith('tests/')else BASE)/k)
def report():
    verify()
    assert second('freeze.json')['parent']==digest(OUT/'freeze.json')
    assert get('review.gz')['lock']==digest(OUT/'freeze.json')
    dst=lambda p,data:write(DOC/(PREFIX+p.name),data)
    bindings=dict(vars(previous),OUT=BASE,get=second,write=dst,export=lambda file,rows:export(PREFIX+file,rows))
    types.FunctionType(previous.run.__code__,bindings)()
def compare():
    first=get('review.gz')['rows']
    after=second('review.gz')['rows']
    assert len(first)==len(after)==4352
    changes=[];pairs=[];cases=[]
    for i,(a,b) in enumerate(zip(first,after,strict=True)):
        if i%40==0:guard()
        assert all(a[k]==b[k]for k in ('group','cell','enc','slot','donor','P_won','P_hp','old','anchor'))
        key=f"physical/{a['group']}/{a['slot']}.gz"
        x=get(key);y=second(key)
        assert x['identity']==y['identity'] and x['public']==y['public']
        hot=a['status']==b['status']=='complete'
        run=price=cost=False
        if hot:
            u=x['result'];v=y['result']
            run=all(u[k]==v[k]for k in ('tape','paid','projection','fees','won','settled'))
            def terms(z):
                if 'math'in z:
                    return [(q['word'],q['j'],q['quote'],q['report']['F'])for q in z['math']['quotes']]
                return [(q['s']['menu'],q['s']['j'])for q in z['rows'] if q['s']]
            def risk(z):
                if 'math'in z:
                    return [(q['report'].get('U12'),q['report'].get('R12'))for q in z['math']['quotes']]
                return [(q['s']['risk'],q['s']['columns'])for q in z['rows']if q['s']]
            price=terms(u)==terms(v)
            cost=risk(u)==risk(v)
        rec=dict(group=b['group'],slot=b['slot'],cell=b['cell'],enc=b['enc'],first=a['status'],after=b['status'],
            first_codec=a['codec'],after_codec=b['codec'],first_hp=a['T_hp'],after_hp=b['T_hp'],
            same_run=int(run) if hot else '',same_price=int(price)if hot else '',same_pairs=int(cost)if hot else '',
            reason=a['reason'],new_gap=b['reason'])
        if not (hot and run and price and cost and a['codec']==b['codec']):changes.append(rec)
        pairs.append(rec)
        if b['status']=='complete':
            cases.append(dict(b,ms=b['wall']/1e6))
    export('CHANGES.csv',changes)
    tallies=[]
    for cell in ['all',*CELLS]:
        p=[q for q in pairs if cell in ('all',q['cell'])]
        common=[q for q in p if q['first']==q['after']=='complete']
        tallies.append(dict(cell=cell,n=len(p),common=len(common),
            recovered=sum(q['first']=='gap'and q['after']=='complete'for q in p),
            new_gap=sum(q['first']=='complete'and q['after']=='gap'for q in p),
            codec_changed=sum(q['first_codec']!=q['after_codec']for q in p),
            same_result=sum(q['first_hp']==q['after_hp']for q in common),
            same_path=sum(q['same_run']for q in common),same_menu=sum(q['same_price']for q in common),
            same_trials=sum(q['same_pairs']for q in common)))
    export('REPEAT.csv',tallies)
    info(tallies[0],len(changes))
    performance=[]
    for cell in ['all','A1','A2',*CELLS]:
        for codec in ['all','M','H']:
            rows=[r for r in cases if cell in ('all','A'+r['cell'][0],r['cell'])and codec in ('all',r['codec'])]
            if not rows:continue
            ms=[r['ms']for r in rows]
            q=np.quantile(ms,[.5,.95,.99])
            t=sum(r['transitions']for r in rows)
            f=sum(r['borrowed']for r in rows)
            performance.append(dict(cell=cell,codec=codec,n=len(ms),avg_ms=round(mean(ms),2),
               p50=round(q[0],2),p95=round(q[1],2),p99=round(q[2],2),max_ms=round(max(ms),2),
               wins=sum(r['T_won']for r in rows),p=sum(r['P_won']for r in rows),
               hp=round(mean(r['T_hp']-r['P_hp']for r in rows),5),
               actions=sum(r['actions']for r in rows),trials=sum(r['trials']for r in rows),
               changes=sum(r['switch']for r in rows),borrowed=f,h_transitions=t,
               explicit_share=round(100*f/t,4)if t else '',
               any_borrowed=sum(r['borrowed']>0 for r in rows)))
    export('COST.csv',performance)
    info('timings',performance[0])
if __name__=='__main__':
    report()
    compare()
