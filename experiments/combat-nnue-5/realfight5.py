from lessons5 import *
from treeops5 import models
NAM=['a51','b51','a173','b173']
CONT={'N':[-1,False],'M':[0,False],'B':[1,False],'H':[0,True],'m':[2,False],'b':[3,False],'h':[2,True]}
def offers(start,end):
    pool=[];c=Counter()
    for i in range(start,end):
        if not (OUT/f'arrival/arrive/{i}.gz').exists():c['lost']+=1;continue
        reg=registry()[i]
        assert reg['role']=='tune' or (OUT/'lock.json').exists()
        a=get(f'arrival/arrive/{i}.gz')
        for k,(off,j,e,hp,cap,*_) in enumerate(a.get('fights',[])):
            if not e or e[1]=='Special':continue
            c[str(j)+e[1]]+=1
            pool.append(dict(i=i,j=k,world=reg['seed'],act=j,room=e[1],enc=e[0],off=off,hp=hp,max=cap))
    return pool,c
def pick(pool,act,n):
    # A priori sampling, one per initial world, by public entry data only.
    order=['Boss','Elite','Normal','Normal','Weak','low']
    seen=set();chosen=[]
    candidates=sorted([r for r in pool if r['act']==act],key=lambda r:number('full5',r['world'],r['off']))
    for j in range(n):
        remain=[r for r in candidates if r['world']not in seen]
        group=order[j%len(order)]
        if not remain:break
        a=[r for r in remain if (r['hp']*2<=r['max']if group=='low'else r['room']==group)]
        if not a and group=='low':a=sorted(remain,key=lambda r:r['hp']/r['max'])
        x=(a or remain)[0];chosen.append(x);seen.add(x['world'])
    return chosen
def trace5(row):
    i=row['i']
    return (get(f'prefix/{i}.gz')['actions']+get(f'arrival/arrive/{i}.gz')['ext'])[:row['off']]
def fight(p,r,ids,order):
    q=dict(**r,cmd='real',seed=r['world'],actions=trace5(r),ids=ids,arms=[CONT[k] for k in order])
    v=ask(p,q)
    if 'error'in v:return dict(q=q,error=v['error'])
    return dict(q=q,order=order,entry=v['entry'],runs=[dict(zip(order,t,strict=True))for t in v['runs']])
def lives(tag,shelf,rows,controls='NMBHmbh',count=2):
    save(f'{shelf}/plan.gz',dict(rows=rows,tag=tag,names=NAM,controls=controls,arms=CONT,n=count))
    c=Counter();perf=defaultdict(list)
    p=start(tag,models(NAM))
    for i,r in enumerate(rows):
        guard()
        path=f'{shelf}/{i}.gz'
        if (OUT/path).exists():v=get(path)
        else:
            order=controls[i%len(controls):]+controls[:i%len(controls)]
            tickets=[0]+[number('external5',r['world'],r['off'],j) for j in range(1,count)]
            try:v=fight(p,r,tickets,order)
            except ValueError as ex:
                v=dict(error=str(ex)[:500]);close(p);p=start(tag,models(NAM))
            save(path,v)
        if 'error'in v:
            print('omitted',i,v['error'][:180]);continue
        for runs in v['runs']:
            for k,w in runs.items():
                if 'error'in w:c[w['error']]+=1;continue
                c['n']+=1;c['miss']+=len(w['miss']);c['quotes']+=w['quotes']
                perf[k].append(w['wall']/1e6)
                assert sum(max(0,a-b)for a,b in w['events'])==w['loss']
                assert sum(b for a,b in w['steps'])==w['loss']
    print(shelf,c,{k:round(max(x),2)for k,x in perf.items()})
    assert close(p)==0
def run(tag,shelf,s,e,n):
    pool,c=offers(s,e);rows=sum([pick(pool,j,n)for j in [1,2,3]],[])
    print(shelf,c,len(rows))
    lives(tag,shelf,rows)
if __name__=='__main__':run(*sys.argv[1:3],*map(int,sys.argv[3:]))
