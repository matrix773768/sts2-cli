"""Blind and reverse jobs. No aggregate output or per-world outcomes on stdout."""
from freeze5 import *
def signature(row):
    r=row['record']
    if row['arm']=='X':
        def strip(z):
            if isinstance(z,dict):return {k:strip(v)for k,v in z.items()if k not in ['first','elapsed','ns','bill']}
            if isinstance(z,list):return [strip(x) for x in z]
            return z
        record=strip(r)
    else:record={k:v for k,v in r.items()if k!='timing'}
    return sha(raw([row[k]for k in ('arm','n','i','a','tape','paid','c','root','init','digest','history','loss')]+[record]))
def job(mode,n,j,token):
    assert mode in ('blind','reverse')
    assert hashfile(J/'confirm.json')==token
    r=read(J/'search-freeze.json')
    assert r['code']==fingerprint()
    lab,pl,info=started(mode,r['backend'],j)
    warm=triple(lab,pl,next(masters('development')),0,1,'PWX',r['policies'][cell(0,1)])
    store(f'service/{mode}/warm-{j}-{time.time_ns()}.gz',[info,warm])
    entries=read(J/'registry/confirmation.gz')['clusters']
    rows=list(specrows('confirmation'))
    ix=list(range(j,len(entries),n))
    if mode=='reverse':ix.reverse()
    for k,index in enumerate(ix):
        folder=J/mode;path=folder/f'{index:04}.gz'
        if path.exists():assert read(path)['lock']==token;continue
        safe(7e9)
        if left()<2400:raise RuntimeError('preserve closure reserve')
        e=entries[index];s=e['master'];i=e['i']
        vs=rows[7*index:7*index+7]
        xs=[];cold=mode=='reverse'
        base=read(J/f'blind/{index:04}.gz')if cold else None
        for u in reversed(vs)if cold else vs:
            a=u['a'];order=u['order'];assert (s,i)==(u['master'],u['i'])
            logs=triple(lab,pl,s,i,a,order[::-1]if cold else order,r['policies'][cell(i,a)])
            assert all(z['root']==rid(state(i,(e['hp0'],e['hp1'])))for z in logs.values())
            if a==0:assert e['initial']==logs['X']['init']
            if cold:
                y=base['entries'][DECK.index(a)]
                assert y['u']==u
                for key in 'PWX':assert signature(logs[key])==signature(y['logs'][key]),(index,a,key)
            xs.append(dict(u=u,logs=logs))
        store(path,dict(index=index,lock=token,entries=xs,worker=j,at=now(),mode=mode,free=safe()))
        if k%32==0:print(mode,j,k,'/',len(ix),now(),flush=True)
    info.update(end=now(),final=maxima(lab,pl))
    pl.close();lab.close()
    store(f'service/{mode}/end-{j}-{time.time_ns()}.json',info)
def launch(mode,n):
    assert n==8 and not (J/f'{mode}.json').exists()
    safe(12e9);t=time.perf_counter_ns()
    r=check();token=hashfile(J/'confirm.json')
    if mode=='reverse':assert (J/'blind.json').exists()
    at=now()
    procs=[subprocess.Popen([sys.executable,'-B',__file__,mode,str(n),str(j),token])for j in range(n)]
    codes=[p.wait()for p in procs];stop=time.perf_counter_ns()
    info=dict(mode=mode,at=at,end=now(),wall=stop-t,token=token,procs=[p.pid for p in procs],codes=codes,free=safe())
    store(f'service/{mode}/batch-{t}.json',info)
    print(info,flush=True);assert not any(codes)
    files=source(J/mode)
    assert len(files)==4*spec.TIERS[r['tier']]
    store(f'{mode}.json',dict(info=info,files=files))
if __name__=='__main__':
    if len(sys.argv)==3:launch(sys.argv[1],int(sys.argv[2]))
    else:job(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4])
