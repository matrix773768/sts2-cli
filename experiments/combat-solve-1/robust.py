from ctxs import *
from measure import ask,CFG,inputs
from statistics import median
def main():
    u=Engines('fast');rows=[]
    try:
        for i,(n,r)in enumerate(inputs().items()):
            if not (Zs/f'bound/{n}-full.gz').exists():continue
            for j in range(2):
                for a in (['full','strict']if (i+j)%2 else ['strict','full']):
                    gate();ref=read(Zs/f'bound/{n}-{a}.gz')['cold']
                    ns=[];count=max(1,round(120000000/max(1,ref['ns'])))
                    t=clock2(u)
                    for k in range(count):
                        x=ask(u,r['st'],r['mask'],CFG[a],0)
                        assert all(x[f]==ref[f]for f in ['path','estimate','states','cuts','edges'])
                        ns.append(x['ns'])
                    clock=cost2(t,clock2(u));u.clear()
                    rows.append(dict(id=n,arm=a,rep=j,n=count,ns=median(ns),cpu=clock['cpu']/count))
    finally:u.close()
    table(Ds/'STRICT_TIME.csv',rows)
    for k in ['full','strict']:
        print(k,[(sum(z['ns']for z in rows if z['rep']==j and z['arm']==k),sum(z['cpu']for z in rows if z['rep']==j and z['arm']==k))for j in [0,1]])
if __name__=='__main__':main()
