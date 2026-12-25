"""No receipt substitution, no group cache. One Python worker per measurement lane."""
from host2 import *
import ctypes
def init(p,slots):
    global folder,spec,rows
    folder=p;spec=read(p/'start.json')
    rows=read(K/'cuts.gz') if spec['mode']=='cut' else []
    t=clock();bb.setup(p,slots)
    r=read(K/'pilot.gz')[0];p0,_=xp.roster('b2',128);b=loadfight(r,p0[r['world_key']])
    warm={}
    for arm in spec['arms']:
        ticket,notes=bb.measure(arm,b,'cut');warm[arm]=notes
    emit(p/'warm'/f'{os.getpid()}.json',dict(warm=warm,seconds=clock()-t))
def sample(arm,b,mode,line):
    bb.cf[:]=[0,0,0]
    cfg=bb.config(arm,False)  # Disable cross-arm ancestor reuse on every measured entry.
    x=battle(b,cfg)if mode=='fight'else cut(b,dict(cfg,tx_force=line))
    mem=(ctypes.c_ulonglong*12)();mem[0]=80
    proc=lab.live.nv.LAB.bridge.proc
    assert ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(int(proc._handle)),mem,80)
    return x,dict(bb.note(x),c_ns=bb.cf.copy(),native_peak=mem[1],host_peak=health()['peak'])
def work(job):
    m,x,group=job;data=xp.getdata(x);records=[]
    for idx,r in group:
        b=bound(r,data,x);arms=spec['arms'];a=len(arms)
        f=folder/'data'/f'{idx}.gz'
        ensure(7e9)
        if not f.exists():
            ref=None;trials=[];mode=spec['mode']
            if mode=='cut':
                row=rows[idx];line=row['line']
                tx=K/'anchors/cuts'/f"{row['i']}-{row['n']}.gz"
                assert fh(tx)==row['rc'];ref=read(tx)
            else:line=[]
            for rep in range(spec['rounds']):
                h=spec['position'][idx];off=(h+rep)%a
                order=arms[off:]+arms[:off]
                if (h//a)%2:order=order[::-1]
                if mode=='cut':order=order+order[::-1]
                for arm in order:
                    v,z=sample(arm,b,mode,line)
                    if arm!='P':
                        if ref is None:ref=v
                        elif not strict(ref,v):
                            emit(folder/'incidents'/f'{idx}-{arm}-{rep}.gz',[ref,v])
                            raise AssertionError((idx,arm,rep))
                    trials.append([rep,arm,z,v])
            emit(f,dict(i=idx,r=r,line=line,trials=trials),2)
        records.append([idx,fh(f)])
    return publish(folder,job,records)
def run(tag,label,mode,arms,n,workers,role='pilot'):
    assert mode in ('cut','fight') and role in ('pilot','hold')
    if role=='hold':
        spec=read(K/'lock.json');assert fh(K/'lock.json')==(K/'lock.sha').read_text().strip()
        assert (tag,label,mode,arms,int(n),int(workers))==('held',spec['version'],'fight',spec['arms'],spec['n'],spec['workers'])
        assert spec['binary']==exe(label)and all(fh(HERE/name)==v for name,v in spec['code'].items())
    names=arms.split(',');assert 'RC'in names
    if mode=='cut':
        assert workers=='1'and role=='pilot'
        assert fh(K/'cuts.gz')==read(K/'anchors/pass.json')['manifest']
        rows=[v['r']for v in read(K/'cuts.gz')[:int(n)]]
    else:
        assert fh(K/(role+'.gz'))==read(K/'open.json')['pilots'if role=='pilot'else'hold']
        rows=read(K/(role+'.gz'))[:int(n)]
    assert len(rows)==int(n)
    seen=Counter();position=[]
    for r in rows:
        m=r['world_key'];position.append(int(sig(['K2-order',m])[:8],16)%len(names)+seen[m]);seen[m]+=1
    root=prepare(tag,label,mode=mode,role=role,n=len(rows),roster=sig(rows),arms=names,rounds=3 if mode=='cut'else 1,workers=int(workers),position=position,code=fh(Path(__file__)))
    launch(root,work,jobs_for(rows),int(workers),init,reserve=9e9)
    print('size',elapsed_store(root))
if __name__=='__main__':run(*sys.argv[1:])
