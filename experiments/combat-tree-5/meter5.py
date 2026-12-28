"""Independent work-limited CPU check. Original timings stand; no timings change a move."""
from stats5 import *
def remeasure():
    lock();rows=group('test')
    out=[];requests=[];cold=[]
    o=[(q['wall'],pos,j)for pos in range(512)for j,q in enumerate(get(f'offline/{pos}.gz')['solves'])]
    samples=sorted(o,key=lambda v:(v[1],v[2]))[::18]
    t=elapsed()
    with serve()as p:
        before=elapsed();v=band(p,rows[0],rows[0]['state'],1)
        cold=[(before-t)*1000,(elapsed()-t)*1000,v['ns']/1e6]
        for w,i,j in samples+sorted(o,reverse=True)[:2]:
            q=get(f'offline/{i}.gz')
            k=cpu(p)
            f=band(p,rows[i//4],q['states'][j],6);used=cpu(p)-k
            assert f['O']==q['solves'][j]['O']
            out.append(dict(pos=i,index=j,prior=w,wall=f['wall'],cpu=used))
        for pos in range(0,512,8):
            q=get(f'offline/{pos}.gz')
            if q['data']['E']==None:continue
            s=q['states'][q['data']['E'][1]]
            k=cpu(p)
            f=band(p,rows[pos//4],s,3);used=cpu(p)-k
            j=get(f'math/{pos}.gz')['games']['E-X']['J'][0]
            assert f['O'][0][1:4]==j[3:6]
            requests.append(dict(pos=pos,prior=j[-1],wall=f['wall'],cpu=used))
    rec=[]
    for name,v in [('6 levels systematic',out[:-2]),('3 levels first',requests)]:
        for metric in ('prior','wall','cpu'):rec.append(times(name,metric,(x[metric]for x in v)))
    print(cold,out[-2:],rec)
    save('checks/meter.json',dict(cold_ms=cold,off=out,request=requests))
    table('METER.csv',rec)
if __name__=='__main__':remeasure()
