"""Secondary comparison to the locked SOLVE-8 r on matched mathematical conditions.
The executor and r are separate processes. Only actions pass to the executor.
"""
from transfer2 import *
from clust2 import boot
from types import SimpleNamespace
import time
EXEC='v39'
def apply(h,g,s,path,index,key):
    row,=send(h,'step2',dict(code=g.code,state=s),len(path),*path,int(index==0),key)['STEP']
    assert len(row)==394
    return row[:7],tuple(row[7:])
def folded(h,g,state,salt,existing):
    z=tuple(state);key=salt;cost=0
    assert existing['salt']==salt
    for i,d in enumerate(existing['steps']):
        act=list(d[3].to_bytes(d[4],'little'))
        (prev,paid,last,won,key,draw,turn),z=apply(h,g,z,act,i,key)
        assert (prev,paid,draw,turn)==(d[0],d[5],d[6],d[7])
        cost+=paid
    assert cost==existing['paid'] and last==existing['last']and won==existing['won']
    return i+1
def actor(u,g,s):
    from roll8 import quote
    row,_=quote(g,s,u,'r',0)
    assert row['args']==(56,256,180,107,212)
    return dict(path=row['path'],best=row['best'],options=[z['path']for z in row['choices']],nodes=row['nodes'])
def episode(u,h,g,s,key,cache):
    state=tuple(s);tape=[]
    for i in range(96):
        if state not in cache:cache[state]=actor(u,g,state)
        q=cache[state]
        out,state=apply(h,g,state,q['path'],i,key)
        first,paid,last,won,key,draw,turn=out
        tape.append([first,q['path'],paid,draw,turn])
        if won:break
    return dict(paid=sum(v[2]for v in tape),last=last,won=won,steps=tape)
def setup():
    t=base();t.bind8()
    return t
def pilot():
    t=setup()
    assert get(EXEC+'/build.json')['lib']==get(POL+'/build.json')['lib']
    at=time.monotonic();examples=[]
    with t.worker8('end8')as u,service(EXEC)as h:
        for k in ['5777','30210','4658','21450','27010','3714','163','16578']:
            r=oldrows()[k];g=SimpleNamespace(code=r['code']);cache={}
            src=get(f'range2/{k}-0.gz')
            n=folded(h,g,r['state'],src['salt'],src['runs']['extra'])
            items=[episode(u,h,g,r['state'],number('r audit',k,i),cache)for i in range(4)]
            assert all(q['won']for q in items)
            examples.append(dict(key=k,steps=n,items=items))
            print(k,n,len(cache),[q['paid']for q in items],round(time.monotonic()-at,2),flush=True)
    save('anchors/examples.gz',dict(role='historical pilot',data=examples,seconds=time.monotonic()-at))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
