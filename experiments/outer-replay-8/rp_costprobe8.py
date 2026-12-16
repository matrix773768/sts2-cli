"""Bounded IO measurement on existing pilot material, plus synthetic checks of the readout."""
from rp_pilot8 import *
from metrics8 import summarise,MODELS
from metrics7 import write_csv

def example():
    # Two independent menu roots. No model is loaded. Losses are fixed 1/2/3/4;
    # choosing the first item rather than the second must save exactly one HP.
    obs=defaultdict(list)
    lock=[]
    db={}
    for g in ('confirm','repeat','late','cal','pair_train','pair_held'):
        for s in (505,506):
            name=str(s)+'-1-one'
            db[name]=dict(seed=s,act=1,region='Hive',menus=[dict(history=2,offers=[['a',False]]*3)]*2,
                start=dict(deck=[],floor=4))
            for e in ('A_ELITE','B_BOSS'):
                moves=SINGLETON if not g.startswith('pair') else [list(x) for x in itertools.product(range(4),repeat=2)]
                t=dict(g=g,id=name,seed=s,enemy=e,n=8,moves=moves)
                rows=[dict(a=i,k=k,net=i+1,won=1) for i in range(len(moves)) for k in range(8)]
                p={a:[[i+1.,2.] for i in range(len(moves))] for a in MODELS}
                c={a:0 for a in MODELS}
                c['V7']=1
                p['V7'][1][0]=0.
                obs[g].append(dict(t=t,rows=rows))
                lock.append(dict(t=t,p=p,choice=c))
    result=summarise(obs,lock,db,set())
    assert result['paired'][0]['delta']==1. and all(v['A']==v['B']==0 for v in result['pairs'])
    assert all(z['noise_rmse']==0 for z in result['variance'])
    return {k:len(v) for k,v in result.items()}

def bench():
    gate(200000000)
    result=example()
    root=JOB/'io'/str(time.time_ns())
    out=[]
    for ref in read(ENG/'accepted.json')['refs']:
        d=fast(open_pin(ref))
        m=d['summary']
        for h in ('N','H'):
            values=[x for x in d['data'] if x['h']==h]
            rows=[v for v in m['timings'] if v['h']==h]
            path=root/h/(m['enemy']+'.json.gz')
            t,c=perf_counter(),time.process_time()
            pin8=put5(path,values)
            wall,cpu=perf_counter()-t,time.process_time()-c
            assert fast(open_pin(pin8))==values
            out.append(dict(region=m['reg'],enemy=m['enemy'],protocol=h,n=len(values),bytes=pin8['bytes'],
                prefix_wall=sum(r['prefix_wall'] for r in rows),play_cpu=sum(r['play'] for r in rows),
                proof_cpu=sum(r['verify'] for r in rows),write_wall=wall,write_cpu=cpu,
                total_wall=sum(r['wall'] for r in rows),file=pin8))
    OUT.mkdir(exist_ok=True)
    write_csv(OUT/'engineering.csv',out)
    print(put5(DES/'cost-probe.json',dict(tests=result,engineering=out)))
if __name__=='__main__':
    from collections import defaultdict
    bench()
