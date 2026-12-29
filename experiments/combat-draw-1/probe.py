"""Single-thread, interleaved measurements at identical root requests."""
from panel import *
import trace9
import random
allm=1|2|4|8|64
names=['card','reuse','other_node','other_lane','capacity','eligible','styles','templates','other_menu','other_branch','recipes','baseline_recipes','checked_orders','paths','repeated','covered_gas','checked_prices','random','compare_ns','event_repeats','random_cross','random_ns','saved_event_ns']
def core(x):
    return {k:v for k,v in x.items() if k not in ('work','scan','reuse')}
def check(y,base,key):
    assert 'gap' not in y and y['entry']==base['entry']and y['a']==base['a'],key
    s=y['s'];t=base['s']
    for k in core(s):
        if k!='trace' or s[k] is not None:assert s[k]==t[k],(key,k)
    for k in 'fuel net menus opens refine rolled prob full_law deferred'.split():
        assert s['work'][k]==t['work'][k],(key,k)
def counts(s):
    n,c,p,r,_=s['reuse']
    return dict(**dict(zip(names,n)),card_shapes=c,plans=p,events=r)
def stress(tag):
    verify();rows=[];hosts=Counter()
    with closing(Host(tag))as host:
        for r,q in roots('pilot'):
            k=r['key'];path=f'{tag}/stress/{k}.gz'
            b=get('probe/'+k+'.gz')
            x=get(path) if (OUT/path).exists()else host.ask(**q,once=True,inspect=True,trace=True,audit_salt=229,draw=allm|32|16)
            check(x,b,k)
            s=x['s'];hosts.update(trace9.treeproof(s));w=s['work'];assert w['m']+w['g']==w['checks']
            assert s['reuse'][0][16]==w['net']
            if not (OUT/path).exists():save(path,orjson.dumps(x))
            rows.append(dict(key=k,cell=r['cell'],stage=r['stage'],checks=w['checks'],**counts(s)))
            if len(rows)==2:info('two positive probes through',rows[1])
    export(tag.upper()+'_CHECK.csv',rows)
    info('proof',hosts,{k:sum(v[k]for v in rows)for k in rows[0]if type(rows[0][k])==int})
def timed(h,q,mode,cap=58000):
    st=h.cpu();t=time.perf_counter_ns()
    y=h.ask(**q,once=True,draw=mode,fuel=cap)
    wall=time.perf_counter_ns()-t;cpu=h.cpu()-st
    assert 'gap' not in y,y.get('gap')
    return y,dict(ns=y['ns'],outer=wall,cpu=cpu,cap=cap)
def speed(tag,rep):
    verify();rows=[]
    modes=[0,1,2,66,4,12,16,allm]
    with closing(Host(tag))as host:
        jobs=list(roots('pilot'))
        for r0,q0 in jobs[:2]:
            for mode in (0,allm):timed(host,q0,mode)
        for tick in range(rep):
            for index,(r,q)in enumerate(jobs):
                k=r['key'];b=get('probe/'+k+'.gz')
                order=modes[:];random.Random(7331+index).shuffle(order)
                if tick%2:order.reverse()
                for i,mode in enumerate(order):
                    x,c=timed(host,q,mode);check(x,b,k)
                    v=x['s'];w=v['work']
                    rows.append(dict(key=k,cell=r['cell'],stage=r['stage'],rep=tick,rank=i,arm=mode,**c,
                      rule=w['rule_ns'],net=w['net_ns'],menu=w['menu_ns'],fuel=w['fuel'],
                      mass=v['mass'][0][7],**counts(v)))
                if index%16==15:
                    info(tick,index+1,{a:round(mean(v['ns']for v in rows if v['arm']==a)/1e6,2) for a in modes})
            save(f'{tag}/speed{tick}.gz',orjson.dumps(rows[-len(jobs)*len(modes):]))
    export(tag.upper()+'_FACTOR.csv',rows)
if __name__=='__main__':
    if sys.argv[1]=='test':stress(sys.argv[2])
    else:speed(sys.argv[2],int(sys.argv[3]))
