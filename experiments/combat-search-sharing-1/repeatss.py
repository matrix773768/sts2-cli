"""New processes, secret-order perturbation, full binding and rule differential."""
from lockss import *
import math
from fixedss import basekey
from matrixss import confirm
def keys(rows,n):
    return sorted(rows,key=lambda x:sha(raw(['firmware-v1',x['key']])) )[:n]
def rerun(tag,lane,total):
    frozen=locked();lane=int(lane);total=int(total)
    configs=frozen['configs'];actors=frozen['combat']+['fast']
    batch=keys(sample('held'),12);c=Counter();seen=[]
    with ExitStack()as stack:
        engines={name:stack.enter_context(closing(Client(tag)))for name in actors}
        for i,r in enumerate(batch):
            if i%total!=lane:continue
            key=r['key'];orig=get('base/'+r['id']+'.gz')['result']['rows'][r['at']]['s']
            q=get(f'fixed/hf/{key}.gz')
            book=get(f'matrix/hm/{key}.gz')['table']
            assert menu(q)==[x[0]for x in orig['menu']]
            for name in actors:
                cfg=configs[name]
                path=f"repeat/{tag}/{key}-{name}.gz"
                if (OUT/path).is_file():s=get(path)['s']
                else:
                    x,_=once(engines[name],r,cfg,True,7504+lane)
                    y,_=once(engines[name],r,cfg,True,10775+i)
                    s=x['s'];s2=y['s']
                    for a in ('menu','j','columns','risk','ss','fuel','nodes','laws','commits','swaps','steps','depth'):
                        assert s[a]==s2[a],(key,name,a)
                    assert x['a']==y['a']
                    save(path,orjson.dumps(dict(s=s,twin=s2,config=cfg)))
                decision(s,c)
                assert [x[0]for x in s['menu']]==menu(q)
                if name=='b7':
                    for p in ('menu','j','columns','risk','nodes','fuel'):assert s[p]==orig[p]
                elif name!='drawplus':
                    label={'noforce':'hn','expanded':'hg','match':'hg','plus':'hplus'}.get(name,'hf')
                    ref=get(f'fixed/{label}/{key}.gz')
                    n=cfg['settings']['SS1_MODE']or 2
                    if isinstance(s.get('ss'),dict):
                        h=s['ss'];assert h['anchor']==ledger(ref)[2][2]
                        for k,z in enumerate(h['extra']):assert [book['stages'][3][0][k][j]for j in (h['anchor'],h['rival'])]==z
                    else:assert s['j']==ledger(ref)[n][2]
                if r['idx']==0:
                    u=get('native/held/'+r['id']+'.gz')['runs']['same'if name=='fast'else name]['result']
                    a=u['rows'][0]['s']
                    assert all(s[t]==a[t]for t in ('j','risk','columns','fuel','nodes','steps'))
                    if name!='fast':
                        assert s['menu']==a['menu']
                    else:
                        # Only the extra no-transfer backup in same reorders the floating sum.
                        # Within-arm salt twins above must still match bit for bit.
                        for u,v in zip(s['menu'],a['menu'],strict=True):
                            assert u[:2]+u[3:]==v[:2]+v[3:]
                            diff=abs(u[2]-v[2])
                            assert diff<=8*math.ulp(v[2]),(key,u,v)
                            if diff:
                                c['rounded_fast']+=1
                                c['max_ulps']=max(c['max_ulps'],diff/math.ulp(v[2]))
                seen.append([key,name,s['j'],s['work']['checks']])
            info(lane,key,len(seen))
    save(f'repeat/{tag}/part{lane}.json',dict(records=seen,c=c))
def continuation(version,n):
    x=get('cont/'+version+'/plan.json')
    want={r['key'] for r in keys([z['r']for z in x['rows']],int(n))}
    count=Counter();outputs=[]
    with conf(),closing(Client('judge1'))as host:
        for e in x['rows']:
            r=e['r'];k=r['key']
            if k not in want:continue
            q=query(r)
            for roll,folder in [(0,'full'),(1,'cheap')]:
                data=read(sorted((OUT/'cont'/version/folder).glob(k+'-*.gz'))[-1])
                start=data['record']['start']+((data['n']-1)<<12)
                y=host.wide(q,cont_ss=e['ids'],serial_ss=start,step_d=r['idx'],roll_ss=bool(roll),
                           n_ss=1,diff_ss=True,audit_salt=984102)
                assert y['menu']==e['menu'] and y['ids']==e['ids']
                for a,b in zip(y['runs'][0],data['record']['runs'][-1],strict=True):
                    assert a[:7]==b[:7]
                    count.update(paths=1,actions=a[2])
                assert [a[8][0][0]for a in y['runs'][0]]==[e['menu'][j]for j in e['ids']]
                count['checks']+=y['checks']
                outputs.append([k,roll,start,y])
    info(count,save(f'repeat/{version}.gz',orjson.dumps(dict(counts=count,rows=outputs))))
if __name__=='__main__':
    op,*a=sys.argv[1:]
    if op=='run':lanes(3,'lane','release1')
    elif op=='lane':rerun(*a)
    elif op=='continuation':continuation(*a)
    else:raise ValueError(op)
