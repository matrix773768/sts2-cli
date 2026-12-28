"""DEV time match and selection. No final outcomes opened here."""
from agenda4 import *
import ctypes
from statistics import mean
def procns(p):
    a,b,c,d=(ctypes.c_ulonglong()for _ in range(4))
    assert ctypes.windll.kernel32.GetProcessTimes(ctypes.c_void_p(p._handle),*[ctypes.byref(x)for x in (a,b,c,d)])
    return (c.value+d.value)*100
def timed(p,r,key,m,b):
    t=procns(p)
    v=play(p,r,key,m,b)
    v['cpu']=procns(p)-t
    check(v)
    return v
def rotation(arms,i):
    order=list(arms)
    j=i//2%len(order)
    a=order[j:]+order[:j]
    return a[::-1]if i%2 else a
def roster(names,arms):
    for seed in SEEDS:
        for arm in arms:names.append('a'+arm+str(seed))
    return {n:j+5 for j,n in enumerate(names)}
def lanes(folder,models,fn,total,workers=5):
    w=group('pilot')[0]
    def worker(t):
        before=time.perf_counter_ns()
        with serve('v1',models)as p:
            warm=play(p,w,123,5,0)
            cold=time.perf_counter_ns()-before
            for i in range(t,total,workers):
                f=f'{folder}/{i}.gz'
                if (OUT/f).is_file():continue
                z=fn(i,p)
                save(f,dict(**z,lane=t,start=cold,warm=warm['wall']))
    with ThreadPoolExecutor(workers)as pool:list(pool.map(worker,range(workers)))
def screen(b):
    names=list(SEEDS)
    idx=roster(names,ARMS)
    arms={'E58':[0,58],'G':[0,0],'Glegacy':[-1,0]}
    for z in SEEDS:
        arms['M'+str(z)]=[idx[z],50]
        for a in ARMS:arms[a+str(z)]=[idx['a'+a+str(z)],b]
    group0=group('dev')
    f=f'screen{b}'
    save(f+'/arms.json',dict(names=names,arms=arms))
    def fn(i,p):
        r=group0[i//2]
        key=number('T4-dev',r['entry'],i%2)
        return dict(entry=r['entry'],key=key,games={a:timed(p,r,key,*arms[a])for a in rotation(arms,i)})
    n=2*len(group0)
    lanes(f,names,fn,n)
    allg=[get(f'{f}/{i}.gz')['games']for i in range(n)]
    stats={}
    for a in arms:
        g=[z[a]for z in allg]
        losses=sum(not check(v)for v in g)
        assert not losses
        stats[a]=dict(paid=mean(v['B'][0][0]for v in g),wall=mean(v['wall']for v in g)/1e6,cpu=mean(v['cpu']for v in g)/1e6,loss=losses)
    pooled={a:mean(stats[a+str(k)]['paid']for k in SEEDS)for a in ARMS}
    ratio=mean(stats[a+str(k)]['wall']for a in ARMS for k in SEEDS)/stats['E58']['wall']
    print(b,stats,pooled,ratio)
    return dict(stats=stats,pooled=pooled,ratio=ratio,b=b)
def main():
    pins()
    for f,d in get('before-training.json')['source'].items():assert digest(HOME/f)==d
    result=[screen(50)]
    x=result[0]['ratio']
    if not .93<=x<=1.07:result.append(screen(min(64,max(36,round(50/x)))))
    d=result[-1]
    best=min(ARMS[1:],key=lambda a:(d['pooled'][a],sum(d['stats'][a+str(k)]['loss']for k in SEEDS),a))
    advantage=d['stats']['E58']['paid']-d['pooled'][best]
    gate=advantage>=.30 and all(d['stats'][best+str(k)]['paid']<d['stats']['F'+str(k)]['paid'] for k in SEEDS)
    print(best,advantage,gate)
    save('selection.json',dict(time=now(),rows=result,selected=best,b=d['b'],advantage=advantage,gate=gate,screen=digest(HOME/'screen4.py')))
if __name__=='__main__':main()
