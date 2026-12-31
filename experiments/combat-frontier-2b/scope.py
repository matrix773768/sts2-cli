"""All alternatives at an enrolled comparison, common T continuation from next decision."""
from facility import *
def ticket(label,g,k):
    return 2**57+int(hashlib.sha256(orjson.dumps(['F2b/survey',label,g['name'],k])).hexdigest()[:14],16)
def register(label,n,turn):
    check()
    u=[]
    for j,r in enumerate(dev()):
        t=old('anchor/T',r)
        for at,z,_,_,h in t['log']:
            if z<turn or len(h.get('options',[]))<2 or h.get('clipped'):continue
            paths=[v[0]for v in h['options']]
            assert len(set(map(tuple,paths)))==len(paths) and h['n']==10
            k=h['best']
            assert t['tape'][at:at+len(paths[k])]==paths[k]
            ix=[k]+[l for l in range(len(paths))if l!=k]
            u.append(dict(name=r['id']+'-'+str(at),j=j,r=r,at=at,prior=h,prefix=t['tape'][:at],
                          paths=[paths[k]for k in ix],ix=ix,turn=z))
            break
    uniq={ticket(label,g,k)for g in u for k in range(n)}
    assert len(uniq)==len(u)*n
    record=dict(utc=now(),label=label,exe=binary('reval'),tag='reval',n=n,cases=u,turn=turn,
                tickets=hashlib.sha256(orjson.dumps(sorted(uniq))).hexdigest())
    p='recheck/'+label+'.gz'
    digest=put(p,record)
    count=sum(len(g['paths'])for g in u)
    print(label,n,len(u),count,n*count,digest)
    stamp('LOCK-'+label.upper(),dict(stage='T full original menu at first eligible comparison. Diagnostic DEV, no change to blinded cohort.',worlds=n,sites=len(u),actions=count,turn=turn),
          [OUT/p,DOC/'SCOPE.md',P/'recheck.py',SRC/'build/reval/pin.json',SRC/'intake.json'])
def run(label,lane,total):
    start()
    worker=bind(eq.run,verify=lambda:None,setup=lambda:None,get=data,binary=binary,OUT=OUT,ticket=ticket,save_native=put)
    worker(label,lane,total)
if __name__=='__main__':
    if sys.argv[1]=='lock':register(sys.argv[2],*map(int,sys.argv[3:]))
    else:run(sys.argv[1],*map(int,sys.argv[2:]))
