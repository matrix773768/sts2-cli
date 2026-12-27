"""Value of the policy actually induced by E2, distinct from its self-quote."""
from local10 import *
from math import sqrt
NAMES='hp alive minimum vulnerable weak strength player_weak threat shield energy draw turn hand hand_damage hand_block hand_attacks bag bag_damage bag_block discard density_damage density_block'.split()
def support():
    with gzip.open(OUT/'synthetic.gz','rt')as f:
        rows=[]
        for row in f:
            if row.strip()=='end':break
            if row.startswith('S '):rows.append(list(map(int,row.split()[4:])))
    assert len(rows)==38885
    return [(min(x),max(x))for x in zip(*rows,strict=True)]
def neural(w,v):
    return max(0,min(300,w[-1]+sum(max(0,w[j+704]+sum(a*b for a,b in zip(v,w[j*22:(j+1)*22],strict=True)))*w[736+j] for j in range(32))))
def measure(h,t):
    bounds=support()
    weights=list(map(float,(DOC/'WEIGHTS.txt').read_text().split()))
    rows=[];gaps=[];results=[]
    ids=load('costs/lock.json')['ids']
    for k in ids:
        g,s=root(k);meta=roots(k)['meta'].copy();del meta['key']
        obs=load('costs/'+k+'.gz');m=obs['paths'];q=sampled(obs)
        fx=solve(h,'features',g,s,[len(m),*sum(m,[])])
        assert len(m)==len(fx)
        for i,(tok,y)in enumerate(fx):
            paid,terminal,*v=y
            out=[name for name,f,(a,b)in zip(NAMES,v,bounds,strict=True)if not a<=f<=b]
            assert tok=='F' and abs(paid+(0 if terminal else neural(weights,v))-q['E0'][i])<.000501
            rows.append(dict(**meta,i=i,path=word(m[i]),terminal=terminal,train_out=' '.join(out),
               value=rnd(q['E0'][i]),ref=rnd(q['F'][i]),err=rnd(abs(q['E0'][i]-q['F'][i])),**dict(zip(NAMES,v))))
        if meta['room']!='Normal':continue
        dest=f'neural/{k}.gz'
        if not (OUT/dest).exists():
            shifts=[]
            for salt in (0x3fe06,0xcc3291):
                v,stat=rescore(t,g,s,config(2,n=40,d=2,eval=2,inner=4,salt=salt),m)
                assert not stat['cuts']
                shifts.append(v)
            store(dest,shifts)
        shifts=load(dest)
        q['H2']=[F(x+y,80000)for x,y in zip(*shifts,strict=True)]
        for n,a in enumerate(('F','H','H2')):
            pred='E'+str(n)
            results.append(unit(meta,m,q,a,pred,'E'+str(max(0,n-1)),'policy'))
            choice=at(q[pred])
            gaps.append(dict(**meta,d=n,size=len(m),chosen=word(m[choice]),quote=rnd(q[pred][choice]),
                 cost=rnd(q[a][choice]),base_same=rnd(q['F'][choice]),base_root=rnd(q['F'][at(q['E0'])]),
                 mean_cost=rnd(mean(q[a])),base_mean=rnd(mean(q['F'])),rollout_cost=rnd(q['V'][at(q['T1'])]),
                 rollout_mean=rnd(mean(q['V'])),base_best=rnd(min(q['F'])),best=rnd(min(q[a]))))
        print(k,len(m))
    return {'DOMAIN':rows,'NN-CONTROL':gaps,'NN-PRICE':list(metric(results))}
