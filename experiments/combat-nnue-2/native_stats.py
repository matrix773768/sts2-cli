"""Physical paid damage before any settlement, plus all timing passes."""
from stats2 import *
def native():
    groups=samples()
    lock=get('nativeL/lock.json')
    cases=[]
    effects=[]
    for i,r in enumerate(lock['sample'][1:],1):
        z=get(f'nativeL/{i}.gz')
        assert r['key']==z['key']
        for wave in ['results','repeat']:
            if wave not in z:continue
            t=z[wave]
            assert not any(b.get('error') for b in t.values())
            for a in lock['arms']:
                b=t[a]
                assert sum(b['bills'])==b['loss']
                c=b['clock']
                q=b.get('quotes',[])
                cases.append(dict(rank=r['rank'],donor=r['donor'],room=r['room'],enemy=r['enemy'],round=wave,arm=a,
                  paid=b['loss'],death=int(b['death']),settled=b['settled'],drink=b['drink'],discard=b['discard'],
                  decisions=len(q),moves=len(b['tape']),wall=c['wall']/1e6,cpu=c['cpu']/1e6,ratio=c['wall']/t['P']['clock']['wall'],
                  off=b.get('off',0),fallback=sum(x.get('cuts',0)>0 for x in q),
                  proof=b['proof'] if a=='P' else b['full']['fingerprint']))
    table('NATIVE.csv',cases)
    agg=[]
    for room in ('Normal','Weak'):
        first={}
        for a in lock['arms']:
            timing=[v for v in cases if v['room']==room and v['arm']==a]
            f=first[a]=[v for v in timing if v['round']=='results']
            agg.append(dict(room=room,arm=a,n=len(f),clock_n=len(timing),worst=max(z['ratio'] for z in timing),
                maxrank=max(timing,key=lambda z:z['ratio'])['rank'],**{k:mean(x[k] for x in f) for k in ['paid','wall','cpu']},
                **{k:sum(x[k] for x in f) for k in ['death','drink','discard','off','fallback']}))
        for a,b in [('m','G'),('m','r'),('m','K'),('r','G'),('r','K'),('r','H'),('r','T'),('K','H'),('T','H'),('P','G')]:
            u,v=first[a],first[b]
            assert [x['rank'] for x in u]==[y['rank'] for y in v]
            effects.append(dict(room=room,base=a,test=b,n=len(u),**delta(u,v),**ratio(u,v),
                rescued=sum(x['death']>y['death'] for x,y in zip(u,v)),
                lost=sum(x['death']<y['death'] for x,y in zip(u,v))))
    table('NATIVE-AVG.csv',agg)
    table('NATIVE-DELTA.csv',effects)
    for q in agg[:7]:print(q['arm'],*[round(q[k],3) for k in ['paid','wall','worst']],q['death'],q['fallback'])
if __name__=='__main__':native()
