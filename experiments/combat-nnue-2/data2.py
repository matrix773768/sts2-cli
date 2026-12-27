"""Grouped simulations with physical-world splits and independent random streams."""
from bridge2 import *
import numpy as np
from concurrent.futures import ThreadPoolExecutor
def split(r):
    h=number('world-split',r['master'])%20
    return 0 if h>=4 else (1 if h>=2 else 2)
def source(tags):
    a=[dict(r,split=split(r)) for tag in tags for r in get('sources/'+tag+'.gz')['rows']]
    assert len({x['entry'] for x in a})==len(a)
    assert all(r['state'][124]==0 and r['entry']==sha(raw(['train12j',r['seed'],r['offset']])) for r in a)
    return sorted(a,key=lambda x:number('priority',x['master'],x['offset']))
def incompatible(r):
    return 'ExpectAFight' in r['cards'] and ('PowerPotion' in r['pots'] or 'HellraiserCard' in r['cards'])
def make(dest,build,w,n,ph,workers,tags):
    guard()
    d=OUT/dest
    d.mkdir()
    a=source(tags)
    if build not in ('r0','r1'):
        save(d/'quarantine.json',[r['entry'] for r in a if incompatible(r)])
        a=[r for r in a if not incompatible(r)]
    save(d/'source.gz',dict(files=tags,build=build,exe=pin(executable(build)),w=w,n=n,ph=ph,workers=workers,rows=a))
    start=stamp()
    def worker(j):
        with service(build,output=d/f'{j}.bin') as p, (d/f'{j}.jsonl').open('xb') as log:
            for i in range(j,len(a),workers):
                if i%(80*workers)<workers:guard()
                r=a[i]
                ticket=number('labels',r['entry'])
                rec=send(p,'train',r,i,ticket,w,n,ph)
                log.write(raw(dict(i=i,salt=ticket,**rec))+b'\n')
                if i%1000==0:print('labels',i,len(a),flush=True)
    with ThreadPoolExecutor(workers) as ex:list(ex.map(worker,range(workers)))
    t=duration(start,stamp())
    t['workers']=workers
    save(d/'clock.json',t)
    print('wall/cpu',t['wall']/1e9,t['cpu']/1e9)
    pack(dest,dest)
def pack(src,dest,portion=100,version='base'):
    guard()
    loc=OUT/src
    d=OUT/dest
    if d!=loc:d.mkdir()
    meta=get(loc/'source.gz')
    a=meta['rows']
    data=[]
    records={}
    for j in range(meta['workers']):
        with (loc/f'{j}.jsonl').open('rb') as f:
            for line in f:
                info=json.loads(line)
                records[info['i']]=info
        dim=379 if meta['build']=='r0' else 475
        data.append(np.fromfile(loc/f'{j}.bin','<f4').reshape(-1,dim))
    assert set(records)==set(range(len(a)))
    arr=np.concatenate(data)
    del data
    assert np.isfinite(arr).all()
    stats=Counter()
    valid=[]
    logs={}
    for i,r in enumerate(a):
        u=records[i]
        keep=(r['split']!=0 or number('nested',r['master'])%100<portion)
        if not keep:continue
        valid.append(i)
        stats['broken']+=len(u.get('U',[]))
        for l in u.get('L',[]):
            z=dict(zip(L,l,strict=True))
            stats['attempts']+=z['probes']
            stats['cuts']+=z['cuts']
            stats['menus']+=1
            stats['tickets']+=z['tickets']
            stats['proposed']+=z['m']
            stats['accepted']+=z['accepted']
            logs[i,z['phase']]=z
    arr=arr[np.isin(arr[:,0],valid)]
    if version=='extra':arr[:,62:158]=arr[:,379:]
    arr=arr[:,:379]
    assert stats['accepted']==len(arr)
    arr=arr[np.lexsort((arr[:,2],arr[:,1],arr[:,0]))]
    key=arr[:,0].astype('i8')*100+arr[:,1].astype('i8')
    ids,begin,counts=np.unique(key,return_index=True,return_counts=True)
    ix=ids//100
    splits=np.array([a[i]['split'] for i in ix])
    assert all(logs[i//100,i%100]['accepted']==c for i,c in zip(ids,counts))
    gs=np.stack([begin,counts,splits],1)
    assert (arr[:,3]>0).all() and (arr[:,4:6]>=0).all()
    with (d/'sim.npz').open('xb') as f:
        np.savez(f,X=arr[:,22:],fee=arr[:,4],y=arr[:,5]/arr[:,3],parent=np.concatenate(
               [arr[begin,22:62],arr[begin,6:22]],1),groups=gs,origin=arr[:,:4].astype('i4'))
    by=[]
    for split_id in range(3):
        k=ix[splits==split_id]
        by.append(dict(worlds=len({a[i]['seed'] for i in k}),openings=len(set(k)),menus=len(k),
           normal=sum(a[i]['room']=='Normal' for i in k),candidates=int(counts[splits==split_id].sum())))
    # Report collisions within menus for the actual NNUE-1 input, excluding known payments.
    groups=bad=0
    for s,c in zip(begin,counts):
        seen={}
        conflict=False
        for row in arr[s:s+c]:
            f=row[22:].tobytes()
            if f in seen:
                groups+=1
                conflict|=abs(seen[f]-row[5]/row[3])>=1
            else:seen[f]=row[5]/row[3]
        bad+=int(conflict)
    obj=dict(stats=stats,by_split=by,source=src,portion=portion,aliases=groups,conflicts=bad,version=version,sha=pin(d/'sim.npz'))
    save(d/'stats.json',obj)
    print(obj)
if __name__=='__main__':
    if sys.argv[1]=='pack':pack(*sys.argv[2:4],int(sys.argv[4]),*sys.argv[5:])
    else:make(*sys.argv[1:3],*map(int,sys.argv[3:7]),sys.argv[7:])
