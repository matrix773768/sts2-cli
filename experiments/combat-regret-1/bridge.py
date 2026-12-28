"""Supplemental frozen TREE-7 comparison. The primary measurement never reads these interventions."""
from study import *
import audit7 as a7
from integral7 import flow
from policy7 import forward
def declare():
    z=lock();planned=dict(at=now(),primary=digest(OUT/'lock.json'),parent=digest(R7/'lock.json'),code=digest(HOME/'bridge.py'),
        outcomes='All 512 precommitted E58 conditions, unmodified g dual arm. Cold trace and all strict certificates. Reuse frozen old-policy graph with 36000 states. No adaptive schedule.',
        check='17 historical strict E-D changes from the prior 4096 games, all run to one million. Historical only. Not pooled with fresh cases.',
        status='Question from TREE7. Supplement specified while main tier running. No alteration to frozen primary.')
    print(save('bridge/plan.json',planned))
def confirm():
    z=lock();q=get('bridge/plan.json')
    assert digest(HOME/'bridge.py')==q['code']and digest(OUT/'lock.json')==q['primary']and digest(R7/'lock.json')==q['parent']
    return z
def play():
    z=confirm();pop=rows('panel');at=elapsed()
    def task(w,items):
        with a7.serve('g')as p,old.serve('v35p')as tr:
            for ix in items:
                f=OUT/f'bridge/games/{ix}.gz'
                if f.exists():continue
                x,roots=get_input(z,ix);r=pop[ix%128];key=x['key']
                d=a7.joint(p,r,key,a7.exact_low())
                ss=a7.trace(tr,r,key,d)
                h=a7.cross(x['v'],d)
                if h is not None:assert ss[:h+1]==[q['s']for q in roots[:h+1]]
                save(f,dict(ix=ix,key=key,game=d,h=h,source=a7.source(d)))
                if ix%128==0:print(ix,round(elapsed()-at),watch())
    schedule(range(512),5,task)
def verify():
    z=confirm();pop=rows('panel');choices=[];stats=Counter()
    with a7.serve('g')as p,old.serve('v35p')as tr,ref()as alt,old.serve('v1',MODELS)as v1,pilot.serve('c')as p6,a7.serve('oracle1')as oracle:
        for ix in range(512):
            x,roots=get_input(z,ix);r=pop[ix%128];b=x['v']
            row=get(f'bridge/games/{ix}.gz');d=row['game'];h=row['h']
            assert row['key']==x['key']and row['ix']==ix and h==a7.cross(b,d)
            paid=b['B'][0][0]-d['B'][0][0];stats['games']+=1;stats['paid']+=paid
            stats['doses']+=sum(u in DRINK for u in flat(d))-sum(u in DRINK for u in flat(b))
            if h is None:continue
            stats['switch']+=1
            ss=a7.trace(tr,r,x['key'],d);s=ss[h];source=row['source']
            if source==6:q=a7.inherited(p6,v1,alt,r,s,58,0,d,h,ss)
            else:
                assert source in (1,5)
                q=a7.confirm(p,v1,alt,r,s,a7.exact_low(),58,0,d['J7'][-1],(d,h,ss))
            altflow=flow(oracle,r,s,58,0,36000,12000,h,path(b['T'][h]))
            check=forward(altflow);f=altflow['info']
            assert F(q['guarantee'])>0
            if f['old']:assert F(f['old'])-F(q['value'])>=F(q['guarantee'])
            save(f'bridge/confirmed/{ix}.gz',dict(proof=q,old=altflow,visits=check))
            choices.append(dict(ix=ix,h=h,i=x['i'],enc=r['enc'],src=source,actual=paid,strict=q['guarantee'],
              optimal_commitment=q['baseline_L'],witness=q['value'],old=f['old'],new=q['value'],tail=f['unresolved'],
              gain=str(F(f['old'])-F(q['value']))if f['old']else '',nodes=f['n']))
    if choices:table('DUAL.csv',choices)
    save('bridge/cold.json',stats);print(stats)
def historical():
    confirmed=confirm();items=[x for x in tab(ROOT/'docs/combat-tree-7/STRICT.csv')if x['name']=='E-D']
    assert len(items)==17
    pop=rows('hist');at=elapsed()
    def task(w,items):
        with serve('b')as p:
            for t in items:
                ix,h=int(t['ix']),int(t['step']);x,roots=read('hist',ix)
                f=OUT/f'bridge/old/{ix}.gz'
                if f.exists():continue
                q=roots[h];assert code(q['s'])==int(t['state'])
                z=solve(p,pop[ix%128],q,MILLION,1,1200)
                a=point(q,z)
                assert t['source'] in ('6','1') and a['B']<=a['H'] and a['U']>=a['L']
                assert F(a['L'],Q)<=F(t['value'])and (a['H']==INF or F(a['H'],Q)>=F(t['baseline_L']))
                save(f,z)
                print(ix,round(elapsed()-at),a['reg']/Q)
    schedule(items,3,task)
    out=[]
    for t in items:
        ix,h=int(t['ix']),int(t['step']);x,roots=read('hist',ix);z=get(f'bridge/old/{ix}.gz')
        q=roots[h];a=point(q,z)
        lo=max(F(a['reg'],Q),F(t['baseline_L'])-F(t['value']))
        assert a['cap']==INF or F(a['cap'],Q)>=lo
        out.append(dict(ix=ix,h=h,enc=t['enc'],source=t['source'],prior=t['guarantee'],lower=hp(a['reg']),upper=hp(a['cap']),
          menu_missing=hp(a['gl']),ordering=hp(a['sl']),combined=str(lo),combined_hp=float(lo),states=a['states']))
    table('HISTORICAL.csv',out)
if __name__=='__main__':
    for fn in sys.argv[1:]:globals()[fn]()
