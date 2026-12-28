"""Tune-only service walls. Includes projection, menu, rollout, engine draws and IPC."""
from treeops5 import *
def choose(books,field,amount):
    seen=set();a=[]
    for r in sorted(books,key=lambda r:number('sample5',field,r['entry'])):
        if r['room']==field and r['seed']not in seen:
            a.append(r);seen.add(r['seed'])
    return a[:amount]
def sample(tag,mode='pilot'):
    names=['a51','b51']
    rows=choose(get('admission/pilot.gz')['rows'],'Normal',48)
    assert len(rows)==24
    arms={'E':[0,58],'N42':[5,42],'N50':[5,50],'N58':[5,58],'B48':[6,48]}
    data=[]
    print(tag,mode,now())
    with tree(tag,names)as p:
        for j in range(3):play(p,rows[0],*list(arms.values())[j],1)
        for i,r in enumerate(rows):
            for shift in range(2):
                guard()
                key=number('time',r['entry'],shift)
                order=list(arms);at=(i+shift*3)%len(order)
                results={k:play(p,r,*arms[k],key)for k in order[at:]+order[:at]}
                data.append(dict(r=r['entry'],shift=key,results=results))
    stats={k:sum(w['results'][k]['wall'] for w in data)/1e6/len(data)for k in arms}
    status={k:sum(w['results'][k]['B'][0][1] for w in data)for k in arms}
    print(stats,status)
    save(f'calib/{mode}.gz',dict(tag=tag,models=names,arms=arms,data=data,avg=stats,done=status))
if __name__=='__main__':sample(*sys.argv[1:])
