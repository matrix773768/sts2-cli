"""Count dispatched batches from the frozen search logs independently of the online counters."""
from lab11 import *
def run(part,parts):
    cfg=verify('CONFIRM');stats=[];tick('calls'+part,True)
    for g,label in [('hard','forward'),('short','brief')]:
        for i,(r,b)in enumerate(read(H/f'panel-{g}.gz')):
            if i%int(parts)!=int(part):continue
            k=r['id'];tapes={}
            for m in cfg[g]:
                if m=='T':continue
                z=read(W/(label+str(i%2))/m/(k+'.gz'))
                if m=='P':tapes[m]=z['control']['tape'];continue
                v=z['result'];w=v['world'];tapes[m]=w['tape'];u=v['result']
                if m=='Compat':assert tapes[m]==tapes['P']
                assert not w['unsupported'] and not w['act2_fallbacks']and not u['outside_fallbacks'] and not u['invalid']
                assert w['status']in ('Death','BattleVictory','Boss1Clear','Boss2Clear')
                old=0;by=Counter();batches=[];new=Counter();meter=v['f11']
                for s in w['search_log']:
                    old+=not any(a in s for a in ('chosen','chance_override','first_override'))
                    f=s.get('f6',{});acc=f.get('result7',{})
                    for step in acc.get('steps',[]):
                        dep=step['job']['depth']
                        if not dep:continue
                        source=step.get('source',[])
                        assert len(source)==step['cCount']
                        n=len({a for tag,a in source if tag=='new'})
                        if n:batches.append(n)
                        by[dep]+=n
                        if m in ('KB','KA','K0','PlanE','All'):assert all(tag=='new'for tag,i in source)
                assert old==u['actor_fallback']
                for values in v['models11'].values():new.update(values)
                if m in ('KB','KA','K0','PlanE','All'):
                    assert new['rows1']==by[1]and new['rows3']==by[3],(m,k,by,new)
                if m in ('PNew','All'):assert new['rows0']==meter.get('prior_rows',0)
                else:assert not new['rows0']
                assert not new['truncated']
                stats.append(dict(group=g,id=k,arm=m,actorCounter=old,leafRows1=by[1],leafRows3=by[3],batch=batches))
            if i%25==0:print(k,len(stats),flush=True)
    store(W/f'calls/part{part}.gz',stats)
def report():
    bag=defaultdict(list)
    for p in sorted((W/'calls').glob('*.gz')):
        for u in read(p):bag[(u['group'],u['arm'])].append(u)
    out=[]
    for (g,m),v in bag.items():
        assert len({i['id']for i in v})==len(v)==(154 if g=='hard'else 64)
        sizes=[k for r in v for k in r['batch']]
        out.append(dict(group=g,arm=m,n=len(v),actor=sum(r['actorCounter']for r in v),C1=sum(r['leafRows1']for r in v),D3=sum(r['leafRows3']for r in v),
              batches=len(sizes),p50=st.median(sizes)if sizes else 0,p95=st.quantiles(sizes,n=20)[-1]if sizes else 0,max=max(sizes,default=0)))
    assert len(out)==16
    table('BATCHES',out)
if __name__=='__main__':
    if sys.argv[1]=='report':report()
    else:run(*sys.argv[-2:])
