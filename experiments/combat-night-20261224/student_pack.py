"""Fit-only support. No unselected arms, production training streams or locked roots.
Each row records a DEFERRED alternative which was actually taken off the Width queue.
This label is censored by the teacher budget; absence is not proof of inferiority.
"""
from nbase import *
from fitlock import Z
import math,io
from concurrent.futures import ProcessPoolExecutor
import numpy as np
def job(d):
    folder,k,ledger,table=d
    batch=[];meta=[];n=Counter();first=0
    for rank,h,legs,count,matched in ledger:
        f=folder/'labels'/str(rank//128)/f'{rank}.gz'
        assert fh(f)==h and 224*k<=rank<224*(k+1)
        battles=read(f);steps=0
        assert len(battles)==legs==2
        for offset,(r,o)in enumerate(zip(table[rank],battles,strict=True)):
            assert sig(r)==o['ref']
            assert r['rank']==rank and r['fold']==('monitor'if rank%7==0 else'fit')
            n['roots']+=1
            if o['step']is None:n['missing']+=1;continue
            assert r['master']==o['world'] and o['enc']==r['enc'] and o['i']==r['j']
            log=o['teacher'];targets=o['targets'];choice=o['choice']
            assert not o['stats']['invalid'] and len(log)==o['stats']['attempts']-o['stats']['root_tried']
            assert len({tuple(v[0])for v in targets})==len(targets)
            n['moves']+=o['stats']['steps'];n['observed']+=len(log);steps+=len(log)
            if not log:continue
            # The student predicts whether a prefix has a high-valued descendant.
            # Channel 0: exact W selection. 1: near best C or best win HP.
            # 2: any kill. 3: leads to a scored endpoint instead of just a barrier.
            wc=max((z[2]for z in targets if z[1]=='C'and z[2]is not None),default=math.inf)
            wh=max((z[3]for z in targets if z[1]=='win'),default=math.inf)
            labels=defaultdict(int)
            for i,(path,t,v,hp) in enumerate(targets):
                flags=int(i==choice)
                good=(t=='C' and v is not None and v>=wc-.5) or (t=='win'and hp==wh)
                flags|=int(good)<<1|int(t=='win')<<2|int(t!='death')<<3
                for j in range(2,len(path)+1):
                    labels[tuple(path[:j])]|=flags
            ar=np.asarray([f for st,p,f in log],dtype=np.int32)
            assert ar.shape==(len(log),64)
            # Some inert targets have 1e9 effective HP. Never truncate or wrap.
            n['wide_fields']+=int(np.count_nonzero(np.abs(ar.astype('i8'))>=32768))
            more=np.array([[st,labels.get(tuple(p),0)]for st,p,_ in log],dtype=np.int32)
            assert np.all(np.diff(more[:,0])>0)and more[-1,0]<2816
            assert np.all(ar[:,0]>0)and np.all(ar[:,1]==(ar[:,0]==1))and np.all(ar[:,2]>=1)
            win=int(wh<math.inf)
            heavy=o['stats']['steps']>192
            sel=more[:,1]&1>0;early=more[:,0]<192
            if choice is None:assert not sel.any()
            n['with_kill']+=win;n['horizon']+=int(heavy);n['needs_alt']+=int(sel.any())
            n['late_alt']+=int((sel&(~early)).any())
            b=np.column_stack((ar,more)).astype('<i2'if not n['wide_fields']else '<i4')
            batch.append(b)
            meta.append([rank,offset,first,len(ar),int(heavy),int(r['fold']=='monitor'),o['stats']['steps'],int(choice is not None),win])
            first+=len(ar)
        assert count==steps
    x=np.concatenate(batch);y=np.asarray(meta,dtype='<i4')
    assert len(x)==n['observed']
    data=io.BytesIO();np.savez(data,x=x,meta=y)
    digest=put(folder/'packed'/f'{k}.gz',data.getvalue())
    return [k,digest,n]
def convert(tag,slots=4):
    p=Z/tag;m=read(p/'complete.gz')
    assert m['contract']==fh(p/'contract.json')
    t=read(p/'contract.json');a,b=t['begin'],t['end']
    assert a%224==b%224==0 and len(m['ledger'])==b-a
    assert t['lock']==fh(Z/'fit-lock.json')
    master=read(Z/'fit.gz');assert fh(Z/'fit.gz')==read(Z/'fit-lock.json')['chosen']
    table=defaultdict(list)
    for r in master:
        if a<=r['rank']<b:table[r['rank']].append(r)
    assert len({r['master']for r in master})==len(master)//2
    units=[(p,k,m['ledger'][i-a:i+224-a],{j:table[j]for j in range(i,i+224)}) for i in range(a,b,224)for k in [i//224]]
    with ProcessPoolExecutor(min(len(units),slots))as pool:
        receipts=list(pool.map(job,units))
    stats=Counter()
    for _,_,v in receipts:stats.update(v)
    assert stats['observed']==m['stats']['examples'] and stats['roots']==m['stats']['rows']
    put(p/'packed.json',dict(shards=receipts,stats=stats,source=fh(p/'complete.gz'),code=fh(Path(__file__))))
    print(tag,now(),stats)
if __name__=='__main__':convert(*sys.argv[1:])
