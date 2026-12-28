"""Costed exploration on engineering worlds only. Does not read any TREE-6 realized suffix."""
from run7 import *
from scan7 import limit_key
def trial(tag,name,plans,n,keys,workers):
    pins();a=group('pilot');at=elapsed()
    d=OUT/'development'/name;d.mkdir(parents=True,exist_ok=True)
    save(d/'plan.json',dict(tag=tag,n=n,keys=keys,plans=plans,engine=get(f'build/{tag}/meta.json')['sha']))
    def worker(w):
        with serve(tag)as p:
            game(p,a[0],0,param(),8)
            for pos in range(w,n*keys,workers):
                dest=d/f'{pos}.gz'
                if dest.is_file():continue
                i=pos%n;k=pos//n;r=a[i];key=limit_key(r,k)
                games={}
                for u in rotate(list(plans),pos):
                    b,z=plans[u];v=game(p,r,key,z,b)
                    games[u]=v
                for u,(b,z)in plans.items():
                    v=games[u];base=games['B'+str(b)]
                    if u=='B'+str(b):
                        if k<8:
                            oldv=get(f'scan/{i}-{k}.gz')['games'][str(b)]
                            assert old.tape(oldv)==old.tape(base) and oldv['B']==base['B']
                    else:pair(base,v)
                save(dest,dict(i=i,k=k,entry=r['entry'],key=key,games=games))
                if pos%36==0:print(name,pos,round(elapsed()-at,1),watch())
    with ThreadPoolExecutor(workers)as pool:list(pool.map(worker,range(workers)))
    print('seconds',elapsed()-at);stats(name)
def metrics(name,arm,b,z,data):
    vs=[u['games'][arm]for u in data];bs=[u['games']['B'+str(b)]for u in data]
    first=[v['J7'][-1] for v in vs if take(v)!=None]
    j=[a for v in vs for a in v.get('J7',[])]
    m=[a for v in vs for a in v.get('M7',[])]
    paid=[u['B'][0][0]-v['B'][0][0]for u,v in zip(bs,vs)]
    wt=[v['wall']/1e6 for v in vs]
    dr=[v['B'][0][-1]-u['B'][0][-1]for u,v in zip(bs,vs)]
    return dict(plan=name,arm=arm,b=b,n=len(vs),cost=mean(v['B'][0][0]for v in vs),saved=mean(paid),plus=sum(d>0 for d in paid),minus=sum(d<0 for d in paid),
        new_doses=sum(dr),add=sum(i>0 for i in dr),changed=sum(flat(u)!=flat(v)for u,v in zip(bs,vs)),take=len(first),
        strict=sum(u[2]==1 for u in first),fixed=sum(u[2]==5 for u in first),early=sum(u[2]==3 for u in first),equiv=sum(u[2]==4 for u in first),
        margin=sum((x[11]-x[16])/Q for x in first if x[2]in (1,5)),calls=sum(u[23]for u in j),requests=len(j),finite=sum(a[16]!=INF for a in j),closed=sum(a[15]==a[16]for a in j),
        nodes=sum(u[2]for u in m),ms=mean(wt),p95=sorted(wt)[math.ceil(.95*len(wt))-1],cpu=mean(v['cpu']/1e6 for v in vs),rate=sum(wt)*1e6/sum(b['wall']for b in bs),
        request_ms=sum(t[-1]for t in m)/len(vs)/1e6,max_ms=max(wt),failed_ms=sum(t[-1]for t,e in zip(m,j,strict=True)if e[2]==0)/len(vs)/1e6)
def stats(name):
    d=OUT/'development'/name
    a=get(d/'plan.json');data=[get(d/f'{i}.gz')for i in range(a['n']*a['keys'])]
    rows=[]
    for u,(b,z)in a['plans'].items():
        m=metrics(name,u,b,z,data);rows.append(m)
        print(u,m['take'],m['strict'],m['fixed'],m['changed'],m['plus'],m['minus'],round(m['cost'],5),m['new_doses'],round(m['ms']),round(m['rate'],3))
    table('PILOT_'+name+'.csv',rows)
def screen():
    plans={'B58':(58,param())}
    plans.update({name:(58,v)for name,v in samples().items()if name!='base'})
    plans['off']=(58,param(pre=0,post=0,look=3,calls=3))
    trial('b','screen',plans,12,1,4)
def grid():
    plans={}
    for b in (12,24,58):
        s=str(b);plans['B'+s]=(b,param())
        for name,z in dict(
            zero=param(pre=1100,near=49,pre_ok=1,gate=1),
            exact=param(pre=4600,near=48,pre_ok=3),
            clean=param(pre=4600,near=48,pre_ok=2),
            cheap=param(post=6200,style=15,share=19,target=1,near=70),
            depth=param(post=16000,style=15,share=18,target=3,near=73),
            fixed=param(post=16000,style=15,share=18,target=3,near=73,look=3,calls=3),
            both=param(pre=2100,post=11500,style=15,share=20,target=3,near=73,pre_ok=2,look=3,calls=3,gate=4)
        ).items():plans[name+s]=(b,z)
    trial('b','grid',plans,24,8,6)
def heavy():
    plans={}
    for b in (12,58):
        s=str(b);plans['B'+s]=(b,param())
        for name,z in dict(
            full=param(post=58000,depth=3,style=3,share=20,near=85,look=3,calls=5),
            aimed=param(post=58000,depth=3,style=15,share=20,near=85,look=3,calls=5,target=3),
            close=param(pre=15000,near=58,pre_ok=3),
            spare=param(post=46000,depth=3,style=13,share=28,near=78,look=4,calls=12,target=4,gate=17)
        ).items():plans[name+s]=(b,z)
    trial('b','heavy',plans,24,4,6)
if __name__=='__main__':
    for arg in sys.argv[1:]:globals()[arg]()
