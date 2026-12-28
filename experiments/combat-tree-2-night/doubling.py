"""Measure reuse opportunities on retained transactions, before any reuse."""
from target2 import *
from collections import Counter
def survey(tag='v27',label='DOUBLE'):
    records=[]
    with service(tag)as h:
        for r in rootset():
            cfg=search(3,7,4,100000,10)
            v=quote2(h,r,cfg,flags=6)
            nodes={i:(id,d)for i,d,w,c,p,id in v['N']}
            costs=Counter((i,j)for i,j,*t in v['O'])
            dups={};each=set()
            rep=cut=same=0
            for i,j,path,n,*other in v['F']:
                c=costs[i,j]
                if c==0:continue
                id,d=nodes[i]
                key=id,path,n
                if key in dups:
                    assert dups[key]==c
                    rep+=1;cut+=c
                dups[key]=c
                same+=int((key,d)in each)
                each.add((key,d))
            records.append(dict(rank=r['rank'],room=r['room'],nodes=len(nodes),ids=len(set(u[0]for u in nodes.values())),
                laws=len(costs),duplicate=rep,at_depth=same,atoms=sum(costs.values()),repeat_atoms=cut,
                groups=sum(o[2]==-2 for o in v['O']),calls=decode(v)['calls'],ms=decode(v)['total']/1e6))
    table(label+'.csv',records)
    for room in ['Normal','Weak']:
        z=[v for v in records if v['room']==room]
        print(room,{k:sum(r[k]for r in z)for k in list(z[0])[2:]})
if __name__=='__main__':survey(*sys.argv[1:])
