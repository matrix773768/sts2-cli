"""Pilot schedule following failure of the uniform caps. Balance on jobs, not on realized run time."""
from trial7 import *
import queue
def schedule(items,workers,fn):
    jobs=queue.Queue()
    for item in items:jobs.put(item)
    def fetch():
        while True:
            try:yield jobs.get_nowait()
            except queue.Empty:return
    with ThreadPoolExecutor(workers)as pool:
        list(pool.map(lambda i:fn(i,fetch()),range(workers)))
def adaptive():
    return dict(
      fast=param(pre=1250,style=15,near=55,gate=32,pre_ok=2,target=1),
      skip=param(pre=2600,style=3,near=64,gate=32,pre_ok=2),
      low=param(post=4900,depth=2,style=15,share=14,look=3,calls=4,near=81,gate=64,target=1),
      concentrated=param(post=18600,depth=3,style=15,share=18,look=3,calls=5,near=85,gate=128,target=3),
      strict=param(post=29500,depth=3,style=3,share=20,look=3,calls=5,near=85,gate=128),
      hybrid=param(pre=1350,post=17500,depth=3,style=15,share=17,look=3,calls=4,near=83,gate=32+128,pre_ok=2,target=3),
      flexible=param(pre=1200,post=16800,depth=3,style=15,share=15,look=3,calls=5,near=83,gate=32+128,pre_ok=2,post_ok=2,target=3),
      high=param(post=51000,depth=3,style=15,share=18,look=3,calls=5,near=74,gate=64,target=3))
def run(name,tag,plans,keys,workers=6):
    pins();a=group('pilot');at=elapsed();n=len(a)
    d=OUT/'development'/name;d.mkdir(parents=True,exist_ok=True)
    save(d/'plan.json',dict(tag=tag,n=n,keys=keys,plans=plans,engine=get(f'build/{tag}/meta.json')['sha']))
    def worker(w,tasks):
        with serve(tag)as p:
            game(p,a[0],0,param(),8)
            for pos in tasks:
                dest=d/f'{pos}.gz'
                if dest.is_file():continue
                i=pos%n;k=pos//n;r=a[i];key=limit_key(r,k)
                games={}
                for u in rotate(list(plans),pos):
                    b,z=plans[u];v=game(p,r,key,z,b)
                    assert sum(int(i in DRINK)for i in flat(v))==v['B'][0][-1]
                    games[u]=v
                for u,(b,z)in plans.items():
                    v=games[u];base=games['B'+str(b)]
                    if u=='B'+str(b):
                        if k<8 and b in [0,8,12,24,40,58,80]:
                            oldv=get(f'scan/{i}-{k}.gz')['games'][str(b)]
                            assert old.tape(oldv)==old.tape(base) and oldv['B'][0][:3]==base['B'][0][:3]
                    else:pair(base,v)
                save(dest,dict(i=i,k=k,entry=r['entry'],key=key,games=games))
                if pos%48==0:print(name,pos,round(elapsed()-at,1),watch())
    schedule(range(n*keys),workers,worker)
    print('seconds',elapsed()-at);stats(name)
def programs(which):
    plans={};p=adaptive()
    if which=='focus':
        for b in (12,24,58):
            s=str(b);plans['B'+s]=(b,param())
            for name in p:
                if b!=58 and name in ('skip','high','strict','flexible'):continue
                plans[name+s]=(b,p[name])
    elif which=='trade':
        for b in (24,32,36,40,44,48,52,54,58,62,66,72):
            s=str(b);plans['B'+s]=(b,param())
            for name in (['low','fast','concentrated'] if b in (24,40,52,58)else[]):
                plans[name+s]=(b,p[name])
    return plans
if __name__=='__main__':run(sys.argv[1],'d',programs(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]))
