"""Read-only SOLVE-8 cert, rebuilt with the TREE-2 engine. No search state imported."""
from site5 import *
UNIT=10**9
INF=2**64-1
def words(p,r,s,cmd,*args):
    p.stdin.write(old.line([cmd,*r['code'],*s,*args]));p.stdin.flush()
    b=p.stdout.readline()
    if not b or b.startswith(b'stop'):raise ValueError((cmd,b[:80]))
    return list(map(int,b.split()))
@contextmanager
def ref():
    with subprocess.Popen([V35/'service.exe'],stdin=-1,stdout=-1)as p:
        try:yield p
        finally:p.stdin.close();assert p.wait()==0
def cert(p,r,s,a=14,t=1,n=1800,o=112,emit=False):
    at=elapsed()
    v=words(p,r,s,'cert',a,t,n,o,int(emit))
    assert v[0]==UNIT and v[1]<=v[2]
    return dict(band=v[1:4],stats=v[4:13],policy=v[13:],ms=(elapsed()-at)*1e3)
def sample():
    pins()
    plans=[]
    with ref()as p,old.serve('v1',MODELS)as base:
        for j in [76,609]:
            v=get(S8/'stops/reached.gz')['stops'][j];s=list(map(int,v['state']))
            assert len(s)==323 and not any(s[323:])
            s.extend([0]*64) # legacy pre-extension schema, regression only
            z=[cert(p,v,s,*args)for args in [(12,0,700,88),(14,1,1800,112),(16,2,9000,420)]]
            save(f'legacy/{j}.json',dict(label=v['rank'],code=v['code'],s=s,proof=z))
            print(j,[x['band']for x in z])
        for i,r in enumerate(group('dev')[:12]):
            k=number('tree5:dev',r['entry'],0)
            v=old.play(base,r,k,flags=1)
            assert old.check(v)
            records=[]
            for u in old.roots(v):
                s=u['s'];legal=words(p,r,s,'menu')
                if not u['id']or len(legal)<2:continue
                z=[cert(p,r,s,*args)for args in [(12,0,700,88),(14,1,1800,112),(16,2,9000,420)]]
                rec=dict(i=i,j=u['id'],legal=legal,s=s,z=z,enc=r['enc'])
                records.append(rec)
                plans.append([i,u['id'],*[q['band'][1]for q in z]])
            print(i,r['enc'],v['B'][0][0],len(records),[(a['j'],a['z'][1]['band'][:2])for a in records])
            save(f'pilot/base/{i}.gz',dict(i=i,k=k,v=v,records=records))
    save('pilot/sample.json',plans)
if __name__=='__main__':sample()
