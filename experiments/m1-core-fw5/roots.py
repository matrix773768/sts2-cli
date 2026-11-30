"""Greedy paired combat on natural independent worlds, with physical prefix replay."""
from run import *

def main():
    labels=['initial','A','B']
    runners={}
    for label in labels:
        m,_,_=init(SOURCE if label=='initial' else HERE/label/'latest.pt')
        r=Runner(ENGINE,WORK/('root-'+label),4)
        m.export(r.weights)
        runners[label]=r
    targets={'Weak':96,'Normal':96,'Elite':96,'Boss1':96,'Boss2':96,'Boss3':48,'Boss4':16}
    pools={k:[] for k in targets}
    rng=random.Random(71115)
    start=time.monotonic()
    n=0
    while any(len(pools[k])<v for k,v in targets.items()) and time.monotonic()-start<440:
        label=labels[n//128%3]
        rows,_=runners[label].collect(runjobs(88000000+n,128,'stochastic'))
        n+=len(rows)
        for row in rows:
            root_options=collections.defaultdict(list)
            for pos,floor,act,tier,b,enc in row['roots']:
                key=f'Boss{b}' if b else tier
                if key in targets:root_options[key].append((pos,floor,act,enc))
            for k,options in root_options.items():
                if len(pools[k])>=targets[k]:continue
                pos,fl,act,enc=rng.choice(options)
                pools[k].append(dict(donor=label,seed=row['seed'],prefix=row['actions'][:pos],floor=fl,act=act,enc=enc))
    save_gz(HERE/'root-panel.gz',pools)
    result={}
    raw=[]
    for label in labels:
        result[label]={}
        for k,pool in pools.items():
            if not pool:continue
            jobs=[dict(job(p['seed'],i,prefix=p['prefix'],mode='root'),contract='repair') for i,p in enumerate(pool)]
            rows,_=runners[label].collect(jobs)
            fights=[]
            for p,r in zip(pool,rows):
                assert len(r['roots'])==1 and r['roots'][0][1]==p['floor'] and r['roots'][0][-1]==p['enc']
                f=r['fights'][0] if r['fights'] else None
                raw.append([k,label,p['seed'],r['status'],f])
                if f:fights.append(f)
            result[label][k]=dict(n=len(rows),resolved=len(fights),wins=sum(f[8] for f in fights),
                mean_net_loss=np.mean([f[4]-f[5] for f in fights]),mean_potions=np.mean([f[6] for f in fights]))
    save_gz(HERE/'combat-pairs.gz',raw)
    effects={}
    for k,pool in pools.items():
        paired={}
        for cls,label,seed,status,f in raw:
            if cls==k and label in ('A','B') and f:paired.setdefault(seed,{})[label]=f
        pairs=[(by['A'],by['B']) for by in paired.values() if 'A' in by and 'B' in by]
        if not pairs:continue
        dif=np.array([[int(b[8])-int(a[8]),(b[4]-b[5])-(a[4]-a[5]),b[6]-a[6]] for a,b in pairs])
        gen=np.random.default_rng(814)
        boot=dif[gen.integers(len(dif),size=(3000,len(dif)))].mean(1)
        ci=np.quantile(boot,[.025,.975],axis=0).T
        if np.all(dif[:,0]==0):
            bound=1-.05**(1/len(dif));ci[0]=[-bound,bound]
        effects[k]=dict(n=len(dif),**{m:[v,*c] for m,v,c in zip(['win','net_loss','potions'],dif.mean(0),ci)})
    write(HERE/'combat.json',dict(donor_worlds=n,seconds=time.monotonic()-start,results=result,B_minus_A=effects))
if __name__=='__main__':main()
