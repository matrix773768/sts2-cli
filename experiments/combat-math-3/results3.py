from ctx3 import *
from statistics import mean
import math
def latency(values):
    return [round(sorted(values)[math.ceil(q*len(values))-1]*1e-6,4)for q in (.5,.95,1.)]if values else []
def main():
    plan=list(math3.read(Z3/'plan.csv'));rows=[];data={}
    for j,r in enumerate(plan):
        a=read(Z3/f'cold/{j:02}.gz');assert a['r']==r
        key=r['master'],r['deck'],r['arm'];data[key]=a
        valid='error'not in a
        rows.append(dict(**r,init=a.get('init',''),status='ok'if valid else 'incomplete',loss=a.get('loss',''),dead=a.get('dead',''),
            cpu_ns=a.get('cpu',''),fallback=0 if valid else '',self_loss=a.get('self_loss',''),steps=a.get('steps',''),wall=a.get('wall',''),
            physical_cpu=a.get('environment',''),verification=a.get('verification',''),tape=a.get('tape',''),source=f'check/{j:02}.gz',error=a.get('error','')))
    a=table('results.csv',rows);assert table(D3/'RESULTS.csv',rows)==a
    z=math3.summarize(plan,math3.read(Z3/'results.csv'))
    pairs=[]
    for (s,k,arm),b in data.items():
        if arm=='X':continue
        x=data[s,k,'X']
        if 'error'in b or 'error'in x:continue
        pairs.append(dict(master=s,enc=b['r']['enc'],deck=k,arm=arm,base=b['loss'],X=x['loss'],saving=b['loss']-x['loss'],
             base_self=b['self_loss'],X_self=x['self_loss'],rescue=int(b['dead']>x['dead']),lost=int(b['dead']<x['dead']),
             physical_equal=int(b['tape']==x['tape']),base_ns=b['cpu'],X_ns=x['cpu']))
    table(D3/'PAIRS.csv',pairs)
    for name,info in z['exploratory_only'].items():
        k,arm=name.split('_')[:2];vv=[v for v in pairs if v['deck']==k and v['arm']==arm]
        if not vv:continue
        worst=min(vv,key=lambda a:a['saving'])
        info.update(max_extra=max(0,-worst['saving']),worst=worst['master'],same=sum(v['physical_equal']for v in vv),
            self_damage=[sum(v[field]for v in vv)for field in ('base_self','X_self')])
        print(name,info)
    stats=[]
    for deck,arm in [('R','G6'),('R','Cplus'),('R','X'),('RB','Cplus'),('RB','X')]:
        items=[v for (s,k,a),v in data.items()if k==deck and a==arm and 'error'not in v]
        if not items:continue
        ctr=Counter()
        for v in items:ctr.update(v.get('artifacts',{}))
        times=sum([v['times']for v in items],[])
        stats.append(dict(deck=deck,arm=arm,n=len(items),cpu_ms=sum(v['cpu']for v in items)*1e-6,wall_ms=sum(v['wall']for v in items)*1e-6,
            slowest=max(items,key=lambda a:a['cpu'])['r']['master'],physical_ms=sum(v['environment']for v in items)*1e-6,
            cpu_50_95_max=latency([v['cpu']for v in items]),wall_50_95_max=latency([v['wall']for v in items]),calls=len(times),quote_50_95_max=latency(times),
            aborted_ms=sum(v['aborted_ns']for v in items)*1e-6,loss=sum(v['loss']for v in items),dead=sum(v['dead']for v in items),
            steps=sum(v['steps']for v in items),self_loss=sum(v['self_loss']for v in items),details=ctr))
        print(stats[-1])
    z.update(arms=stats)
    put3(D3/'MAIN.json',z)
if __name__=='__main__':main()
