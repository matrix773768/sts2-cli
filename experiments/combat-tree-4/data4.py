"""Only public fragment endpoint encodings. Keep candidate identities separate from features."""
from runner4 import *
from samples5 import readbin
import struct
import numpy as np
def comparable(u):
    a=u['z']
    if not u['same']or u['only']or u['win']or not a[10]or u['n']<2:return []
    return [b for b in u['a']if b[10] and not b[5] and b[1:3]==b[19:21] and b[19:21]!=a[19:21] and b[4]!=a[4]
              and abs(b[12]-a[12])<=2e11 and max(abs(a[j]-b[j])for j in [14,15,16])<=2.5e11]
def gap(a):return abs(a[8]-a[9])/1.e9
def pairs(u,entry):
    available=comparable(u)
    if not available:return []
    uniform=min(available,key=lambda a:number('ordinary',entry,u['id'],a[1],a[2]))
    large=max(available,key=gap)
    return [uniform,large]
def vector(r,s,candidates):
    return line(['encode5',*r['code'],*r['state'],*s,len(candidates),*(q for v in candidates for q in v)])
def encode(requests,path):
    target=OUT/path
    target.parent.mkdir(exist_ok=True,parents=True)
    p=subprocess.run([exe('net3'),G1,target],input=b''.join(requests),stdout=-1,stderr=-1)
    if p.returncode:print(p.stderr[-320:]);p.check_returncode()
    assert p.stdout.count(b'Z ')==len(requests)
    return digest(target)
def pack(tag,n):
    guard();pins()
    start=elapsed();n=int(n)
    plan=get('fit01/plan.gz')
    assert n<=len(plan['assigned'])
    alpha=get('cv01/cal.json')['alpha']
    rows=group('fit')
    stats=Counter();parts=[];all0=[]
    for at in range(0,n,256):
        name=f'{tag}/{at}';part=name+'.gz';frames=name+'.bin'
        if not (OUT/part).is_file():
            jobs=[];meta=[];cnt=Counter()
            for k in range(at,min(at+256,n),plan['chunk']):
                batch=get(f'fit01/{k}.gz')
                for j,v in enumerate(batch['data']):
                    serial=k+j
                    if serial>=n:break
                    idx,key=plan['assigned'][serial];r=rows[idx]
                    if 'error'in v:cnt['error']+=1;continue
                    cnt['games']+=1
                    for u in ledger(v):
                        if u['win']:cnt['terminal']+=1;continue
                        can=pairs(u,r['entry'])
                        vec=[[u[name]for name in ('path','l','c','code')]]
                        data=[]
                        for b in can:
                            vec.append(b[1:5])
                            data.append([b[0],(b[9]-u['z'][9])/1e9-b[3]+u['c'],gap(b)])
                        if can:
                            cnt['paired']+=1;cnt['extra']+=len(set(a[0]for a in can))
                            cnt['ordinary_big']+=gap(can[0])>=3;cnt['tilted_big']+=gap(can[1])>=3
                        cnt['live']+=1;cnt['cv']+=int(u['law'][0]>0);cnt['negative']+=u['y']+alpha*u['cv']<0
                        cnt['GminusE']+=u['weak']-u['y']
                        jobs.append(vector(r,u['s'],vec))
                        meta.append([serial,idx,u['id'],u['weak'],u['y'],u['cv'],data])
            h=encode(jobs,frames)
            save(part,dict(meta=meta,counts=cnt,sha=h))
        v=get(part);stats.update(v['counts']);parts.append(name)
        if at%1024==0:print(tag,at,stats['live'],stats['paired'])
    info=dict(alpha=alpha,parts=parts,counts=stats,wall=elapsed()-start,bytes=sum(p.stat().st_size for p in (OUT/tag).glob('*')))
    print(info['counts'],info['wall'],info['bytes']);save(tag+'/info.json',info)
def replay():
    # Fixed subsample of previously eligible NNUE5 FIT menus. No validation rows.
    pins();idx=get(B/'closed.json')['private']
    reg=get(B/'native-registry.gz')['rows']
    fitted={s for s,m,t in get(B/'origin.json')['worlds']if t==0}
    source=[]
    for label in ['maths','nat2']:
        for part in get(B/f'data/{label}/parts.json')['parts']:
            f='data/'+part
            for suffix in ['.gz','.bin']:
                assert digest(B/(f+suffix))==idx[f+suffix][1]
            a=get(B/(f+'.gz'))
            assert digest(B/(f+'.bin'))==a['binary']
            for j,(domain,world,i,k,room,n,acts)in enumerate(a['meta']):
                if domain:assert reg[i]['role']=='fit' and reg[i]['seed']==world and 48<=i<480
                else:assert world in fitted
                if number('replay',world,i,k)% (6 if not domain else 2)==0:source.append((f,j,domain))
    save('replay.gz',source)
    print('replay',Counter(v[-1]for v in source))
def unpack(path,n):
    data=path.read_bytes();m=np.frombuffer(data,'<u4').reshape(-1,2)
    a=0;k=[]
    for j in range(n):
        size=int(m[a,0]);k.append(size);a+=size+2
    assert a==len(m)
    keep=np.ones(a,dtype=bool);starts=np.cumsum(np.r_[0,np.array(k)+2])[:-1]
    keep[starts]=False;keep[starts+1]=False
    v=m[keep];return np.array(k),v[:,0],v[:,1].view('<f')
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
